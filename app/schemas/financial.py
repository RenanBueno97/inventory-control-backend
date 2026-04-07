from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import FinancialKind


class FinancialTransactionCreate(BaseModel):
    kind: FinancialKind
    amount: Decimal = Field(gt=0)
    description: str | None = None
    related_movement_id: UUID | None = None
    occurred_at: datetime | None = None


class FinancialTransactionOut(BaseModel):
    id: UUID
    user_id: UUID | None
    kind: FinancialKind
    amount: Decimal
    description: str | None
    related_movement_id: UUID | None
    occurred_at: datetime

    model_config = {"from_attributes": True}
