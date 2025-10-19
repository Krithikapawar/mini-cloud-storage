# auth.py
from fastapi import Header, HTTPException
import os

# Map usernames to API keys (can also load from database or env)
USERS = {
    "alice": "alice_key_123",
    "bob": "bob_key_456",
}

async def require_api_key(x_api_key: str = Header(...)):
    # find the user associated with this key
    user = None
    for u, key in USERS.items():
        if key == x_api_key:
            user = u
            break
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or missing API Key")
    return user  # this will be used in endpoints to scope files
