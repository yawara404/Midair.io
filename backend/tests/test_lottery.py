import asyncio
import unittest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.core.database import Base
from app.models.models import Station, User, LotteryCandidate, BotStation
from app.services import lottery
from app.services.bot_dj import play_next, set_duration
from app.services.dedicated import advance_station
from app.routers.stations import track_ended, BotReportIn2

class LotteryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        lottery._locks.clear()
        self.engine = create_async_engine('sqlite+aiosqlite:///:memory:')
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        self.db = self.sessions()
        self.db.add(User(id=1, username='test', email='test@example.test', role='admin'))
        self.station = Station(id=1, owner_id=1, frequency=82.5, callsign='Test station', status='live', is_live=True, current_youtube_id='oldtrack001', playback_started_at=datetime.now(), track_duration_sec=200)
        self.db.add(self.station)
        await self.db.commit()
        set_duration('oldtrack001', 200)
        self.patches = [patch('app.services.lottery.manager.broadcast', new_callable=AsyncMock), patch('app.services.lottery.record_track', new_callable=AsyncMock, return_value=None), patch('app.services.lottery.schedule_track_change'), patch('app.services.dedicated.resolve_track_meta', new=AsyncMock(side_effect=lambda video: {'title':video,'duration_seconds':200}))]
        for item in self.patches: item.start()

    async def asyncTearDown(self):
        for item in self.patches: item.stop()
        await self.db.close()
        await self.engine.dispose()

    async def add(self, video='candidate01', station_id=1):
        return await lottery.enter(self.db, station_id, video, 'listener')

    async def test_submit_does_not_interrupt_and_duplicate_has_no_extra_ticket(self):
        await self.add()
        with self.assertRaisesRegex(ValueError, 'すでに抽選候補'):
            await self.add()
        self.assertEqual(len(await lottery.candidates(self.db, 1)), 1)
        await self.db.refresh(self.station)
        self.assertEqual(self.station.current_youtube_id, 'oldtrack001')

    async def test_playing_song_cannot_enter(self):
        with self.assertRaisesRegex(ValueError, '再生中'):
            await self.add('oldtrack001')

    async def test_winner_plays_and_every_candidate_in_round_is_reset(self):
        first = await self.add('candidate01')
        await self.add('candidate02')
        with patch('app.services.lottery.random.choice', return_value=first):
            self.assertTrue(await lottery.draw_next(self.db, self.station))
        self.assertEqual(self.station.current_youtube_id, 'candidate01')
        self.assertEqual(await lottery.candidates(self.db, 1), [])

    async def test_idle_station_has_collection_window(self):
        self.station.current_youtube_id = None
        self.station.playback_started_at = None
        await self.db.commit()
        await self.add()
        self.assertFalse(await lottery.advance_normal(self.db, self.station))
        self.assertTrue(await lottery.advance_normal(self.db, self.station, datetime.now()+timedelta(seconds=11)))

    async def test_song_plays_to_its_end_before_lottery(self):
        await self.add()
        self.assertFalse(await lottery.advance_normal(self.db, self.station))
        self.assertTrue(await lottery.advance_normal(self.db, self.station, datetime.now()+timedelta(seconds=201)))

    async def test_late_ended_report_does_not_draw_again(self):
        await self.add()
        self.assertEqual((await track_ended(1, BotReportIn2(video_id='oldtrack001'), self.db))['action'], 'lottery')
        await self.add('candidate02')
        self.assertEqual((await track_ended(1, BotReportIn2(video_id='oldtrack001'), self.db))['action'], 'ignored')
        self.assertEqual(len(await lottery.candidates(self.db, 1)), 1)

    async def test_off_air_station_is_not_started_by_draw(self):
        await self.add()
        self.station.set_status('off_air')
        await self.db.commit()
        self.assertFalse(await lottery.advance_normal(self.db, self.station))
        self.assertEqual(len(await lottery.candidates(self.db, 1)), 1)

    async def test_bot_uses_lottery_before_its_normal_source(self):
        await self.add()
        with patch('app.services.bot_dj.random_track', new_callable=AsyncMock) as normal:
            self.assertTrue(await play_next(self.db, self.station))
            normal.assert_not_awaited()
        self.assertEqual(self.station.current_youtube_id, 'candidate01')

    async def test_dedicated_station_uses_lottery_before_library(self):
        self.station.is_dedicated = True
        await self.db.commit()
        await self.add()
        self.assertTrue(await advance_station(self.db, self.station))
        self.assertEqual(self.station.current_youtube_id, 'candidate01')

    async def test_other_stations_candidates_are_not_reset(self):
        self.db.add(Station(id=2, owner_id=1, frequency=83, callsign='Other', status='live', is_live=True))
        await self.db.commit()
        await self.add('candidate02',2)
        await self.add()
        await lottery.draw_next(self.db, self.station)
        self.assertEqual(len(await lottery.candidates(self.db,2)),1)

    async def test_stale_concurrent_advances_only_draw_once(self):
        await self.add()
        other = self.sessions()
        try:
            stale = await other.get(Station, 1)
            # Simulate waiting behind another listener's finished report.
            lock = lottery.station_lock(1)
            await lock.acquire()
            pending = asyncio.create_task(play_next(other, stale))
            await asyncio.sleep(.01)
            await lottery.draw_next(self.db, self.station)
            lock.release()
            self.assertFalse(await pending)
        finally:
            await other.close()
