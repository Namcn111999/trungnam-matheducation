"""Đấu trường realtime.

Trạng thái trận nằm trong bộ nhớ của tiến trình (đủ cho 1 máy chủ, vài nghìn người chơi đồng thời).
Khi chạy nhiều worker/máy chủ: bật sticky session theo user ở load balancer, hoặc thay hàng đợi bằng Redis pub/sub.
"""

import asyncio
import random
import secrets
import time
from dataclasses import dataclass, field

from fastapi import WebSocket
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ArenaMatch, ArenaProfile, Question, User
from app.models.enums import QuestionType

QUESTIONS_PER_MATCH = 5
SECONDS_PER_QUESTION = 20
BOT_WAIT_SECONDS = 8
K_FACTOR = 32
PAUSE_SECONDS = 3  # nghỉ giữa các câu / trước khi bắt đầu

TIERS = [(0, "Đồng"), (1100, "Bạc"), (1250, "Vàng"), (1400, "Bạch kim"), (1600, "Kim cương"), (1800, "Cao thủ")]


def tier_of(rating: int) -> str:
    name = TIERS[0][1]
    for floor, label in TIERS:
        if rating >= floor:
            name = label
    return name


def expected(a: int, b: int) -> float:
    return 1 / (1 + 10 ** ((b - a) / 400))


def elo_delta(a: int, b: int, result: float) -> int:
    """result: 1 thắng, 0.5 hoà, 0 thua."""
    return round(K_FACTOR * (result - expected(a, b)))


def get_profile(db: Session, user_id: int) -> ArenaProfile:
    p = db.get(ArenaProfile, user_id)
    if not p:
        p = ArenaProfile(user_id=user_id, rating=1000, best_rating=1000)
        db.add(p)
        db.flush()
    return p


def pick_questions(db: Session, grade: int, n: int) -> list[Question]:
    ids = db.scalars(select(Question.id).where(Question.grade == grade, Question.is_shared.is_(True),
                                               Question.type.in_([QuestionType.SINGLE_CHOICE, QuestionType.NUMERIC]))).all()
    if len(ids) < n:  # thiếu câu thì lấy thêm lớp lân cận
        ids = db.scalars(select(Question.id).where(Question.grade.between(grade - 1, grade + 1), Question.is_shared.is_(True),
                                                   Question.type.in_([QuestionType.SINGLE_CHOICE, QuestionType.NUMERIC]))).all()
    chosen = random.sample(list(ids), min(n, len(ids)))
    return [db.get(Question, i) for i in chosen]


def public_question(q: Question) -> dict:
    return {"id": q.id, "content": q.content, "type": q.type,
            "choices": [{"id": c.id, "content": c.content} for c in q.choices]}


def check_answer(q: Question, answer) -> bool:
    if q.type == QuestionType.SINGLE_CHOICE:
        return any(c.is_correct and c.id == answer for c in q.choices)
    if q.type == QuestionType.NUMERIC and answer is not None and q.numeric_answer:
        try:
            return abs(float(str(answer).replace(",", ".")) - float(q.numeric_answer.replace(",", "."))) <= (q.tolerance or 1e-9)
        except ValueError:
            return str(answer).strip() == q.numeric_answer.strip()
    return False


def correct_payload(q: Question) -> dict:
    if q.type == QuestionType.SINGLE_CHOICE:
        return {"choice_id": next((c.id for c in q.choices if c.is_correct), None)}
    return {"value": q.numeric_answer}


def points_for(correct: bool, elapsed: float, limit: int) -> int:
    """Đúng: 100 điểm + thưởng tốc độ tối đa 50."""
    if not correct:
        return 0
    return 100 + max(0, int(50 * (1 - elapsed / limit)))


# ----------------------------------------------------------------- trận 1-1
@dataclass
class Player:
    user_id: int
    name: str
    rating: int
    ws: WebSocket | None = None  # None = máy
    score: int = 0
    answers: dict = field(default_factory=dict)


class Match:
    def __init__(self, grade: int, p1: Player, p2: Player, questions: list[Question]):
        self.id = secrets.token_hex(6)
        self.grade, self.p1, self.p2, self.questions = grade, p1, p2, questions
        self.answered: dict[int, asyncio.Event] = {}
        self.current = -1
        self.started_at = 0.0
        self.log: list[dict] = []

    @property
    def players(self) -> list[Player]:
        return [self.p1, self.p2]

    async def send(self, msg: dict, only: Player | None = None) -> None:
        for p in [only] if only else self.players:
            if p and p.ws is not None:
                try:
                    await p.ws.send_json(msg)
                except Exception:
                    pass

    def submit(self, user_id: int, qindex: int, answer) -> None:
        if qindex != self.current:
            return
        p = self.p1 if self.p1.user_id == user_id else self.p2 if self.p2.user_id == user_id else None
        if p is None or qindex in p.answers:
            return
        q = self.questions[qindex]
        elapsed = time.monotonic() - self.started_at
        ok = check_answer(q, answer)
        gained = points_for(ok, elapsed, SECONDS_PER_QUESTION)
        p.answers[qindex] = {"answer": answer, "correct": ok, "ms": int(elapsed * 1000), "points": gained}
        p.score += gained
        if all(qindex in pl.answers for pl in self.players):
            self.answered[qindex].set()

    async def bot_play(self, qindex: int) -> None:
        bot = self.p2
        await asyncio.sleep(random.uniform(0.15, 0.7) * SECONDS_PER_QUESTION)
        q = self.questions[qindex]
        accuracy = min(0.85, max(0.35, 0.55 + (bot.rating - 1000) / 1500))
        if random.random() < accuracy:
            ans = correct_payload(q).get("choice_id") or correct_payload(q).get("value")
        else:
            wrong = [c.id for c in q.choices if not c.is_correct]
            ans = random.choice(wrong) if wrong else "0"
        self.submit(bot.user_id, qindex, ans)

    async def run(self) -> dict:
        await self.send({"type": "match_found", "match_id": self.id, "grade": self.grade,
                         "total": len(self.questions), "seconds": SECONDS_PER_QUESTION,
                         "players": [{"id": p.user_id, "name": p.name, "rating": p.rating, "tier": tier_of(p.rating),
                                      "bot": p.ws is None} for p in self.players]})
        await asyncio.sleep(PAUSE_SECONDS)
        for i, q in enumerate(self.questions):
            self.current = i
            self.answered[i] = asyncio.Event()
            self.started_at = time.monotonic()
            await self.send({"type": "question", "index": i, "question": public_question(q),
                             "seconds": SECONDS_PER_QUESTION})
            bot_task = asyncio.create_task(self.bot_play(i)) if self.p2.ws is None else None
            try:
                await asyncio.wait_for(self.answered[i].wait(), SECONDS_PER_QUESTION)
            except asyncio.TimeoutError:
                pass
            if bot_task:
                bot_task.cancel()
            self.current = -1
            self.log.append({"q": q.id, "p1": self.p1.answers.get(i), "p2": self.p2.answers.get(i)})
            await self.send({"type": "reveal", "index": i, "correct": correct_payload(q), "explanation": q.explanation,
                             "scores": {str(p.user_id): p.score for p in self.players},
                             "answers": {str(p.user_id): p.answers.get(i) for p in self.players}})
            await asyncio.sleep(PAUSE_SECONDS)
        return {"p1": self.p1.score, "p2": self.p2.score}


class Lobby:
    """Hàng đợi ghép cặp theo lớp + chênh lệch Elo nới dần theo thời gian chờ."""

    def __init__(self):
        self.waiting: dict[int, list[tuple[Player, float, asyncio.Future]]] = {}
        self.lock = asyncio.Lock()
        self.online: set[int] = set()

    async def join(self, grade: int, player: Player) -> tuple[Player | None, bool]:
        """Trả về (đối thủ, mình là người khởi tạo trận). Đối thủ None = đấu với máy."""
        async with self.lock:
            queue = self.waiting.setdefault(grade, [])
            now = time.monotonic()
            for i, (other, since, fut) in enumerate(queue):
                spread = 150 + 50 * int(now - since)
                if other.user_id != player.user_id and abs(other.rating - player.rating) <= spread and not fut.done():
                    queue.pop(i)
                    fut.set_result(player)
                    return other, False
            fut = asyncio.get_running_loop().create_future()
            queue.append((player, now, fut))
        try:
            opponent = await asyncio.wait_for(asyncio.shield(fut), BOT_WAIT_SECONDS)
            return opponent, True
        except asyncio.TimeoutError:
            async with self.lock:
                if fut.done():
                    return fut.result(), True
                self.waiting[grade] = [w for w in self.waiting[grade] if w[2] is not fut]
                fut.cancel()
            return None, True

    async def leave(self, grade: int, user_id: int) -> None:
        async with self.lock:
            q = self.waiting.get(grade, [])
            for w in q:
                if w[0].user_id == user_id and not w[2].done():
                    w[2].cancel()
            self.waiting[grade] = [w for w in q if w[0].user_id != user_id]


lobby = Lobby()
matches: dict[int, Match] = {}  # user_id → trận đang chơi


def save_match(db: Session, m: Match, result: dict) -> dict:
    """Ghi kết quả, cập nhật Elo. Đấu với máy chỉ được nửa số điểm xếp hạng."""
    p1 = get_profile(db, m.p1.user_id)
    bot = m.p2.ws is None
    p2 = None if bot else get_profile(db, m.p2.user_id)
    r1 = 1.0 if result["p1"] > result["p2"] else 0.5 if result["p1"] == result["p2"] else 0.0
    d1 = elo_delta(p1.rating, m.p2.rating, r1)
    if bot:
        d1 = round(d1 / 2)
    d2 = 0 if bot else elo_delta(p2.rating, p1.rating, 1 - r1)
    for prof, d, res in [(p1, d1, r1)] + ([] if bot else [(p2, d2, 1 - r1)]):
        prof.rating = max(100, prof.rating + d)
        prof.best_rating = max(prof.best_rating, prof.rating)
        if res == 1:
            prof.wins, prof.streak = prof.wins + 1, max(1, prof.streak + 1)
        elif res == 0:
            prof.losses, prof.streak = prof.losses + 1, 0
        else:
            prof.draws += 1
    winner = m.p1.user_id if r1 == 1 else (None if r1 == 0.5 or bot else m.p2.user_id)
    db.add(ArenaMatch(grade=m.grade, player1_id=m.p1.user_id, player2_id=None if bot else m.p2.user_id,
                      score1=result["p1"], score2=result["p2"], winner_id=winner, rating_change1=d1, rating_change2=d2,
                      question_ids=[q.id for q in m.questions], log=m.log))
    db.commit()
    return {"winner_id": winner if not (bot and r1 == 0) else -1, "rating_change": {str(m.p1.user_id): d1,
            str(m.p2.user_id): d2}, "ratings": {str(m.p1.user_id): p1.rating,
                                                 str(m.p2.user_id): p2.rating if p2 else m.p2.rating}}


BOT_NAMES = ["Rô-bốt Pi", "Rô-bốt Euler", "Rô-bốt Gauss", "Rô-bốt Pytago", "Rô-bốt Ta-lét"]


def make_bot(rating: int) -> Player:
    return Player(user_id=-random.randint(1, 10**6), name=random.choice(BOT_NAMES), rating=rating + random.randint(-60, 60))


# ----------------------------------------------------------------- phòng trực tiếp (giáo viên)
@dataclass
class LivePlayer:
    user_id: int
    name: str
    ws: WebSocket
    score: int = 0
    streak: int = 0


class LiveGame:
    def __init__(self, room_id: int, pin: str, host_id: int, questions: list[Question], seconds: int):
        self.room_id, self.pin, self.host_id = room_id, pin, host_id
        self.questions, self.seconds = questions, seconds
        self.host: WebSocket | None = None
        self.players: dict[int, LivePlayer] = {}
        self.current = -1
        self.started_at = 0.0
        self.answers: dict[int, dict] = {}
        self.status = "waiting"

    def board(self) -> list[dict]:
        rows = sorted(self.players.values(), key=lambda p: -p.score)
        return [{"user_id": p.user_id, "name": p.name, "score": p.score, "rank": i + 1} for i, p in enumerate(rows)]

    async def broadcast(self, msg: dict, include_host: bool = True) -> None:
        targets = [p.ws for p in self.players.values()] + ([self.host] if include_host and self.host else [])
        for ws in targets:
            try:
                await ws.send_json(msg)
            except Exception:
                pass

    async def next_question(self) -> None:
        self.current += 1
        if self.current >= len(self.questions):
            self.status = "finished"
            await self.broadcast({"type": "finished", "board": self.board()})
            return
        self.status = "running"
        self.answers = {}
        self.started_at = time.monotonic()
        q = self.questions[self.current]
        await self.broadcast({"type": "question", "index": self.current, "total": len(self.questions),
                              "question": public_question(q), "seconds": self.seconds})

    def answer(self, user_id: int, index: int, value) -> dict | None:
        p = self.players.get(user_id)
        if p is None or index != self.current or user_id in self.answers or self.status != "running":
            return None
        elapsed = time.monotonic() - self.started_at
        if elapsed > self.seconds + 1:
            return None
        ok = check_answer(self.questions[index], value)
        pts = points_for(ok, elapsed, self.seconds) * 10
        p.streak = p.streak + 1 if ok else 0
        p.score += pts
        self.answers[user_id] = {"correct": ok, "points": pts}
        return self.answers[user_id]

    async def reveal(self) -> None:
        q = self.questions[self.current]
        stats = {"answered": len(self.answers), "correct": sum(a["correct"] for a in self.answers.values()),
                 "players": len(self.players)}
        self.status = "reveal"
        await self.broadcast({"type": "reveal", "index": self.current, "correct": correct_payload(q),
                              "explanation": q.explanation, "stats": stats, "board": self.board()[:10]})


live_games: dict[str, LiveGame] = {}


def user_from_ws_token(db: Session, token: str | None) -> User | None:
    from app.core.security import decode_token
    payload = decode_token(token or "", "access")
    if not payload:
        return None
    user = db.get(User, int(payload["sub"]))
    if not user or not user.is_active or user.token_version != payload.get("ver"):
        return None
    return user
