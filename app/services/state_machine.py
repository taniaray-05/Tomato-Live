from datetime import datetime, timezone
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.errors import AppError
from app.models import Order
from app.auth import CurrentUser
from app.redis_client import r

TRANSITIONS = {
    "PLACED": {"ACCEPTED": {"restaurant", "admin"}, "CANCELLED": {"customer", "restaurant", "admin"}},
    "ACCEPTED": {"READY": {"restaurant", "admin"}, "CANCELLED": {"customer", "restaurant", "admin"}},
    "READY": {"PICKED_UP": {"rider", "admin"}},
    "PICKED_UP": {"DELIVERED": {"rider", "admin"}},
}

async def change_status(session: AsyncSession, order_id, new_status: str, user: CurrentUser):
    async with session.begin():
        order = (await session.execute(select(Order).where(Order.id == order_id).with_for_update())).scalar_one_or_none()
        if order is None: raise AppError(404, "ORDER_NOT_FOUND", "Order not found")
        if user.role == "customer" and order.customer_id != user.id: raise AppError(403, "FORBIDDEN", "Not your order")
        if user.role == "restaurant" and order.restaurant_id != user.id: raise AppError(403, "FORBIDDEN", "Not your order")
        if user.role == "rider" and order.rider_id != user.id: raise AppError(403, "FORBIDDEN", "Not assigned to you")
        if new_status not in TRANSITIONS.get(order.status, {}): raise AppError(409, "ILLEGAL_TRANSITION", f"Cannot move from {order.status} to {new_status}")
        if user.role not in TRANSITIONS[order.status][new_status]: raise AppError(403, "FORBIDDEN", "Role cannot make this transition")
        if new_status == "ACCEPTED" and order.payment_status != "PAID": raise AppError(409, "PAYMENT_REQUIRED", "Order is not paid yet")
        order.status = new_status
        order.updated_at = datetime.now(timezone.utc)
        await session.flush()
    if new_status == "READY":
        await r.lpush("dispatch:queue", str(order_id))
    await session.refresh(order)
    return order
