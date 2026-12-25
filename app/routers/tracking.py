import asyncio, json, uuid
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth import CurrentUser, get_current_user
from app.db import get_session
from app.errors import AppError
from app.models import Order
from app.redis_client import r

router = APIRouter(prefix="/api/orders", tags=["tracking"])

@router.get("/{order_id}/track")
async def track_order(order_id: uuid.UUID, user: CurrentUser = Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    order = await session.get(Order, order_id)
    if not order: raise AppError(404, "ORDER_NOT_FOUND", "Order not found")
    if user.role != "admin" and user.id not in {order.customer_id, order.restaurant_id, order.rider_id}: raise AppError(403, "FORBIDDEN", "Cannot track this order")
    async def events():
        last = None
        for _ in range(120):
            current = await session.get(Order, order_id)
            loc = None
            if current.rider_id:
                coords = await r.geopos("riders:geo", str(current.rider_id))
                if coords and coords[0]:
                    loc = {"lng": float(coords[0][0]), "lat": float(coords[0][1])}
            payload = {"order_id": str(order_id), "status": current.status, "rider_location": loc, "eta_minutes": None}
            encoded = json.dumps(payload)
            if encoded != last:
                yield f"event: tracking\ndata: {encoded}\n\n"
                last = encoded
            await asyncio.sleep(5)
    return StreamingResponse(events(), media_type="text/event-stream")
