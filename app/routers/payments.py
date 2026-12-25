import hashlib, hmac, json, time
from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.db import get_session
from app.errors import AppError
from app.models import Order, PaymentEvent

router = APIRouter(prefix="/api/payments", tags=["payments"])

@router.post("/webhook")
async def payment_webhook(request: Request, x_signature: str = Header(..., alias="X-Signature"), session: AsyncSession = Depends(get_session)):
    raw = await request.body()
    try:
        ts_text, sig_text = x_signature.split(",", 1)
        ts = int(ts_text.split("=", 1)[1]); supplied = sig_text.split("=", 1)[1]
    except Exception:
        raise AppError(401, "BAD_SIGNATURE", "Malformed signature")
    if abs(int(time.time()) - ts) > 300: raise AppError(401, "STALE_SIGNATURE", "Webhook timestamp outside tolerance")
    expected = hmac.new(settings.webhook_secret.encode(), ts_text.split("=",1)[1].encode() + b"." + raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, supplied): raise AppError(401, "BAD_SIGNATURE", "Signature verification failed")
    try: event = json.loads(raw)
    except Exception: raise AppError(400, "BAD_JSON", "Invalid JSON")
    if event.get("type") != "payment.succeeded": return {"received": True, "ignored": True}
    data = event.get("data") or {}
    order_id = data.get("order_id")
    async with session.begin():
        existing = await session.get(PaymentEvent, event.get("id"))
        if existing: return {"received": True, "duplicate": True}
        order = await session.get(Order, order_id, with_for_update=True)
        if not order: raise AppError(404, "ORDER_NOT_FOUND", "Order not found")
        if str(order.total) != str(data.get("amount")): raise AppError(409, "AMOUNT_MISMATCH", "Payment amount does not match order")
        order.payment_status = "PAID"
        session.add(PaymentEvent(event_id=event["id"], order_id=order.id))
    return {"received": True, "paid": True}
