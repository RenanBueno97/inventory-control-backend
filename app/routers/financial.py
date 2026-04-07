from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import require_roles
from app.models.enums import FinancialKind, Role
from app.models.financial import FinancialTransaction
from app.models.stock_movement import StockMovement
from app.models.user import User
from app.schemas.financial import FinancialTransactionCreate, FinancialTransactionOut

router = APIRouter(prefix="/financial/transactions", tags=["financial"])


@router.post("", response_model=FinancialTransactionOut, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    body: FinancialTransactionCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current: Annotated[User, Depends(require_roles(Role.admin, Role.usuario))],
) -> FinancialTransaction:
    if body.related_movement_id:
        mv = await db.get(StockMovement, body.related_movement_id)
        if mv is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Related movement not found")

    occurred_at = body.occurred_at if body.occurred_at is not None else datetime.now(UTC)

    tx = FinancialTransaction(
        user_id=current.id,
        kind=body.kind,
        amount=body.amount,
        description=body.description,
        related_movement_id=body.related_movement_id,
        occurred_at=occurred_at,
    )
    db.add(tx)
    await db.commit()
    await db.refresh(tx)
    return tx


@router.get("", response_model=list[FinancialTransactionOut])
async def list_transactions(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(Role.admin, Role.usuario))],
    kind: FinancialKind | None = Query(None),
    from_date: datetime | None = Query(None, alias="from"),
    to_date: datetime | None = Query(None, alias="to"),
) -> list[FinancialTransaction]:
    q = select(FinancialTransaction).order_by(FinancialTransaction.occurred_at.desc())
    if kind is not None:
        q = q.where(FinancialTransaction.kind == kind)
    if from_date:
        q = q.where(FinancialTransaction.occurred_at >= from_date)
    if to_date:
        q = q.where(FinancialTransaction.occurred_at <= to_date)
    result = await db.execute(q)
    return list(result.scalars().all())
