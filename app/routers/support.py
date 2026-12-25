import uuid
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth import CurrentUser, get_current_user
from app.db import get_session
from app.errors import AppError
from app.models import Order

router = APIRouter(prefix="/api/support", tags=["support"])
class Question(BaseModel):
    order_id: uuid.UUID
    question: str = Field(min_length=3, max_length=500)

@router.post("/ask")
async def ask(body: Question, user: CurrentUser = Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    order = await session.get(Order, body.order_id)
    if not order: raise AppError(404, "ORDER_NOT_FOUND", "Order not found")
    if user.role != "admin" and user.id not in {order.customer_id, order.restaurant_id, order.rider_id}: raise AppError(403, "FORBIDDEN", "Cannot access this order")
    q = body.question.lower()
    if "where" in q or "location" in q:
        answer = f"Your order is currently {order.status}. Rider assignment: {'assigned' if order.rider_id else 'not assigned yet'}."
    elif "late" in q or "delay" in q:
        answer = f"The current order status is {order.status}. A reliable delay estimate is not available yet."
    else:
        answer = f"Your order status is {order.status} and payment status is {order.payment_status}."
    return {"answer": answer, "order_id": str(order.id), "status": order.status, "delay_reason": "unknown"}
