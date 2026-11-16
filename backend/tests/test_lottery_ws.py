"""Exercise real WebSocket and HTTP routes against an isolated temporary database."""
import unittest
import tempfile
from contextlib import asynccontextmanager
from datetime import datetime
from unittest.mock import AsyncMock, patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.core.database import Base, get_db
from app.models.models import Station, User
from app.routers import ws, stations
from app.services import lottery
from app.core.security import create_access_token

class LotteryWebSocketTests(unittest.TestCase):
    def setUp(self):
        lottery._locks.clear()
        self.temp = tempfile.TemporaryDirectory()
        self.engine = create_async_engine(f'sqlite+aiosqlite:///{self.temp.name}/lottery.db')
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        @asynccontextmanager
        async def lifespan(app):
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            async with self.sessions() as db:
                db.add(User(id=1,username='owner',email='owner@test.invalid',role='admin'))
                db.add(Station(id=1,owner_id=1,callsign='Test radio',frequency=82.5,status='live',is_live=True,current_youtube_id='oldtrack001',playback_started_at=datetime.now()))
                await db.commit()
            yield
            await self.engine.dispose()
        self.app = FastAPI(lifespan=lifespan)
        self.app.include_router(ws.router)
        self.app.include_router(stations.router)
        async def get_test_db():
            async with self.sessions() as db:
                yield db
        self.app.dependency_overrides[get_db] = get_test_db
        self.patches = [patch.object(ws, 'async_session_factory', self.sessions),
            patch('app.services.dedicated.resolve_track_meta', new=AsyncMock(side_effect=lambda video: {'title':video,'duration_seconds':200})),
            patch('app.services.lottery.schedule_track_change')]
        for p in self.patches: p.start()

    def tearDown(self):
        for p in self.patches: p.stop()
        self.temp.cleanup()

    def receive(self, socket, kind):
        for _ in range(12):
            event=socket.receive_json()
            if event['type']==kind: return event
        self.fail(f'Missing {kind}')

    def exercise_round(self, token=''):
        with TestClient(self.app) as client:
            with client.websocket_connect('/ws/1'+token) as socket:
                self.receive(socket,'welcome')
                socket.send_json({'type':'youtube_request','url':'https://youtu.be/candidate01'})
                self.assertEqual(len(self.receive(socket,'lottery_update')['candidates']),1)
                self.receive(socket,'lottery_entered')
                self.assertEqual(client.get('/api/stations').json()['stations'][0]['current_youtube_id'],'oldtrack001')
                socket.send_json({'type':'youtube_request','url':'candidate02'})
                self.receive(socket,'lottery_entered')
                self.assertEqual(len(client.get('/api/stations/1/lottery').json()['candidates']),2)
                response=client.post('/api/stations/1/track-ended',json={'video_id':'oldtrack001'})
                self.assertEqual(response.json()['action'],'lottery')
                self.receive(socket,'lottery_drawn')
                self.assertEqual(client.get('/api/stations/1/lottery').json()['candidates'],[])
                current=client.get('/api/stations').json()['stations'][0]['current_youtube_id']
                self.assertIn(current,['candidate01','candidate02'])

    def test_guest_requests_enter_and_round_resets(self):
        self.exercise_round()

    def test_administrator_requests_do_not_interrupt_current_song(self):
        self.exercise_round('?token='+create_access_token(1))
