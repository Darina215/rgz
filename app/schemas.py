import uuid
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field

class OrderCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    quantity: int = Field(gt=0)
    format: str = Field(min_length=1, max_length=16)
    paper: str = Field(min_length=1, max_length=32)
    amount: Decimal = Field(gt=0)
    manager_limit: Decimal = Field(default=Decimal("50000"), gt=0)

class OrderOut(BaseModel):
    id: uuid.UUID
    number: str
    status: str
    title: str
    quantity: int
    format: str
    paper: str
    amount: Decimal
    manager_limit: Decimal
    prepayment_received: bool
    qc_done: bool
    pack_done: bool
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

class ActionBody(BaseModel):
    comment: str | None = None
    title: str | None = None
    quantity: int | None = Field(default=None, gt=0)
    format: str | None = None
    paper: str | None = None
    amount: Decimal | None = Field(default=None, gt=0)
    prepayment_received: bool | None = None
    qc_done: bool | None = None
    pack_done: bool | None = None

class HistoryOut(BaseModel):
    id: uuid.UUID
    action: str
    from_status: str | None
    to_status: str
    actor_role: str
    actor: str
    comment: str | None
    occurred_at: datetime
    model_config = {"from_attributes": True}

class ListOut(BaseModel):
    items: list[OrderOut]
    total: int

class ActionInfo(BaseModel):
    action: str
