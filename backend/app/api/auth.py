import secrets

from fastapi import Header, HTTPException, WebSocket

from app.config import settings


def key_matches(provided: str | None) -> bool:
    if not settings.api_key:
        return True
    if not provided:
        return False
    # As bytes: compare_digest refuses text with non-ASCII characters.
    return secrets.compare_digest(provided.encode(), settings.api_key.encode())


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """HTTP dependency: reject /api requests when API_KEY is configured."""
    if not key_matches(x_api_key):
        raise HTTPException(401, "invalid or missing API key")


def ws_authorized(ws: WebSocket) -> bool:
    """WS gate: check ?key= (or the header) before accepting the socket."""
    return key_matches(ws.query_params.get("key") or ws.headers.get("x-api-key"))
