import hmac

from fastapi import Header, HTTPException, status

from . import config


def require_api_key(x_api_key: str = Header(default="", alias="X-API-Key")):
    # constant-time comparison avoids leaking key contents via timing
    if not hmac.compare_digest(x_api_key.encode(), config.API_KEY.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or missing API key")
