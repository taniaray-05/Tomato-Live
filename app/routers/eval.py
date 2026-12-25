import random, uuid
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth import create_token
from app.db import get_session
from app.models import Rider, User

router = APIRouter(prefix="/api/eval", tags=["evaluation"])
class Near(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
class ActorsIn(BaseModel):
    riders: int = Field(0, ge=0, le=1000)
    restaurants: int = Field(0, ge=0, le=1000)
    customers: int = Field(0, ge=0, le=1000)
    near: Near
    rider_capacity: int = Field(2, ge=1, le=10)

def jitter(v): return v + random.uniform(-0.005, 0.005)

@router.post("/actors")
async def create_actors(body: ActorsIn, session: AsyncSession = Depends(get_session)):
    result = {"riders": [], "restaurants": [], "customers": []}
    async with session.begin():
        for role, count in (("rider", body.riders), ("restaurant", body.restaurants), ("customer", body.customers)):
            for _ in range(count):
                user = User(role=role, lat=jitter(body.near.lat), lng=jitter(body.near.lng))
                session.add(user); await session.flush()
                token = create_token(user.id, role)
                if role == "rider":
                    session.add(Rider(id=user.id, capacity=body.rider_capacity, load=0))
                    result["riders"].append({"id": str(user.id), "token": token, "capacity": body.rider_capacity})
                else:
                    result[role + "s"].append({"id": str(user.id), "token": token})
    return result
