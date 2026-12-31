"""One shared Claude client, loaded on first use.

The anthropic package is thousands of small files, which take seconds to read on a
cold start. Nothing on the first page needs it, so it loads in the background instead.
"""

import os
from functools import lru_cache


@lru_cache(maxsize=1)
def load():
    import anthropic
    return anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


class LazyClient:
    def __getattr__(self, name):
        return getattr(load(), name)


client = LazyClient()
