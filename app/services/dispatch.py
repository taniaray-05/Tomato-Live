import asyncio, math, time, uuid
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from app.db import SessionLocal
from app.models import Order, Rider, Offer, User
from app.redis_client import r
from app.config import settings

def distance_m(lat1, lon1, lat2, lon2):
    radius = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2-lat1), math.radians(lon2-lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*radius*math.asin(math.sqrt(a))

async def dispatch_one(order_id):
    async with SessionLocal() as session:
        async with session.begin():
            order = await session.get(Order, uuid.UUID(order_id), with_for_update=True)
            if not order or order.status != "READY" or order.rider_id: return
            riders = (await session.execute(select(Rider, User).join(User, User.id == Rider.id).where(Rider.available.is_(True), Rider.load < Rider.capacity))).all()
            candidates = []
            for rider, user in riders:
                seen = await r.get(f"rider:last_seen:{rider.id}")
                if not seen or time.time() - float(seen) > settings.rider_offline_seconds: continue
                if user.lat is not None and user.lng is not None and order.pickup_lat is not None and order.pickup_lng is not None:
                    d = distance_m(order.pickup_lat, order.pickup_lng, user.lat, user.lng)
                    candidates.append((d, rider.id))
            candidates.sort(key=lambda x: x[0])
            for _, rider_id in candidates:
                offer = Offer(order_id=order.id, rider_id=rider_id, status="PENDING",
                              expires_at=datetime.now(timezone.utc) + timedelta(seconds=settings.offer_timeout_seconds))
                session.add(offer)
                try:
                    await session.flush()
                    return
                except Exception:
                    await session.rollback()
                    return

async def worker():
    while True:
        item = await r.brpop("dispatch:queue", timeout=5)
        if item:
            try: await dispatch_one(item[1])
            except Exception: await asyncio.sleep(1)
