from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db import DBSession
from app.model import Item, ItemVendor, PurchaseOrder, Vendor


router = APIRouter(prefix="/purchase-orders", tags=["purchase orders"])


class PurchaseOrderCreate(BaseModel):
    item_id: int = Field(gt=0)
    vendor_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class PurchaseOrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    vendor_id: int
    quantity: int


@router.post(
    "",
    response_model=PurchaseOrderResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_purchase_order(
    data: PurchaseOrderCreate,
    db: DBSession,
) -> PurchaseOrder:
    if await db.get(Item, data.item_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item not found",
        )

    if await db.get(Vendor, data.vendor_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor not found",
        )

    item_vendor = await db.get(ItemVendor, (data.item_id, data.vendor_id))
    if item_vendor is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vendor is not approved for this item",
        )

    purchase_order = PurchaseOrder(**data.model_dump())
    db.add(purchase_order)

    try:
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vendor is not approved for this item",
        ) from error

    await db.refresh(purchase_order)
    return purchase_order


@router.get("", response_model=list[PurchaseOrderResponse])
async def list_purchase_orders(
    db: DBSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    item_id: Annotated[int | None, Query(gt=0)] = None,
    vendor_id: Annotated[int | None, Query(gt=0)] = None,
) -> list[PurchaseOrder]:
    query = select(PurchaseOrder)

    if item_id is not None:
        query = query.where(PurchaseOrder.item_id == item_id)
    if vendor_id is not None:
        query = query.where(PurchaseOrder.vendor_id == vendor_id)

    result = await db.scalars(query.limit(limit).offset(offset))
    return list(result.all())


@router.get("/{order_id}", response_model=PurchaseOrderResponse)
async def get_purchase_order(
    order_id: int,
    db: DBSession,
) -> PurchaseOrder:
    purchase_order = await db.get(PurchaseOrder, order_id)
    if purchase_order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Purchase order not found",
        )
    return purchase_order
