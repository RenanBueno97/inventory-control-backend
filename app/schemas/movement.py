from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import MovementType


class StockMovementCreate(BaseModel):
    product_id: UUID
    kind: MovementType
    quantity: int = Field(gt=0)
    note: str | None = None
    external_ref: str | None = Field(default=None, max_length=64)


class StockMovementOut(BaseModel):
    id: UUID
    product_id: UUID
    user_id: UUID | None
    kind: MovementType
    quantity: int
    note: str | None
    external_ref: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
