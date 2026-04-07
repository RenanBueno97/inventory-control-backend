from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user, require_roles
from app.models.enums import Role
from app.models.price_history import PriceHistory
from app.models.product import Product
from app.models.user import User
from app.schemas.product import ProductCreate, ProductOut, ProductUpdate, SalePriceUpdate

router = APIRouter(prefix="/products", tags=["products"])


def _to_product_out(p: Product, viewer: User) -> ProductOut:
    hide_cost = viewer.role == Role.vendedor
    return ProductOut(
        id=p.id,
        sku=p.sku,
        name=p.name,
        description=p.description,
        cost_price=None if hide_cost else p.cost_price,
        sale_price=p.sale_price,
        quantity_on_hand=p.quantity_on_hand,
    )


@router.get("", response_model=list[ProductOut])
async def list_products(
    db: Annotated[AsyncSession, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> list[ProductOut]:
    result = await db.execute(select(Product).order_by(Product.name))
    rows = result.scalars().all()
    return [_to_product_out(p, current) for p in rows]


@router.get("/{product_id}", response_model=ProductOut)
async def get_product(
    product_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> ProductOut:
    p = await db.get(Product, product_id)
    if p is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return _to_product_out(p, current)


@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
async def create_product(
    body: ProductCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current: Annotated[User, Depends(require_roles(Role.admin, Role.usuario))],
) -> ProductOut:
    exists = await db.scalar(select(Product.id).where(Product.sku == body.sku.strip()))
    if exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="SKU already exists")
    p = Product(
        sku=body.sku.strip(),
        name=body.name.strip(),
        description=body.description,
        cost_price=body.cost_price,
        sale_price=body.sale_price,
        quantity_on_hand=0,
    )
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return _to_product_out(p, current)


@router.patch("/{product_id}", response_model=ProductOut)
async def update_product(
    product_id: UUID,
    body: ProductUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current: Annotated[User, Depends(require_roles(Role.admin, Role.usuario))],
) -> ProductOut:
    p = await db.get(Product, product_id)
    if p is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    data = body.model_dump(exclude_unset=True)
    if "name" in data and data["name"] is not None:
        data["name"] = data["name"].strip()
    for k, v in data.items():
        setattr(p, k, v)
    await db.commit()
    await db.refresh(p)
    return _to_product_out(p, current)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(Role.admin))],
) -> None:
    p = await db.get(Product, product_id)
    if p is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    await db.execute(delete(Product).where(Product.id == product_id))
    await db.commit()


@router.post("/{product_id}/price", response_model=ProductOut)
async def update_sale_price(
    product_id: UUID,
    body: SalePriceUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current: Annotated[User, Depends(require_roles(Role.admin, Role.usuario))],
) -> ProductOut:
    p = await db.get(Product, product_id)
    if p is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    old = p.sale_price
    p.sale_price = body.new_sale_price
    db.add(
        PriceHistory(
            product_id=p.id,
            changed_by_id=current.id,
            old_sale_price=old,
            new_sale_price=body.new_sale_price,
        )
    )
    await db.commit()
    await db.refresh(p)
    return _to_product_out(p, current)


@router.get("/{product_id}/price-history")
async def price_history(
    product_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(Role.admin, Role.usuario))],
) -> list[dict]:
    p = await db.get(Product, product_id)
    if p is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    result = await db.execute(
        select(PriceHistory).where(PriceHistory.product_id == product_id).order_by(PriceHistory.changed_at.desc())
    )
    rows = result.scalars().all()
    return [
        {
            "id": str(h.id),
            "old_sale_price": str(h.old_sale_price),
            "new_sale_price": str(h.new_sale_price),
            "changed_at": h.changed_at.isoformat(),
        }
        for h in rows
    ]
