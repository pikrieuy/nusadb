from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.ai import llm, sql_guard
from app.db import get_db
from app.models import User
from app.routers.projects import current_user

router = APIRouter(prefix="/api/ai", tags=["ai"])


class AskIn(BaseModel):
    question: str


class AskOut(BaseModel):
    sql: str | None
    rows: list[dict] | None
    blocked: bool = False
    reason: str | None = None
    error: str | None = None


@router.post("/ask", response_model=AskOut)
def ask(payload: AskIn, user: User = Depends(current_user),
        db: Session = Depends(get_db)):
    question = payload.question.strip()
    if not question:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Pertanyaan kosong")

    prompt = sql_guard.build_prompt(question, user.id)
    try:
        raw = llm.generate_sql(prompt)
    except llm.LLMError as exc:
        return AskOut(sql=None, rows=None, error=str(exc))

    sql = sql_guard.clean_sql(raw)
    ok, reason = sql_guard.is_safe(sql, user.id)
    if not ok:
        return AskOut(sql=sql, rows=None, blocked=True, reason=reason)

    try:
        rows = sql_guard.run_query(db, sql)
    except Exception as exc:
        return AskOut(sql=sql, rows=None, error=f"Query gagal: {exc.__class__.__name__}")
    return AskOut(sql=sql, rows=rows)


@router.get("/suggestions")
def suggestions(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"suggestions": sql_guard.suggest_for(user, db)}
