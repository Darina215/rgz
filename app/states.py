from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models import PrintOrder

SUPPORTED_FORMATS = {"A4", "A3", "A3+"}
MAX_QUANTITY = 10000

class State:
    code: str = ""
    actions: tuple[str, ...] = ()

    def allowed(self, role: str) -> tuple[str, ...]:
        return tuple(a for a in self.actions if self.role_allows(role, a))

    def role_allows(self, role: str, action: str) -> bool:
        return False

    def apply(self, order: "PrintOrder", action: str, payload: dict, role: str) -> str:
        raise ValueError("unknown action")


class Draft(State):
    code = "draft"
    actions = ("register", "cancel")

    def role_allows(self, role, action):
        if action == "register":
            return role == "system"
        if action == "cancel":
            return role == "client"
        return False

    def apply(self, order, action, payload, role):
        if action == "register":
            if not all([order.title, order.quantity, order.format, order.amount]):
                raise ValueError("required fields not filled")
            return "awaiting_prepayment"
        if action == "cancel":
            return "cancelled"
        raise ValueError("unknown action")


class AwaitingPrepayment(State):
    code = "awaiting_prepayment"
    actions = ("check_payment", "expire", "cancel")

    def role_allows(self, role, action):
        if action in ("check_payment", "expire"):
            return role == "system"
        if action == "cancel":
            return role == "client"
        return False

    def apply(self, order, action, payload, role):
        if action == "check_payment":
            if not order.prepayment_received:
                raise ValueError("prepayment not received")
            return "on_manager_review"
        if action == "expire":
            return "expired"
        if action == "cancel":
            return "cancelled"
        raise ValueError("unknown action")


class OnManagerReview(State):
    code = "on_manager_review"
    actions = ("manager_approve", "send_to_revision", "cancel")

    def role_allows(self, role, action):
        if action in ("manager_approve", "send_to_revision"):
            return role == "manager"
        if action == "cancel":
            return role == "client"
        return False

    def apply(self, order, action, payload, role):
        if action == "manager_approve":
            if order.amount > order.manager_limit:
                raise ValueError("amount exceeds manager limit")
            return "on_prepress"
        if action == "send_to_revision":
            return "on_revision"
        if action == "cancel":
            return "cancelled"
        raise ValueError("unknown action")


class OnRevision(State):
    code = "on_revision"
    actions = ("resubmit", "cancel")

    def role_allows(self, role, action):
        return role == "client"

    def apply(self, order, action, payload, role):
        if action == "resubmit":
            if not all([order.title, order.quantity, order.format, order.amount]):
                raise ValueError("required fields not filled")
            return "on_manager_review"
        if action == "cancel":
            return "cancelled"
        raise ValueError("unknown action")


class OnPrepress(State):
    code = "on_prepress"
    actions = ("prepress_accept", "send_to_revision")

    def role_allows(self, role, action):
        return role == "prepress"

    def apply(self, order, action, payload, role):
        if action == "prepress_accept":
            if order.format not in SUPPORTED_FORMATS or order.quantity > MAX_QUANTITY:
                raise ValueError("format not supported or quantity too large")
            return "on_production"
        if action == "send_to_revision":
            if order.format in SUPPORTED_FORMATS and order.quantity <= MAX_QUANTITY:
                raise ValueError("revision only for unsupported format or quantity > 10000")
            return "on_revision"
        raise ValueError("unknown action")


class OnProduction(State):
    code = "on_production"
    actions = ("complete_qc", "complete_pack", "finalize")

    def role_allows(self, role, action):
        if action in ("complete_qc", "complete_pack"):
            return role == "production"
        if action == "finalize":
            return role == "system"
        return False

    def apply(self, order, action, payload, role):
        if action == "complete_qc":
            order.qc_done = True
            return "on_production"
        if action == "complete_pack":
            order.pack_done = True
            return "on_production"
        if action == "finalize":
            if not (order.qc_done and order.pack_done):
                raise ValueError("parallel branches not finished")
            return "done"
        raise ValueError("unknown action")


class FinalState(State):
    actions = ()

    def role_allows(self, role, action):
        return False

    def apply(self, order, action, payload, role):
        raise ValueError("final state")


class Done(FinalState):
    code = "done"

class Cancelled(FinalState):
    code = "cancelled"

class Expired(FinalState):
    code = "expired"


STATES = {c.code: c() for c in (
    Draft, AwaitingPrepayment, OnManagerReview, OnRevision,
    OnPrepress, OnProduction, Done, Cancelled, Expired,
)}

def get_state(code: str) -> State:
    return STATES[code]
