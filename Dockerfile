# One image: the built frontend, served by the API.
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends gcc g++ && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
ENV MODEL_DIR=/opt/models/all-MiniLM-L6-v2
# Download the search model now, so a cold start does not have to
COPY backend/embeddings.py .
RUN python -c "from embeddings import embed; embed(['warm up'])" && rm "$MODEL_DIR/onnx.tar.gz"
COPY backend/ ./
COPY --from=web /web/dist ./static
ENV PYTHONUNBUFFERED=1 TOKENIZERS_PARALLELISM=false
# Load the sample data and metric definitions now, so a cold start does not have to
RUN python -c "from db import seed_database; from embeddings import retrieve_kpis; seed_database(); retrieve_kpis('distance')" && python -m compileall -q .
ENV DATA_READY=1
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080}"]
