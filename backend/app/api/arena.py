"""Đấu trường 1-1 (WebSocket) + phòng thi đấu trực tiếp do giáo viên điều khiển."""

import asyncio
import secrets

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select

from app.core.deps import DB, CurrentUser, TeacherUser
from app.core.database import utcnow
from app.models import ArenaMatch, ArenaProfile, Exam, LiveRoom, Question, User
from app.models.enums import QuestionType, Role
from app.services import arena as A
from app.services.access import forbidden, not_found

router = APIRouter(tags=["Đấu trường"])


# ----------------------------------------------------------------- REST
@router.get("/arena/me", response_model=dict)
def arena_me(user: CurrentUser, db: DB):
    p = A.get_profile(db, user.id)
    db.commit()
    rank = db.scalar(select(func.count()).select_from(ArenaProfile).where(ArenaProfile.rating > p.rating)) + 1
    recent = db.scalars(select(ArenaMatch).where(or_(ArenaMatch.player1_id == user.id, ArenaMatch.player2_id == user.id))
                        .order_by(ArenaMatch.id.desc()).limit(10)).all()
    names = {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_(
        {m.player1_id for m in recent} | {m.player2_id for m in recent if m.player2_id})))}

    def row(m: ArenaMatch) -> dict:
        me_first = m.player1_id == user.id
        opp = m.player2_id if me_first else m.player1_id
        return {"id": m.id, "opponent": names.get(opp, "Rô-bốt") if opp else "Rô-bốt",
                "my_score": m.score1 if me_first else m.score2, "opp_score": m.score2 if me_first else m.score1,
                "result": "win" if m.winner_id == user.id else "draw" if m.score1 == m.score2 else "loss",
                "rating_change": m.rating_change1 if me_first else m.rating_change2, "created_at": m.created_at}

    next_tier = next(((f, n) for f, n in A.TIERS if f > p.rating), None)
    return {"rating": p.rating, "tier": A.tier_of(p.rating), "best_rating": p.best_rating, "wins": p.wins,
            "losses": p.losses, "draws": p.draws, "streak": p.streak, "rank": rank,
            "next_tier": {"name": next_tier[1], "at": next_tier[0]} if next_tier else None,
            "recent": [row(m) for m in recent], "online": len(A.lobby.online)}


@router.get("/arena/leaderboard", response_model=list[dict])
def leaderboard(db: DB, grade: int | None = None, limit: int = 50):
    stmt = select(ArenaProfile, User).join(User, User.id == ArenaProfile.user_id).where(User.role == Role.STUDENT)
    if grade:
        stmt = stmt.where(User.grade == grade)
    rows = db.execute(stmt.order_by(ArenaProfile.rating.desc()).limit(min(limit, 100))).all()
    return [{"rank": i + 1, "user_id": u.id, "name": u.full_name, "grade": u.grade, "school": u.school,
             "rating": p.rating, "tier": A.tier_of(p.rating), "wins": p.wins} for i, (p, u) in enumerate(rows)]


# ----------------------------------------------------------------- WS 1-1
@router.websocket("/ws/arena")
async def arena_ws(ws: WebSocket, db: DB, token: str | None = None):
    """Client gửi: {"type":"find","grade":7} | {"type":"answer","index":0,"answer":123} | {"type":"cancel"}"""
    await ws.accept()
    user = A.user_from_ws_token(db, token)
    if not user:
        await ws.send_json({"type": "error", "message": "Vui lòng đăng nhập"})
        await ws.close(4401)
        return
    profile = A.get_profile(db, user.id)
    db.commit()
    A.lobby.online.add(user.id)
    task: asyncio.Task | None = None
    grade = user.grade or 9

    async def play(g: int):
        me = A.Player(user_id=user.id, name=user.full_name, rating=A.get_profile(db, user.id).rating, ws=ws)
        db.commit()
        await ws.send_json({"type": "searching", "grade": g})
        opponent, initiator = await A.lobby.join(g, me)
        if not initiator:
            return  # trận do người kia khởi chạy, mình chỉ gửi đáp án
        if opponent is None:
            opponent = A.make_bot(me.rating)
        questions = A.pick_questions(db, g, A.QUESTIONS_PER_MATCH)
        db.commit()
        if len(questions) < 3:
            await ws.send_json({"type": "error", "message": "Chưa đủ câu hỏi cho lớp này"})
            return
        m = A.Match(g, me, opponent, questions)
        for p in m.players:
            if p.ws is not None:
                A.matches[p.user_id] = m
        try:
            result = await m.run()
            summary = A.save_match(db, m, result)
            await m.send({"type": "finished", "scores": {str(me.user_id): result["p1"],
                                                         str(opponent.user_id): result["p2"]}, **summary})
        finally:
            for p in m.players:
                A.matches.pop(p.user_id, None)

    try:
        while True:
            msg = await ws.receive_json()
            kind = msg.get("type")
            if kind == "find" and (task is None or task.done()) and user.id not in A.matches:
                grade = int(msg.get("grade") or grade)
                task = asyncio.create_task(play(max(1, min(12, grade))))
            elif kind == "answer":
                m = A.matches.get(user.id)
                if m:
                    m.submit(user.id, int(msg.get("index", -1)), msg.get("answer"))
            elif kind == "cancel":
                await A.lobby.leave(grade, user.id)
                if task and user.id not in A.matches:
                    task.cancel()
                await ws.send_json({"type": "cancelled"})
            elif kind == "ping":
                await ws.send_json({"type": "pong", "online": len(A.lobby.online)})
    except (WebSocketDisconnect, RuntimeError, ValueError):
        pass
    finally:
        A.lobby.online.discard(user.id)
        await A.lobby.leave(grade, user.id)
        if task and user.id not in A.matches:
            task.cancel()


# ----------------------------------------------------------------- phòng trực tiếp
class LiveRoomIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    exam_id: int | None = None
    grade: int | None = Field(default=None, ge=1, le=12)
    topic: str | None = None
    count: int = Field(default=10, ge=1, le=40)
    seconds_per_question: int = Field(default=20, ge=5, le=120)


@router.post("/teacher/live-rooms", response_model=dict, status_code=201)
def create_live_room(data: LiveRoomIn, user: TeacherUser, db: DB):
    if data.exam_id:
        exam = db.get(Exam, data.exam_id)
        if not exam:
            raise not_found("Đề")
        qids = [i.question_id for i in exam.items
                if i.question.type in (QuestionType.SINGLE_CHOICE, QuestionType.NUMERIC)]
    elif data.grade:
        stmt = select(Question.id).where(Question.grade == data.grade, Question.is_shared.is_(True),
                                         Question.type.in_([QuestionType.SINGLE_CHOICE, QuestionType.NUMERIC]))
        if data.topic:
            stmt = stmt.where(Question.topic == data.topic)
        pool = list(db.scalars(stmt))
        qids = A.random.sample(pool, min(data.count, len(pool)))
    else:
        raise HTTPException(400, "Chọn đề hoặc lớp")
    if not qids:
        raise HTTPException(400, "Không có câu trắc nghiệm/điền số phù hợp")
    while True:
        pin = f"{secrets.randbelow(900000) + 100000}"
        if not db.scalar(select(LiveRoom.id).where(LiveRoom.pin == pin, LiveRoom.status != "finished")):
            break
    room = LiveRoom(host_id=user.id, title=data.title, pin=pin, exam_id=data.exam_id, question_ids=qids,
                    seconds_per_question=data.seconds_per_question)
    db.add(room)
    db.commit()
    return {"id": room.id, "pin": room.pin, "title": room.title, "questions": len(qids)}


@router.get("/teacher/live-rooms", response_model=list[dict])
def my_live_rooms(user: TeacherUser, db: DB):
    rows = db.scalars(select(LiveRoom).where(LiveRoom.host_id == user.id).order_by(LiveRoom.id.desc()).limit(30)).all()
    return [{"id": r.id, "pin": r.pin, "title": r.title, "status": r.status, "questions": len(r.question_ids),
             "players": len(r.results or []), "created_at": r.created_at} for r in rows]


@router.get("/live/{pin}", response_model=dict)
def live_info(pin: str, db: DB):
    room = db.scalar(select(LiveRoom).where(LiveRoom.pin == pin, LiveRoom.status != "finished"))
    if not room:
        raise not_found("Phòng")
    game = A.live_games.get(pin)
    return {"title": room.title, "questions": len(room.question_ids), "players": len(game.players) if game else 0,
            "status": game.status if game else "waiting"}


@router.websocket("/ws/live/{pin}")
async def live_ws(ws: WebSocket, pin: str, db: DB, token: str | None = None):
    """Host gửi: start | next | reveal | end. Người chơi gửi: answer {index, answer}."""
    await ws.accept()
    user = A.user_from_ws_token(db, token)
    room = db.scalar(select(LiveRoom).where(LiveRoom.pin == pin, LiveRoom.status != "finished"))
    if not user or not room:
        await ws.send_json({"type": "error", "message": "Phòng không tồn tại hoặc chưa đăng nhập"})
        await ws.close(4404)
        return
    game = A.live_games.get(pin)
    if game is None:
        qs = [db.get(Question, i) for i in room.question_ids]
        game = A.LiveGame(room.id, pin, room.host_id, [q for q in qs if q], room.seconds_per_question)
        A.live_games[pin] = game
    db.commit()
    is_host = user.id == room.host_id
    timer: asyncio.Task | None = None

    async def auto_reveal(idx: int):
        await asyncio.sleep(game.seconds)
        if game.current == idx and game.status == "running":
            await game.reveal()

    if is_host:
        game.host = ws
        await ws.send_json({"type": "host", "title": room.title, "total": len(game.questions),
                            "players": [p.name for p in game.players.values()]})
    else:
        game.players[user.id] = A.LivePlayer(user.id, user.full_name, ws)
        await ws.send_json({"type": "joined", "title": room.title, "name": user.full_name})
        await game.broadcast({"type": "lobby", "players": [p.name for p in game.players.values()]})
    try:
        while True:
            msg = await ws.receive_json()
            kind = msg.get("type")
            if is_host and kind in ("start", "next"):
                if timer:
                    timer.cancel()
                await game.next_question()
                if game.status == "running":
                    timer = asyncio.create_task(auto_reveal(game.current))
                else:
                    room.status, room.results, room.finished_at = "finished", game.board(), utcnow()
                    db.commit()
            elif is_host and kind == "reveal" and game.status == "running":
                if timer:
                    timer.cancel()
                await game.reveal()
            elif is_host and kind == "end":
                room.status, room.results, room.finished_at = "finished", game.board(), utcnow()
                db.commit()
                await game.broadcast({"type": "finished", "board": game.board()})
                A.live_games.pop(pin, None)
                break
            elif not is_host and kind == "answer":
                res = game.answer(user.id, int(msg.get("index", -1)), msg.get("answer"))
                if res is not None:
                    await ws.send_json({"type": "answered", **res})
                    if game.host:
                        await game.host.send_json({"type": "progress", "answered": len(game.answers),
                                                   "players": len(game.players)})
                    if len(game.answers) == len(game.players) and game.status == "running":
                        if timer:
                            timer.cancel()
                        await game.reveal()
    except (WebSocketDisconnect, RuntimeError, ValueError):
        pass
    finally:
        if is_host:
            game.host = None
        else:
            game.players.pop(user.id, None)
            await game.broadcast({"type": "lobby", "players": [p.name for p in game.players.values()]})
