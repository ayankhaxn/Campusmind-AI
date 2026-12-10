import json
from collections import Counter

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.services.chat_service import handle_chat_query
from app.utils.dependencies import (
    get_db,
    get_optional_current_user,
    require_roles,
)

router = APIRouter(
    prefix="/api/chat",
    tags=["Chatbot"]
)


def _parse_sources(sources_json: str | None) -> list[schemas.ChatSource]:
    if not sources_json:
        return []
    try:
        items = json.loads(sources_json)
        return [schemas.ChatSource(**item) for item in items]
    except Exception:
        return []


@router.post("", response_model=schemas.ChatResponse)
@router.post("/", response_model=schemas.ChatResponse, include_in_schema=False)
def chat_with_ai(
    request: schemas.ChatRequest,
    db: Session = Depends(get_db),
    current_user: models.User | None = Depends(get_optional_current_user),
):
    return handle_chat_query(
        db=db,
        question=request.question,
        session_key=request.session_id,
        current_user=current_user,
    )


@router.get("/sessions", response_model=list[schemas.ChatSessionResponse])
def list_chat_sessions(
    session_id: str | None = None,
    db: Session = Depends(get_db),
    current_user: models.User | None = Depends(get_optional_current_user),
):
    if current_user is not None:
        sessions = (
            db.query(models.ChatSession)
            .filter(models.ChatSession.user_id == current_user.id)
            .order_by(models.ChatSession.updated_at.desc())
            .all()
        )
    elif session_id:
        sessions = (
            db.query(models.ChatSession)
            .filter(
                models.ChatSession.session_key == session_id,
                models.ChatSession.user_id.is_(None)
            )
            .all()
        )
    else:
        raise HTTPException(
            status_code=401,
            detail="Authentication or session_id is required to view chat sessions"
        )

    results: list[schemas.ChatSessionResponse] = []
    for sess in sessions:
        count = db.query(models.ChatMessage).filter(
            models.ChatMessage.session_id == sess.id
        ).count()
        results.append(
            schemas.ChatSessionResponse(
                session_id=sess.session_key,
                title=sess.title,
                user_id=sess.user_id,
                created_at=sess.created_at,
                updated_at=sess.updated_at,
                message_count=count,
            )
        )
    return results


@router.get("/sessions/{session_key}", response_model=schemas.ChatHistoryResponse)
def get_chat_history(
    session_key: str,
    db: Session = Depends(get_db),
    current_user: models.User | None = Depends(get_optional_current_user),
):
    session = db.query(models.ChatSession).filter(
        models.ChatSession.session_key == session_key
    ).first()

    if session is None:
        raise HTTPException(status_code=404, detail="Chat session not found")

    if session.user_id is not None and (
        current_user is None
        or (current_user.role != "admin" and session.user_id != current_user.id)
    ):
        raise HTTPException(
            status_code=403,
            detail="You do not have access to this chat session"
        )

    messages = (
        db.query(models.ChatMessage)
        .filter(models.ChatMessage.session_id == session.id)
        .order_by(models.ChatMessage.id.asc())
        .all()
    )

    return schemas.ChatHistoryResponse(
        session_id=session.session_key,
        title=session.title,
        messages=[
            schemas.ChatMessageResponse(
                id=m.id,
                role=m.role,
                content=m.content,
                intent=m.intent,
                sources=_parse_sources(m.sources_json),
                created_at=m.created_at,
            )
            for m in messages
        ],
    )


@router.delete("/sessions/{session_key}")
def delete_chat_session(
    session_key: str,
    db: Session = Depends(get_db),
    current_user: models.User | None = Depends(get_optional_current_user),
):
    session = db.query(models.ChatSession).filter(
        models.ChatSession.session_key == session_key
    ).first()

    if session is None:
        raise HTTPException(status_code=404, detail="Chat session not found")

    if session.user_id is not None and (
        current_user is None
        or (current_user.role != "admin" and session.user_id != current_user.id)
    ):
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to delete this chat session"
        )

    db.delete(session)
    db.commit()

    return {"message": "Chat session deleted successfully"}


@router.get("/admin/analytics")
def get_chat_analytics(
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin")),
):
    total_sessions = db.query(models.ChatSession).count()
    user_messages = (
        db.query(models.ChatMessage)
        .filter(models.ChatMessage.role == "user")
        .order_by(models.ChatMessage.id.desc())
        .all()
    )

    intent_counts = Counter(m.intent or "general" for m in user_messages)

    return {
        "total_sessions": total_sessions,
        "total_queries": len(user_messages),
        "intent_breakdown": dict(intent_counts),
        "recent_queries": [
            {
                "id": m.id,
                "question": m.content,
                "intent": m.intent,
                "created_at": m.created_at,
            }
            for m in user_messages[:20]
        ],
    }
