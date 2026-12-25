import time, uuid
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth import CurrentUser, get_current_user, require_roles
from app.db import get_session
from app.errors import AppError
from app.models import User, Offer, Order, Rider
from app.redis_client import r

router = APIRouter(prefix="/api/riders", tags=["riders"])
class LocationIn(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)

@router.post("/{rider_id}/location")
async def update_location(
    rider_id: uuid.UUID,
    body: LocationIn,
    user: CurrentUser = Depends(require_roles("rider")),
    session: AsyncSession = Depends(get_session)
):
    if user.id != rider_id:
        raise AppError(403, "FORBIDDEN", "Cannot update another rider location")

    rider_user = await session.get(User, rider_id)
    if not rider_user:
        raise AppError(404, "RIDER_NOT_FOUND", "Rider not found")

    now = int(time.time())

    rider_user.lat = body.lat
    rider_user.lng = body.lng
    await session.commit()

    await r.geoadd("riders:geo", [body.lng, body.lat, str(rider_id)])
    await r.set(f"rider:last_seen:{rider_id}", now, ex=180)

    return {
        "rider_id": str(rider_id),
        "lat": body.lat,
        "lng": body.lng,
        "updated_at": now
    }
    if user.id != rider_id: raise AppError(403, "FORBIDDEN", "Cannot update another rider location")
    now = int(time.time())
    await r.geoadd("riders:geo", [(body.lng, body.lat, str(rider_id))])
    await r.set(f"rider:last_seen:{rider_id}", now, ex=180)
    return {"rider_id": str(rider_id), "lat": body.lat, "lng": body.lng, "updated_at": now}

@router.get("/{rider_id}/offers")
async def rider_offers(rider_id: uuid.UUID, user: CurrentUser = Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    if user.role != "admin" and user.id != rider_id: raise AppError(403, "FORBIDDEN", "Not your offers")
    rows = (await session.execute(select(Offer).where(Offer.rider_id == rider_id, Offer.status == "PENDING"))).scalars().all()
    return {"offers": [{"offer_id": str(x.id), "order_id": str(x.order_id), "expires_at": x.expires_at.isoformat()} for x in rows]}

@router.post("/{rider_id}/offers/{offer_id}/accept")
async def accept_offer(rider_id: uuid.UUID, offer_id: uuid.UUID, user: CurrentUser = Depends(require_roles("rider")), session: AsyncSession = Depends(get_session)):
    if user.id != rider_id: raise AppError(403, "FORBIDDEN", "Not your offer")
    async with session.begin():
        offer = await session.get(Offer, offer_id, with_for_update=True)
        if not offer or offer.rider_id != rider_id: raise AppError(404, "OFFER_NOT_FOUND", "Offer not found")
        if offer.status != "PENDING" or offer.expires_at.timestamp() < time.time(): raise AppError(409, "OFFER_EXPIRED", "Offer is no longer available")
        order = await session.get(Order, offer.order_id, with_for_update=True)
        rider = await session.get(Rider, rider_id, with_for_update=True)
        if order.status != "READY" or order.rider_id is not None: raise AppError(409, "ORDER_UNAVAILABLE", "Order already assigned")
        if rider.load >= rider.capacity: raise AppError(409, "RIDER_AT_CAPACITY", "Rider is at capacity")
        order.rider_id = rider_id; rider.load += 1; offer.status = "ACCEPTED"
    return {"accepted": True, "order_id": str(offer.order_id)}
