"""One equally weighted ticket per song, drawn only at track boundaries."""
import asyncio
import random
from datetime import datetime, timedelta
from functools import wraps

from sqlalchemy import select, delete
from app.models.models import LotteryCandidate, Station
from app.services.websocket_manager import manager
from app.services.sessions import record_track
from app.services.dj_announce import schedule_track_change

_locks = {}

def station_lock(station_id):
    return _locks.setdefault(station_id, asyncio.Lock())

def serialized_advance(function):
    @wraps(function)
    async def wrapped(db, station, *args, **kwargs):
        expected = (station.current_youtube_id, station.playback_started_at)
        async with station_lock(station.id):
            await db.refresh(station)
            if expected != (station.current_youtube_id, station.playback_started_at):
                return False
            return await function(db, station, *args, **kwargs)
    return wrapped

async def candidates(db, station_id):
    rows = (await db.execute(select(LotteryCandidate).where(
        LotteryCandidate.station_id == station_id).order_by(LotteryCandidate.id))).scalars().all()
    return list(rows)

async def broadcast_candidates(db, station_id):
    await manager.broadcast(station_id, {"type": "lottery_update", "candidates": [r.to_dict() for r in await candidates(db, station_id)]})

async def enter(db, station_id, video_id, name):
    # Metadata requests happen outside the station lock so playback is not delayed.
    from app.services.dedicated import resolve_track_meta
    meta = await resolve_track_meta(video_id)
    async with station_lock(station_id):
        station = await db.get(Station, station_id, populate_existing=True)
        if station is None:
            raise ValueError("放送局が見つかりません")
        if station.current_youtube_id == video_id:
            raise ValueError("この曲はすでに再生中です")
        pending = await candidates(db, station_id)
        if any(row.youtube_id == video_id for row in pending):
            raise ValueError("この曲はすでに抽選候補に入っています")
        if len(pending) >= 100:
            raise ValueError("候補が100曲に達しました。次の抽選をお待ちください")
        entry = LotteryCandidate(station_id=station_id, youtube_id=video_id,
            title=meta["title"], duration_seconds=meta["duration_seconds"], requested_by_name=name)
        db.add(entry)
        await db.commit()
        await broadcast_candidates(db, station_id)
        return entry

async def draw_next(db, station, now=None):
    """Caller holds station_lock. The entire round is cleared after choosing one winner."""
    pending = await candidates(db, station.id)
    if not pending or station.status != "live":
        return False
    winner = random.choice(pending)
    station.current_youtube_id = winner.youtube_id
    station.playback_started_at = now or datetime.now()
    station.track_duration_sec = winner.duration_seconds
    await db.execute(delete(LotteryCandidate).where(LotteryCandidate.station_id == station.id))
    await db.commit()
    from app.services.bot_dj import set_duration
    set_duration(winner.youtube_id, winner.duration_seconds)
    track = await record_track(db, station.id, winner.youtube_id, title=winner.title)
    await manager.broadcast(station.id, {"type": "track_update", "youtube_video_id": winner.youtube_id,
        "playback_started_at": station.playback_started_at.isoformat(), "track": track.to_dict() if track else None})
    await manager.broadcast(station.id, {"type": "lottery_drawn", "winner": winner.to_dict()})
    await broadcast_candidates(db, station.id)
    schedule_track_change(station.id, winner.youtube_id, winner.title)
    return True

@serialized_advance
async def advance_normal(db, station, now=None):
    now = now or datetime.now()
    if station.status != "live":
        return False
    pending = await candidates(db, station.id)
    if not pending:
        return False
    if station.current_youtube_id and station.playback_started_at:
        from app.services.bot_dj import play_limit_seconds
        duration = await play_limit_seconds(station.current_youtube_id)
        if now < station.playback_started_at + timedelta(seconds=duration):
            return False
    # Give an idle station a short collection window before its first draw.
    if not station.current_youtube_id and pending and now < pending[0].created_at + timedelta(seconds=10):
        return False
    return await draw_next(db, station, now)
