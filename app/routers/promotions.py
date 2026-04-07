from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.deps import require_roles
from app.models.enums import Role
from app.models.product import Product
from app.models.promotion import Promotion
from app.models.user import User
from app.schemas.promotion import PromotionCreate, PromotionOut, PromotionUpdate

router = APIRouter(prefix="/promotions", tags=["promotions"])


class AddProductToPromotionBody(BaseModel):
    product_id: UUID


def _promo_out(p: Promotion) -> PromotionOut:
    return PromotionOut(
        id=p.id,
        name=p.name,
        percent_off=p.percent_off,
        starts_at=p.starts_at,
        ends_at=p.ends_at,
        active=p.active,
        created_at=p.created_at,
        product_ids=[x.id for x in p.products],
    )


@router.get("", response_model=list[PromotionOut])
async def list_promotions(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(Role.admin, Role.usuario))],
) -> list[PromotionOut]:
    result = await db.execute(
        select(Promotion).options(selectinload(Promotion.products)).order_by(Promotion.created_at.desc())
    )
    rows = result.scalars().unique().all()
    return [_promo_out(p) for p in rows]


@router.get("/{promotion_id}", response_model=PromotionOut)
async def get_promotion(
    promotion_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(Role.admin, Role.usuario))],
) -> PromotionOut:
    result = await db.execute(
        select(Promotion).options(selectinload(Promotion.products)).where(Promotion.id == promotion_id)
    )
    p = result.scalars().unique().one_or_none()
    if p is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion not found")
    return _promo_out(p)


@router.post("", response_model=PromotionOut, status_code=status.HTTP_201_CREATED)
async def create_promotion(
    body: PromotionCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(Role.admin, Role.usuario))],
) -> PromotionOut:
    p = Promotion(
        name=body.name.strip(),
        percent_off=body.percent_off,
        starts_at=body.starts_at,
        ends_at=body.ends_at,
        active=body.active,
    )
    db.add(p)
    await db.commit()
    result = await db.execute(
        select(Promotion).options(selectinload(Promotion.products)).where(Promotion.id == p.id)
    )
    p = result.scalars().unique().one()
    return _promo_out(p)


@router.patch("/{promotion_id}", response_model=PromotionOut)
async def update_promotion(
    promotion_id: UUID,
    body: PromotionUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(Role.admin, Role.usuario))],
) -> PromotionOut:
    result = await db.execute(
        select(Promotion).options(selectinload(Promotion.products)).where(Promotion.id == promotion_id)
    )
    p = result.scalars().unique().one_or_none()
    if p is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion not found")
    data = body.model_dump(exclude_unset=True)
    if "name" in data and data["name"] is not None:
        data["name"] = data["name"].strip()
    for k, v in data.items():
        setattr(p, k, v)
    if p.ends_at <= p.starts_at:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="ends_at must be after starts_at",
        )
    await db.commit()
    result = await db.execute(
        select(Promotion).options(selectinload(Promotion.products)).where(Promotion.id == promotion_id)
    )
    p = result.scalars().unique().one()
    return _promo_out(p)


@router.delete("/{promotion_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_promotion(
    promotion_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(Role.admin, Role.usuario))],
) -> None:
    res = await db.execute(delete(Promotion).where(Promotion.id == promotion_id).returning(Promotion.id))
    if res.first() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion not found")
    await db.commit()


@router.post("/{promotion_id}/products", response_model=PromotionOut)
async def add_product_to_promotion(
    promotion_id: UUID,
    body: AddProductToPromotionBody,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(Role.admin, Role.usuario))],
) -> PromotionOut:
    result = await db.execute(
        select(Promotion).options(selectinload(Promotion.products)).where(Promotion.id == promotion_id)
    )
    p = result.scalars().unique().one_or_none()
    if p is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion not found")
    prod = await db.get(Product, body.product_id)
    if prod is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    if prod not in p.products:
        p.products.append(prod)
    await db.commit()
    result = await db.execute(
        select(Promotion).options(selectinload(Promotion.products)).where(Promotion.id == promotion_id)
    )
    p = result.scalars().unique().one()
    return _promo_out(p)


@router.delete("/{promotion_id}/products/{product_id}", response_model=PromotionOut)
async def remove_product_from_promotion(
    promotion_id: UUID,
    product_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(Role.admin, Role.usuario))],
) -> PromotionOut:
    result = await db.execute(
        select(Promotion).options(selectinload(Promotion.products)).where(Promotion.id == promotion_id)
    )
    p = result.scalars().unique().one_or_none()
    if p is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion not found")
    for prod in list(p.products):
        if prod.id == product_id:
            p.products.remove(prod)
            break
    await db.commit()
    result = await db.execute(
        select(Promotion).options(selectinload(Promotion.products)).where(Promotion.id == promotion_id)
    )
    p = result.scalars().unique().one()
    return _promo_out(p)
