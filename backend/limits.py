"""Request limits, so a public link cannot run up the Anthropic bill.

Counts live in memory: run a single instance, and expect them to reset when it restarts.
The hard cap is the spend limit set in the Anthropic Console.
"""
import os
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

PER_VISITOR_MINUTE = int(os.getenv("LIMIT_VISITOR_MINUTE", "6"))
PER_VISITOR_DAY = int(os.getenv("LIMIT_VISITOR_DAY", "30"))
TOTAL_DAY = int(os.getenv("LIMIT_TOTAL_DAY", "150"))
MINUTE, DAY = 60, 24 * 60 * 60


class RateLimiter:
    def __init__(self, per_minute, per_day, total_per_day, now=time.monotonic):
        self.per_minute, self.per_day, self.total_per_day = per_minute, per_day, total_per_day
        self.now = now
        self.everyone = deque()
        self.visitors = defaultdict(deque)
        self.lock = threading.Lock()

    def check(self, visitor):
        """Count one request. Returns a message if it is over a limit, else None."""
        with self.lock:
            now = self.now()
            while self.everyone and now - self.everyone[0][0] >= DAY:
                _, old = self.everyone.popleft()
                self.visitors[old].popleft()
                if not self.visitors[old]:
                    del self.visitors[old]
            if len(self.everyone) >= self.total_per_day:
                return "This demo has reached its daily limit. Please try again tomorrow."
            mine = self.visitors.get(visitor, ())
            if len(mine) >= self.per_day:
                return "You have reached today's limit for this demo. Please try again tomorrow."
            if sum(now - t < MINUTE for t in mine) >= self.per_minute:
                return "Too many requests. Please wait a minute and try again."
            self.everyone.append((now, visitor))
            self.visitors[visitor].append(now)
            return None


limiter = RateLimiter(PER_VISITOR_MINUTE, PER_VISITOR_DAY, TOTAL_DAY)


def visitor_ip(request: Request):
    # Cloud Run adds the real address last. Earlier entries can be faked by the caller.
    forwarded = request.headers.get("x-forwarded-for", "")
    return forwarded.split(",")[-1].strip() or (request.client.host if request.client else "unknown")


def limit_requests(request: Request):
    """Route dependency for anything that calls Claude."""
    message = limiter.check(visitor_ip(request))
    if message:
        raise HTTPException(status_code=429, detail=message)
