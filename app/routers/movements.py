from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user
from app.models.enums import MovementType, Role
from app.models.product import Product
from app.models.stock_movement import StockMovement
from app.models.user import User
from app.schemas.movement import StockMovementCreate, StockMovementOut

router = APIRouter(prefix="/movements", tags=["movements"])


def _can_move(kind: MovementType, user: User) -> bool:
    if kind == MovementType.entrada:
        return user.role in (Role.admin, Role.usuario)
    return user.role in (Role.admin, Role.usuario, Role.vendedor)


@router.post("", response_model=StockMovementOut, status_code=status.HTTP_201_CREATED)
async def create_movement(
    body: StockMovementCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> StockMovement:
    if not _can_move(body.kind, current):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed for this movement type")

    async with db.begin():
        stmt = select(Product).where(Product.id == body.product_id).with_for_update()
        res = await db.execute(stmt)
        product = res.scalar_one_or_none()
        if product is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

        if body.external_ref:
            existing = await db.scalar(
                select(StockMovement.id).where(StockMovement.external_ref == body.external_ref.strip())
            )
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Movement with this external_ref already exists",
                )

        if body.kind == MovementType.saida:
            if product.quantity_on_hand < body.quantity:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Insufficient stock for this exit",
                )
            product.quantity_on_hand -= body.quantity
        else:
            product.quantity_on_hand += body.quantity

        mv = StockMovement(
            product_id=body.product_id,
            user_id=current.id,
            kind=body.kind,
            quantity=body.quantity,
            note=body.note,
            external_ref=body.external_ref.strip() if body.external_ref else None,
        )
        db.add(mv)
        try:
            await db.flush()
        except IntegrityError as e:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Duplicate external reference",
            ) from e

    await db.refresh(mv)
    return mv


@router.get("", response_model=list[StockMovementOut])
async def list_movements(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
    product_id: UUID | None = None,
    from_date: datetime | None = Query(None, alias="from"),
    to_date: datetime | None = Query(None, alias="to"),
) -> list[StockMovement]:
    q = select(StockMovement).order_by(StockMovement.created_at.desc())
    if product_id:
        q = q.where(StockMovement.product_id == product_id)
    if from_date:
        q = q.where(StockMovement.created_at >= from_date)
    if to_date:
        q = q.where(StockMovement.created_at <= to_date)
    result = await db.execute(q)
    return list(result.scalars().all())
