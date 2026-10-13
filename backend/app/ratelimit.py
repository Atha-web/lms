"""Small in-memory brute-force guard for login, OTP and password-reset attempts.

Counts FAILED attempts per key (for example "login:ip:email") inside a sliding window. Once the limit is reached the key is
locked until the window passes; a success clears it. In-memory means one process only: use Redis or the database behind a
load balancer with several workers."""
import time
from collections import defaultdict, deque

from fastapi import HTTPException

_failures: dict[str, deque] = defaultdict(deque)


def check(key: str, limit: int = 5, window: int = 600) -> None:
    now = time.monotonic()
    q = _failures[key]
    while q and now - q[0] > window:
        q.popleft()
    if len(q) >= limit:
        retry = int(window - (now - q[0])) + 1
        raise HTTPException(429, f"Too many attempts. Please try again in {max(1, retry // 60)} minute(s).",
                            headers={"Retry-After": str(retry)})


def fail(key: str) -> None:
    _failures[key].append(time.monotonic())


def clear(key: str) -> None:
    _failures.pop(key, None)


def reset_all() -> None:
    _failures.clear()
