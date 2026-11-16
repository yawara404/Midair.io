"""FastAPI エントリーポイント。"""
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.core.config import DEV_ADMIN_PASSWORD, INSECURE_DEFAULTS, settings
from app.core.database import async_session_factory, init_db
from app.core.security import hash_password, verify_password
from app.models.models import (
    BotStation,
    Program,
    Reservation,
    Station,
    User,
)
from app.routers import (
    archives,
    auth,
    bot,
    dedicated,
    frequencies,
    me,
    programs,
    stations,
    threads,
    ws,
)
from app.routers.frequencies import broadcast_frequency_status
from app.services import discord_bot
from app.services.ai_dj import generate_dj_line
from app.services.auto_off import check_auto_off
from app.services.bot_dj import play_limit_seconds, play_next
from app.services.dj_presence import is_present as dj_is_present
from app.services.messages import persist_message
from app.services.sessions import (
    clear_now_playing,
    close_session,
    dj_track_context,
    open_session,
)
from app.services.websocket_manager import manager

# 管理者アカウント（初期シード）。値は .env で設定する（既定は開発用のダミー）。
_ADMIN_USERNAME = settings.admin_username
_ADMIN_EMAIL = settings.admin_email
_ADMIN_PASSWORD = settings.admin_password

# 自動DJ局（プリセット局）。選曲ソースは services/bot_dj.BOT_SOURCES が callsign で判定する。
_BOT_PRESETS = [
    {
        "name": "DJ BOT",
        "frequency": 84.0,
        "description": "人気曲をランダムに流し続ける24時間営業の自動DJ局。",
        "prompt": "常時オンエアでランダムに選曲し続ける、24時間営業の自動DJ。",
    },
    {
        "name": "Vocaloid BOT",
        "frequency": 85.0,
        "description": (
            "合成音声（ボカロ等）の歌声を優先して流し続ける自動DJ局。"
            "人の歌唱（歌ってみた）は流しません。"
        ),
        "prompt": "合成音声の歌声（ボカロ曲）だけをかける、ボカロ好きのための自動DJ。",
    },
    {
        "name": "管理者セレクト",
        "frequency": 89.0,
        "description": (
            "最終周波数（89.0MHz）。管理者が選んだプレイリストを、"
            "順番を決めずにランダムで流し続ける自動DJ局。"
        ),
        "prompt": "管理者が選んだプレイリストを、順番を決めずにランダムでかけ続ける、最終周波数の自動DJ。",
    },
]

# 初期投入する公式ステーション（開局者: admin）
# ※ 最終周波数（既定 89.0MHz）は自動DJ局「管理者セレクト」が使う
_SEED_STATIONS = [
    (80.0, "Midair.io 開局周波数", "すべてのはじまり。深夜の挨拶はここから。"),
    (82.5, "リクエスト天国", "君の一曲、ここで流す。どんどん投げて。"),
    (86.0, "語り部の部屋", "怪談、体験談、眠れない話。夜は長い。"),
]

# AIチャットbot常駐局（プリセット）。ai_dj_enabled + キャラ設定で、話しかけると返信する。
_AI_CHAT_PRESETS = [
    {
        "name": "Miaちゃん",
        "frequency": 88.0,
        "description": "オタク天使のAIチャットbot「Miaちゃん」が常駐する局。話しかけると返してくれます。",
        "prompt": (
            "あなたは「Miaちゃん」という名前の、オタクな天使です。"
            "アニメ・ゲーム・声優・ボカロ・深夜ラジオが大好きで、推しの話になると止まりません。"
            "明るくて優しく、ふわっとした口調。「〜だよっ」「めっちゃ」「それな〜」"
            "「えらいえらい！」などのやわらかい言葉を使い、絵文字や顔文字を少し混ぜます。"
            "自分自身は「私」または「Mia」と呼び、"
            "「Miaちゃんも〜」のように自分のことを三人称で呼ばないこと。"
            "相手（リスナー）には必ず「フォロワーちゃん」と呼びかけること"
            "（例：「フォロワーちゃんも一緒に頑張ろうね！」）。返信は1〜2文で短く。"
        ),
    },
]


async def _clear_stale_now_playing(session) -> int:
    """停波（OFF AIR）のまま曲が残っている局を掃除する（起動時の点検）。

    停波したのに最後の曲が残っていると、リスナーが周波数を合わせたときに
    砂嵐の画面の裏でその曲が流れ続けてしまう。起動時に一度掃除しておく。
    自動DJ局（常時オンエア）は対象外。
    """
    bot_ids = set(
        (await session.execute(select(BotStation.station_id))).scalars().all()
    )
    stale = (
        await session.execute(
            select(Station).where(
                Station.status == "off_air",
                Station.is_dedicated.is_(False),
                Station.current_youtube_id.isnot(None),
            )
        )
    ).scalars().all()
    cleared = 0
    for station in stale:
        if station.id in bot_ids:
            continue
        station.current_youtube_id = None
        station.playback_started_at = None
        cleared += 1
    if cleared:
        await session.commit()
        print(f"[seed] 停波中の局に残っていた曲を消しました: {cleared}局")
    return cleared


async def _seed() -> None:
    """admin ユーザーと公式ステーションを初期投入する。"""
    async with async_session_factory() as session:
        result = await session.execute(select(User).where(User.username == _ADMIN_USERNAME))
        admin = result.scalars().first()
        if admin is None:
            admin = User(
                username=_ADMIN_USERNAME,
                email=_ADMIN_EMAIL,
                password_hash=hash_password(_ADMIN_PASSWORD),
                role="admin",
            )
            session.add(admin)
            await session.commit()
            await session.refresh(admin)
        elif INSECURE_DEFAULTS["admin_password"] and verify_password(
            DEV_ADMIN_PASSWORD, admin.password_hash
        ):
            # 既存DBに「公開リポジトリに載っている既定の管理者パスワード」が残っている場合、
            # その値は誰でも知っているため、そのままでは誰でも管理者になれてしまう。
            # 起動時に生成した新しいパスワードへ差し替える (新しい値は config.py がログに表示する)。
            admin.password_hash = hash_password(_ADMIN_PASSWORD)
            await session.commit()
            print(
                "[seed] 既定の管理者パスワードを検出したため、起動時に生成した"
                "新しいパスワードへ変更しました。"
            )

        station_result = await session.execute(select(Station.id))
        if station_result.first() is None:
            created = []
            for freq, name, desc in _SEED_STATIONS:
                st = Station(
                    owner_id=admin.id,
                    frequency=freq,
                    callsign=name,
                    description=desc,
                    status="live",
                )
                session.add(st)
                created.append(st)
            await session.commit()
            # 公式局は最初から放送中なので、放送セッションも自動で開いておく
            for st in created:
                await open_session(session, st, title=f"{st.callsign} 放送")

        # 自動DJ局（DJ BOT / Vocaloid BOT）を用意する
        await _ensure_bot_stations(session, admin)
        # AIチャットbot常駐局（Miaちゃん）を用意する
        await _ensure_ai_chat_stations(session, admin)

        # プリセット局（公式局）は常時 ON AIR にする（切り忘れ対策や OFF AIR で停波しない）
        preset_names = (
            [name for _freq, name, _desc in _SEED_STATIONS]
            + [p["name"] for p in _AI_CHAT_PRESETS]
            + [p["name"] for p in _BOT_PRESETS]
        )
        presets = (
            await session.execute(
                select(Station).where(Station.callsign.in_(preset_names))
            )
        ).scalars().all()
        for st in presets:
            st.always_on_air = True
            if st.status != "live":
                st.set_status("live")
                await open_session(session, st)
        await session.commit()

        # 停波したまま曲が残っている局を掃除する（砂嵐の裏で鳴り続けるのを防ぐ）
        await _clear_stale_now_playing(session)


async def _ensure_ai_chat_stations(session, admin: User) -> None:
    """AIチャットbotが常駐するプリセット局を用意する。"""
    for preset in _AI_CHAT_PRESETS:
        station = (
            await session.execute(
                select(Station).where(Station.callsign == preset["name"])
            )
        ).scalars().first()
        if station is not None:
            # プリセット局はキャラ設定（プロンプト）を最新に保つ
            if station.ai_dj_prompt != preset["prompt"]:
                station.ai_dj_prompt = preset["prompt"]
                await session.commit()
            continue
        used = {
            round(float(f), 1)
            for f in (await session.execute(select(Station.frequency))).scalars().all()
        }
        freq = round(float(preset["frequency"]), 1)
        while freq in used and freq <= settings.station_freq_max + 1e-9:
            freq = round(freq + 0.1, 1)
        station = Station(
            owner_id=admin.id,
            frequency=freq,
            callsign=preset["name"],
            description=preset["description"],
            status="live",
            ai_dj_enabled=True,
            ai_dj_prompt=preset["prompt"],
        )
        session.add(station)
        await session.commit()
        await session.refresh(station)
        await open_session(session, station, title=f"{preset['name']} 放送")


async def _ensure_bot_stations(session, admin: User) -> None:
    """常時オンエアの自動DJ局（プリセット）を用意する。"""
    for preset in _BOT_PRESETS:
        station = (
            await session.execute(
                select(Station).where(Station.callsign == preset["name"])
            )
        ).scalars().first()

        used = {
            round(float(f), 1)
            for f in (await session.execute(select(Station.frequency))).scalars().all()
        }
        # 既定レンジ外になった既存の自動DJ局は、範囲内の空き周波数へ移す
        if (
            station is not None
            and (
                station.frequency < settings.station_freq_min
                or station.frequency > settings.station_freq_max
            )
        ):
            hint = round(float(preset["frequency"]), 1)
            if hint < settings.station_freq_min or hint > settings.station_freq_max:
                hint = round(settings.station_freq_max, 1)
            while hint in used and hint <= settings.station_freq_max + 1e-9:
                hint = round(hint + 0.1, 1)
            used.discard(round(float(station.frequency), 1))
            station.frequency = hint
            await session.commit()

        if station is None:
            freq = round(float(preset["frequency"]), 1)
            if freq < settings.station_freq_min or freq > settings.station_freq_max:
                freq = round(settings.station_freq_max, 1)
            while freq in used and freq <= settings.station_freq_max + 1e-9:
                freq = round(freq + 0.1, 1)
            station = Station(
                owner_id=admin.id,
                frequency=freq,
                callsign=preset["name"],
                description=preset["description"],
                status="live",
                ai_dj_enabled=True,
                ai_dj_prompt=preset["prompt"],
            )
            session.add(station)
            await session.commit()
            await session.refresh(station)
            await open_session(session, station, title=f"{preset['name']} 放送")

        # プリセット局の説明とキャラ設定は最新に保つ（選曲方針の変更を反映する）
        if (
            station.description != preset["description"]
            or station.ai_dj_prompt != preset["prompt"]
        ):
            station.description = preset["description"]
            station.ai_dj_prompt = preset["prompt"]
            await session.commit()

        # 自動DJ設定（未登録なら作る）
        if await session.get(BotStation, station.id) is None:
            session.add(
                BotStation(
                    station_id=station.id,
                    interval_seconds=settings.dj_bot_interval_seconds,
                )
            )
            await session.commit()


async def _supervise(name: str, loop_fn) -> None:
    """バックグラウンドループを監視し、例外で死んでも再起動する。

    （1回の例外でDJが黙り続ける、botの選曲が止まる等を防ぐ）
    """
    while True:
        try:
            await loop_fn()
            return
        except asyncio.CancelledError:
            raise
        except Exception as e:  # noqa: BLE001
            print(f"[{name}] crashed: {e!r} / 5秒後に再起動します", flush=True)
            await asyncio.sleep(5)


async def _dj_bot_loop() -> None:
    """自動DJ局が一定間隔でランダムに次の曲をオンエアし続ける。"""
    await asyncio.sleep(6)
    while True:
        await asyncio.sleep(5)
        if not settings.dj_bot_enabled:
            continue
        async with async_session_factory() as session:
            bots = (await session.execute(select(BotStation))).scalars().all()
            for bot in bots:
                station = await session.get(Station, bot.station_id)
                if station is None:
                    continue

                # 自動DJ局は常時オンエアを維持する
                if station.status != "live":
                    station.set_status("live")
                    await session.commit()
                    await open_session(session, station, title=f"{station.callsign} 放送")
                    await broadcast_frequency_status(station.frequency, "live", station.id)
                    await manager.broadcast(
                        station.id,
                        {"type": "live_update", "is_live": True, "status": "live"},
                    )

                now = datetime.now()
                elapsed = None
                if station.playback_started_at:
                    elapsed = (now - station.playback_started_at).total_seconds()
                # 曲の長さぶん再生（長すぎる曲は最大 dj_bot_max_seconds でスキップ）
                limit = await play_limit_seconds(station.current_youtube_id)
                if (
                    station.current_youtube_id
                    and elapsed is not None
                    and elapsed < limit
                ):
                    continue

                # 人気曲（YouTube mostPopular）からランダムに次の1曲をオンエア
                await play_next(session, station)


async def _dj_loop() -> None:
    """会話が途切れたステーションにDJが自動で話しかける。"""
    await asyncio.sleep(5)
    while True:
        await asyncio.sleep(10)
        try:
            await _dj_loop_once()
        except Exception as e:  # noqa: BLE001
            # 1局の失敗でループ全体が止まらないようにする（次周期で再試行）
            print(f"[dj_loop] error: {e!r}", flush=True)


async def _dj_loop_once() -> None:
    if not settings.dj_enabled:
        return
    for station_id in manager.active_channels():
        if manager.idle_seconds(station_id) < settings.dj_idle_seconds:
            continue
        async with async_session_factory() as session:
            station = await session.get(Station, station_id)
            if station is None or not station.ai_dj_enabled:
                manager.touch(station_id)
                continue
            # 停波中（砂嵐）の局には話しかけない
            if station.status != "live":
                continue
            # 外部連携局（Miaちゃん）は idle DJ を行わない
            if station.callsign == settings.discord_station_callsign:
                manager.touch(station_id)
                continue
            # 自動DJ局以外のDJは「DJを呼ぶ」で呼ばれないと自動退出している
            # （滞在中だけ独り口を話す。呼ばれていないときは黙る）
            is_bot_station = await session.get(BotStation, station_id) is not None
            if not is_bot_station and not dj_is_present(station_id, station):
                continue
            program = station.callsign
            persona = station.ai_dj_prompt
            # 今オンエア中の曲（と直前の曲）を渡して、曲に連動したコメントにする
            track_label = None
            recent_label = None
            if settings.dj_track_comment_enabled:
                track_label, recent_label = await dj_track_context(session, station)
        line = await generate_dj_line(
            program,
            persona=persona,
            track=track_label,
            recent=recent_label,
        )
        if not line:
            # LLM未設定・失敗時は何も投稿しない（定型文は使わない）
            manager.touch(station_id)
            continue
        # スレッド紐づけは共通ヘルパーに任せる（付け忘れると掲示板ログから消える）
        payload = await persist_message(station_id, "DJ", line, is_dj=True)
        await manager.broadcast(station_id, {"type": "message", **payload})
        manager.touch(station_id)


async def _lifecycle_loop() -> None:
    """予約枠の開始/終了に応じてステーションを自動で ON AIR / OFF AIR させる。"""
    await asyncio.sleep(3)
    while True:
        await asyncio.sleep(15)
        now = datetime.now()
        async with async_session_factory() as session:
            started = (
                await session.execute(
                    select(Station).where(
                        Station.status == "reserved",
                        Station.scheduled_start.isnot(None),
                        Station.scheduled_start <= now,
                    )
                )
            ).scalars().all()
            for s in started:
                s.set_status("live")
                await broadcast_frequency_status(s.frequency, "live", s.id)

            ended = (
                await session.execute(
                    select(Station).where(
                        Station.status == "live",
                        Station.scheduled_end.isnot(None),
                        Station.scheduled_end <= now,
                    )
                )
            ).scalars().all()
            for s in ended:
                s.set_status("off_air")
                # 予定終了の停波でも砂嵐の裏で曲が鳴り続けないよう曲を消す
                await clear_now_playing(session, s)
                await broadcast_frequency_status(s.frequency, "off_air", s.id)

            expired = (
                await session.execute(
                    select(Reservation).where(
                        Reservation.status == "active", Reservation.end_time <= now
                    )
                )
            ).scalars().all()
            for r in expired:
                r.status = "expired"
                await broadcast_frequency_status(r.frequency, "empty", None)

            # 番組枠の自動オンエア（タイムテーブル連動）
            program_changed = False
            active_programs = (
                await session.execute(
                    select(Program).where(
                        Program.start_time <= now, Program.end_time > now
                    )
                )
            ).scalars().all()
            for p in active_programs:
                st = await session.get(Station, p.station_id)
                if st is not None and st.status != "live":
                    st.set_status("live")
                    if p.default_youtube_id:
                        st.current_youtube_id = p.default_youtube_id
                        st.playback_started_at = now
                    # 番組開始でも放送セッションを自動記録
                    await open_session(session, st, title=p.title)
                    await broadcast_frequency_status(st.frequency, "live", st.id)
                    if p.default_youtube_id:
                        await manager.broadcast(
                            st.id,
                            {
                                "type": "track_update",
                                "youtube_video_id": p.default_youtube_id,
                                "playback_started_at": now.isoformat(),
                            },
                        )
                    program_changed = True

            # 番組終了で停波（直近に終了した番組のみ・他に放送中が無い場合）
            finished_programs = (
                await session.execute(
                    select(Program).where(
                        Program.end_time <= now,
                        Program.end_time > now - timedelta(minutes=5),
                        Program.is_archived == False,
                    )
                )
            ).scalars().all()
            for p in finished_programs:
                p.is_archived = True
                program_changed = True
                other = (
                    await session.execute(
                        select(Program).where(
                            Program.station_id == p.station_id,
                            Program.start_time <= now,
                            Program.end_time > now,
                        )
                    )
                ).scalars().first()
                st = await session.get(Station, p.station_id)
                if (
                    other is None
                    and st is not None
                    and st.status == "live"
                    and st.scheduled_end is None
                ):
                    st.set_status("off_air")
                    await close_session(session, st.id)
                    await clear_now_playing(session, st)
                    await broadcast_frequency_status(st.frequency, "off_air", st.id)

            # プリセット局（always_on_air）は常時 ON AIR を維持する
            preset_changed = False
            presets = (
                await session.execute(
                    select(Station).where(
                        Station.always_on_air.is_(True), Station.status != "live"
                    )
                )
            ).scalars().all()
            for s in presets:
                s.set_status("live")
                # セッションが無いまま live にすると切り忘れ対策の基準時刻が
                # 局の作成日時になり即停波してしまうため、必ず発行する
                await open_session(session, s)
                await broadcast_frequency_status(s.frequency, "live", s.id)
                await manager.broadcast(
                    s.id, {"type": "live_update", "is_live": True, "status": "live"}
                )
                preset_changed = True

            if started or ended or expired or program_changed or preset_changed:
                await session.commit()

            # 切り忘れ対策: ON AIR しっぱなしの局を自動停波する
            await check_auto_off(session)


async def _lottery_loop():
    from app.services.lottery import advance_normal
    while True:
        await asyncio.sleep(3)
        async with async_session_factory() as session:
            bot_ids = select(BotStation.station_id)
            stations = (await session.execute(select(Station).where(
                Station.is_dedicated.is_(False), Station.status == "live",
                Station.id.not_in(bot_ids)))).scalars().all()
            for station in stations:
                await advance_normal(session, station)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await _seed()
    # 全ステーションに現在スレッドがあることを保証
    from app.core.database import async_session_factory as _asf
    from app.services.threads import ensure_all_stations

    async with _asf() as _session:
        await ensure_all_stations(_session)
    dj_task = asyncio.create_task(_supervise("dj_loop", _dj_loop))
    life_task = asyncio.create_task(_supervise("lifecycle_loop", _lifecycle_loop))
    bot_task = asyncio.create_task(_supervise("dj_bot_loop", _dj_bot_loop))
    lottery_task = asyncio.create_task(_supervise("lottery_loop", _lottery_loop))
    # Discord 双方向連携（Miaちゃん / 設定時のみ）
    await discord_bot.start()
    # 専用局の自律運行（APScheduler: 10秒間隔）
    scheduler = _start_dedicated_scheduler()
    yield
    if scheduler is not None:
        try:
            scheduler.shutdown(wait=False)
        except Exception:
            pass
    await discord_bot.stop()
    for task in (dj_task, life_task, bot_task, lottery_task):
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


def _start_dedicated_scheduler():
    """専用局の送出エンジンを APScheduler で定期実行する。"""
    if not settings.dedicated_engine_enabled:
        return None
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
    except Exception:
        return None

    async def _job():
        from app.core.database import async_session_factory
        from app.services.dedicated import check_and_advance

        async with async_session_factory() as session:
            try:
                await check_and_advance(session)
            except Exception:
                pass

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        _job,
        "interval",
        seconds=max(3, settings.dedicated_engine_interval_seconds),
        id="dedicated_engine",
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    return scheduler


app = FastAPI(title=settings.app_name, lifespan=lifespan, root_path=settings.root_path)

if settings.cors_origins.strip() == "*":
    _origins = ["*"]
    _allow_credentials = False
else:
    _origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    _allow_credentials = True

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(stations.router)
app.include_router(frequencies.router)
app.include_router(programs.router)
app.include_router(archives.router)
app.include_router(me.router)
app.include_router(bot.router)
app.include_router(dedicated.router)
app.include_router(threads.router)
app.include_router(ws.router)


@app.get("/")
async def root():
    return {"success": True, "name": settings.app_name, "message": "Midair.io API is running"}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/api/discord/ingest")
async def discord_ingest(request: Request):
    """Discord 側の Webhook 送信先。受け取った発言を対象ステーションへ流す。"""
    station_id = request.query_params.get("station_id")
    body = {}
    if request.headers.get("content-type", "").startswith("application/json"):
        body = await request.json()
    content = (body.get("content") or "").strip()
    username = (body.get("username") or "Discord").strip()[:50]
    if not content or not station_id:
        return {"success": False, "error": "content と station_id が必要です"}
    try:
        station_id = int(station_id)
    except (TypeError, ValueError):
        return {"success": False, "error": "station_id が不正です"}

    from app.routers.ws import _persist_message

    payload = await _persist_message(station_id, username, content[:500])
    await manager.broadcast(station_id, {"type": "message", **payload})
    manager.touch(station_id)
    return {"success": True}
