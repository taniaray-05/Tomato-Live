import time, uuid, jwt
from dataclasses import dataclass
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings
from app.errors import AppError

bearer = HTTPBearer(auto_error=False)

@dataclass
class CurrentUser:
    id: uuid.UUID
    role: str

def create_token(user_id: uuid.UUID, role: str):
    now = int(time.time())
    return jwt.encode({"sub": str(user_id), "role": role, "iat": now, "exp": now + 86400}, settings.jwt_secret, algorithm="HS256")

async def get_current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if creds is None:
        raise AppError(401, "UNAUTHORIZED", "Missing bearer token")
    try:
        payload = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=["HS256"])
        return CurrentUser(uuid.UUID(payload["sub"]), payload["role"])
    except Exception:
        raise AppError(401, "INVALID_TOKEN", "Invalid or expired token")

def require_roles(*roles):
    async def dependency(user: CurrentUser = Depends(get_current_user)):
        if user.role not in roles:
            raise AppError(403, "FORBIDDEN", "Insufficient role")
        return user
    return dependency
