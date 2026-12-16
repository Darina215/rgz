import uuid
from datetime import datetime
from fastapi import FastAPI, Depends, Header, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import select, func, text
from sqlalchemy.orm import Session
from app.db import get_session
from app.models import PrintOrder, PrintOrderHistory
from app.schemas import (
    OrderCreate, OrderOut, ActionBody, HistoryOut,
    ListOut, ActionInfo,
)
from app.states import get_state

app = FastAPI(title="Print Orders API")


def ERR(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail={"error": str(code), "detail": detail})


@app.exception_handler(HTTPException)
async def http_handler(request, exc):
    if isinstance(exc.detail, dict) and "error" in exc.detail:
        return JSONResponse(status_code=exc.status_code, content=exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": str(exc.status_code), "detail": str(exc.detail)},
    )


@app.exception_handler(RequestValidationError)
async def validation_handler(request, exc):
    return JSONResponse(
        status_code=422,
        content={"error": "422", "detail": "validation error: " + str(exc.errors())},
    )


def _next_number(session: Session) -> str:
    cnt = session.scalar(select(func.count()).select_from(PrintOrder)) or 0
    return f"PO-{cnt + 1:06d}"


@app.post("/api/v1/print-orders", response_model=OrderOut, status_code=201)
def create_order(body: OrderCreate, x_role: str = Header(...), x_actor: str = Header(...),
                 session: Session = Depends(get_session)):
    if x_role != "client":
        raise ERR(403, "role client required to create")
    order = PrintOrder(number=_next_number(session), status="draft", **body.model_dump())
    session.add(order)
    session.flush()
    session.add(
        PrintOrderHistory(
            order_id=order.id,
            action="create",
            from_status=None,
            to_status="draft",
            actor_role=x_role,
            actor=x_actor,
        )
    )
    session.commit()
    session.refresh(order)
    return order


@app.get("/api/v1/print-orders/{order_id}", response_model=OrderOut)
def get_order(order_id: uuid.UUID, session: Session = Depends(get_session)):
    order = session.get(PrintOrder, order_id)
    if not order:
        raise ERR(404, "order not found")
    return order


@app.get("/api/v1/print-orders", response_model=ListOut)
def list_orders(
    status: list[str] | None = Query(None),
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    format: str | None = None,
    quantity_min: int | None = None,
    amount_min: float | None = None,
    limit: int = Query(50, le=100),
    offset: int = 0,
    session: Session = Depends(get_session),
):
    q = select(PrintOrder)
    if status:
        q = q.where(PrintOrder.status.in_(status))
    if created_from:
        q = q.where(PrintOrder.created_at >= created_from)
    if created_to:
        q = q.where(PrintOrder.created_at <= created_to)
    if format:
        q = q.where(PrintOrder.format == format)
    if quantity_min is not None:
        q = q.where(PrintOrder.quantity >= quantity_min)
    if amount_min is not None:
        q = q.where(PrintOrder.amount >= amount_min)
    total = session.scalar(select(func.count()).select_from(q.subquery()))
    rows = session.scalars(
        q.order_by(PrintOrder.created_at.desc()).limit(limit).offset(offset)
    ).all()
    return ListOut(items=rows, total=total)


@app.get("/api/v1/print-orders/{order_id}/actions", response_model=list[ActionInfo])
def list_actions(order_id: uuid.UUID, x_role: str = Header(...),
                 session: Session = Depends(get_session)):
    order = session.get(PrintOrder, order_id)
    if not order:
        raise ERR(404, "order not found")
    state = get_state(order.status)
    return [ActionInfo(action=a) for a in state.allowed(x_role)]


@app.post("/api/v1/print-orders/{order_id}/actions/{action}", response_model=OrderOut)
def do_action(
    order_id: uuid.UUID,
    action: str,
    body: ActionBody,
    x_role: str = Header(...),
    x_actor: str = Header(...),
    session: Session = Depends(get_session),
):
    order = session.get(PrintOrder, order_id, with_for_update=True)
    if not order:
        raise ERR(404, "order not found")
    state = get_state(order.status)
    if action not in state.actions:
        raise ERR(409, f"action {action} not allowed in {order.status}")
    if not state.role_allows(x_role, action):
        raise ERR(403, f"role {x_role} cannot {action}")
    if body.title is not None:
        order.title = body.title
    if body.quantity is not None:
        order.quantity = body.quantity
    if body.format is not None:
        order.format = body.format
    if body.paper is not None:
        order.paper = body.paper
    if body.amount is not None:
        order.amount = body.amount
    if body.prepayment_received is not None:
        order.prepayment_received = body.prepayment_received
    if body.qc_done is not None:
        order.qc_done = body.qc_done
    if body.pack_done is not None:
        order.pack_done = body.pack_done
    try:
        new_status = state.apply(order, action, body.model_dump(), x_role)
    except ValueError as e:
        raise ERR(422, str(e))
    old = order.status
    order.status = new_status
    session.add(
        PrintOrderHistory(
            order_id=order.id,
            action=action,
            from_status=old,
            to_status=new_status,
            actor_role=x_role,
            actor=x_actor,
            comment=body.comment,
        )
    )
    session.commit()
    session.refresh(order)
    return order


@app.get("/api/v1/print-orders/{order_id}/history", response_model=list[HistoryOut])
def history(order_id: uuid.UUID, session: Session = Depends(get_session)):
    order = session.get(PrintOrder, order_id)
    if not order:
        raise ERR(404, "order not found")
    return session.scalars(
        select(PrintOrderHistory)
        .where(PrintOrderHistory.order_id == order_id)
        .order_by(PrintOrderHistory.occurred_at)
    ).all()


@app.get("/health")
def health(session: Session = Depends(get_session)):
    try:
        session.execute(text("SELECT 1"))
        return {"status": "ok", "db": "ok"}
    except Exception:
        raise ERR(503, "db unavailable")
