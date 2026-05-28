"""Shared rate-limiter instance.

Kept in its own module so routers can import it without creating a circular
dependency on app.main.
"""

from slowapi import Limiter
from slowapi import _rate_limit_exceeded_handler as rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

__all__ = ["limiter", "rate_limit_exceeded_handler"]
