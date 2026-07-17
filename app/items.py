from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db import DBSession
from app.model import Item, ItemVendor, Vendor
from app.vendors import VendorResponse


router = APIRouter(prefix="/items", tags=["items"])


class ItemCreate(BaseModel):
    sku: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=255)
    stock_quantity: int = Field(default=0, ge=0)


class ItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    stock_quantity: int | None = Field(default=None, ge=0)

    @field_validator("name", "stock_quantity")
    @classmethod
    def fields_cannot_be_null(cls, value: str | int | None) -> str | int:
        if value is None:
            raise ValueError("Field cannot be null")
        return value


class ItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    stock_quantity: int


async def get_item_or_404(item_id: int, db: DBSession) -> Item:
    item = await db.get(Item, item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item not found",
        )
    return item


@router.post(
    "",
    response_model=ItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_item(data: ItemCreate, db: DBSession) -> Item:
    item = Item(**data.model_dump())
    db.add(item)

    try:
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An item with this SKU already exists",
        ) from error

    await db.refresh(item)
    return item


@router.get("", response_model=list[ItemResponse])
async def list_items(
    db: DBSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Item]:
    result = await db.scalars(select(Item).limit(limit).offset(offset))
    return list(result.all())


@router.get("/{item_id}", response_model=ItemResponse)
async def get_item(item_id: int, db: DBSession) -> Item:
    return await get_item_or_404(item_id, db)


@router.patch("/{item_id}", response_model=ItemResponse)
async def update_item(
    item_id: int,
    data: ItemUpdate,
    db: DBSession,
) -> Item:
    item = await get_item_or_404(item_id, db)
    updates = data.model_dump(exclude_unset=True)

    if "name" in updates:
        item.name = updates["name"]
    if "stock_quantity" in updates:
        item.stock_quantity = updates["stock_quantity"]

    await db.commit()
    await db.refresh(item)
    return item


@router.put(
    "/{item_id}/vendors/{vendor_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def approve_vendor(
    item_id: int,
    vendor_id: int,
    db: DBSession,
) -> Response:
    await get_item_or_404(item_id, db)

    if await db.get(Vendor, vendor_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor not found",
        )

    if await db.get(ItemVendor, (item_id, vendor_id)) is None:
        db.add(ItemVendor(item_id=item_id, vendor_id=vendor_id))
        try:
            await db.commit()
        except IntegrityError:
            await db.rollback()

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{item_id}/vendors", response_model=list[VendorResponse])
async def list_approved_vendors(
    item_id: int,
    db: DBSession,
) -> list[Vendor]:
    await get_item_or_404(item_id, db)
    result = await db.scalars(
        select(Vendor)
        .join(ItemVendor, ItemVendor.vendor_id == Vendor.id)
        .where(ItemVendor.item_id == item_id)
    )
    return list(result.all())


@router.delete(
    "/{item_id}/vendors/{vendor_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_approved_vendor(
    item_id: int,
    vendor_id: int,
    db: DBSession,
) -> Response:
    item_vendor = await db.get(ItemVendor, (item_id, vendor_id))
    if item_vendor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item-vendor association not found",
        )

    await db.delete(item_vendor)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
