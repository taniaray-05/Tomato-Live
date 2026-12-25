import hashlib, uuid
from decimal import Decimal
from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth import CurrentUser, get_current_user, require_roles
from app.db import get_session
from app.errors import AppError
from app.models import IdempotencyKey, Order, User
from app.services.state_machine import change_status

router = APIRouter(prefix="/api/orders", tags=["orders"])
def order_dict(o):
    return {"id": str(o.id), "status": o.status, "total": float(o.total), "payment_status": o.payment_status,
            "customer_id": str(o.customer_id), "restaurant_id": str(o.restaurant_id), "rider_id": str(o.rider_id) if o.rider_id else None,
            "created_at": o.created_at.isoformat(), "updated_at": o.updated_at.isoformat()}
class OrderIn(BaseModel):
    restaurant_id: uuid.UUID
    total: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    drop_lat: float = Field(ge=-90, le=90)
    drop_lng: float = Field(ge=-180, le=180)
class StatusIn(BaseModel):
    status: str

@router.post("", status_code=201)
async def create_order(body: OrderIn, idempotency_key: str = Header(..., alias="Idempotency-Key", min_length=1, max_length=128),
                       user: CurrentUser = Depends(require_roles("customer")), session: AsyncSession = Depends(get_session)):
    digest = hashlib.sha256(body.model_dump_json().encode()).hexdigest()
    async with session.begin():
        claim = pg_insert(IdempotencyKey).values(user_id=user.id, key=idempotency_key, request_hash=digest, response={}).on_conflict_do_nothing().returning(IdempotencyKey.key)
        claimed = (await session.execute(claim)).first()
        if not claimed:
            previous = (await session.execute(select(IdempotencyKey).where(IdempotencyKey.user_id == user.id, IdempotencyKey.key == idempotency_key))).scalar_one()
            if previous.request_hash != digest: raise AppError(409, "IDEMPOTENCY_KEY_REUSED", "Key already used with a different body")
            if not previous.response: raise AppError(409, "REQUEST_IN_PROGRESS", "Retry shortly")
            return previous.response
        restaurant = await session.get(User, body.restaurant_id)
        if restaurant is None or restaurant.role != "restaurant": raise AppError(404, "RESTAURANT_NOT_FOUND", "Restaurant not found")
        customer = await session.get(User, user.id)
        order = Order(customer_id=user.id, restaurant_id=restaurant.id, total=body.total,
                      pickup_lat=restaurant.lat, pickup_lng=restaurant.lng, drop_lat=body.drop_lat, drop_lng=body.drop_lng)
        session.add(order); await session.flush()
        data = order_dict(order)
        await session.execute(IdempotencyKey.__table__.update().where(IdempotencyKey.user_id == user.id, IdempotencyKey.key == idempotency_key).values(response=data))
    return data

@router.get("/{order_id}")
async def get_order(order_id: uuid.UUID, user: CurrentUser = Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    order = await session.get(Order, order_id)
    if not order: raise AppError(404, "ORDER_NOT_FOUND", "Order not found")
    permitted = user.role == "admin" or (user.role == "customer" and order.customer_id == user.id) or (user.role == "restaurant" and order.restaurant_id == user.id) or (user.role == "rider" and order.rider_id == user.id)
    if not permitted: raise AppError(403, "FORBIDDEN", "Cannot view this order")
    return order_dict(order)

@router.post("/{order_id}/status")
async def set_status(order_id: uuid.UUID, body: StatusIn, user: CurrentUser = Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    return order_dict(await change_status(session, order_id, body.status.upper(), user))
