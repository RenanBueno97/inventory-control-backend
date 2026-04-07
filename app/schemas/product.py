from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class ProductCreate(BaseModel):
    sku: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    cost_price: Decimal = Field(ge=0)
    sale_price: Decimal = Field(ge=0)


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    cost_price: Decimal | None = Field(default=None, ge=0)
    sale_price: Decimal | None = Field(default=None, ge=0)


class ProductOut(BaseModel):
    id: UUID
    sku: str
    name: str
    description: str | None
    cost_price: Decimal | None = None
    sale_price: Decimal
    quantity_on_hand: int

    model_config = {"from_attributes": True}


class SalePriceUpdate(BaseModel):
    new_sale_price: Decimal = Field(ge=0)
