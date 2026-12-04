import jwt
from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.deps import extract_access_token


def user_rate_limit_key(request: Request) -> str:
    """Key rate limits by authenticated user sub claim, falling back to client IP."""
    token = extract_access_token(request)
    if token:
        try:
            claims = jwt.decode(token, options={"verify_signature": False})
            sub = claims.get("sub")
            if isinstance(sub, str) and sub:
                return f"user:{sub}"
        except jwt.PyJWTError:
            pass
    return get_remote_address(request)


limiter = Limiter(key_func=user_rate_limit_key)
