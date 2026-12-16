"""Создание схемы БД. Запускается сервисом migrate."""
import os
from sqlalchemy import create_engine, text

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@db:5432/print_orders",
)

DDL = """
CREATE TABLE IF NOT EXISTS print_orders (
    id UUID PRIMARY KEY,
    number VARCHAR(32) NOT NULL UNIQUE,
    status VARCHAR(32) NOT NULL,
    title VARCHAR(255) NOT NULL,
    quantity INTEGER NOT NULL,
    format VARCHAR(16) NOT NULL,
    paper VARCHAR(32) NOT NULL,
    amount NUMERIC(14,2) NOT NULL,
    manager_limit NUMERIC(14,2) NOT NULL DEFAULT 50000,
    prepayment_received BOOLEAN NOT NULL DEFAULT FALSE,
    qc_done BOOLEAN NOT NULL DEFAULT FALSE,
    pack_done BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_print_status CHECK (
        status IN ('draft','awaiting_prepayment','on_manager_review','on_revision',
                   'on_prepress','on_production','done','cancelled','expired')
    ),
    CONSTRAINT chk_quantity_positive CHECK (quantity > 0),
    CONSTRAINT chk_amount_positive CHECK (amount > 0),
    CONSTRAINT chk_format CHECK (format IN ('A4','A3','A3+','A2','A1'))
);
CREATE INDEX IF NOT EXISTS ix_print_orders_status ON print_orders (status);

CREATE TABLE IF NOT EXISTS print_order_history (
    id UUID PRIMARY KEY,
    order_id UUID NOT NULL REFERENCES print_orders(id),
    action VARCHAR(64) NOT NULL,
    from_status VARCHAR(32),
    to_status VARCHAR(32) NOT NULL,
    actor_role VARCHAR(64) NOT NULL,
    actor VARCHAR(128) NOT NULL,
    comment TEXT,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_history_order_id ON print_order_history (order_id);
"""

def main() -> None:
    engine = create_engine(DATABASE_URL, future=True)
    with engine.begin() as conn:
        conn.execute(text(DDL))
    print("Schema created")

if __name__ == "__main__":
    main()
