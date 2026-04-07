from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class PromotionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    percent_off: Decimal = Field(gt=0, le=100)
    starts_at: datetime
    ends_at: datetime
    active: bool = True

    @model_validator(mode="after")
    def validate_window(self) -> "PromotionCreate":
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be after starts_at")
        return self


class PromotionUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    percent_off: Decimal | None = Field(default=None, gt=0, le=100)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    active: bool | None = None


class PromotionOut(BaseModel):
    id: UUID
    name: str
    percent_off: Decimal
    starts_at: datetime
    ends_at: datetime
    active: bool
    created_at: datetime
    product_ids: list[UUID] = []

    model_config = {"from_attributes": True}
