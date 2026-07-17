from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select

from app.db import DBSession
from app.model import Vendor


router = APIRouter(prefix="/vendors", tags=["vendors"])


class VendorCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)


class VendorUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)

    @field_validator("name")
    @classmethod
    def name_cannot_be_null(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Field cannot be null")
        return value


class VendorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


async def get_vendor_or_404(vendor_id: int, db: DBSession) -> Vendor:
    vendor = await db.get(Vendor, vendor_id)
    if vendor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor not found",
        )
    return vendor


@router.post(
    "",
    response_model=VendorResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_vendor(data: VendorCreate, db: DBSession) -> Vendor:
    vendor = Vendor(**data.model_dump())
    db.add(vendor)
    await db.commit()
    await db.refresh(vendor)
    return vendor


@router.get("", response_model=list[VendorResponse])
async def list_vendors(
    db: DBSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Vendor]:
    result = await db.scalars(select(Vendor).limit(limit).offset(offset))
    return list(result.all())


@router.get("/{vendor_id}", response_model=VendorResponse)
async def get_vendor(vendor_id: int, db: DBSession) -> Vendor:
    return await get_vendor_or_404(vendor_id, db)


@router.patch("/{vendor_id}", response_model=VendorResponse)
async def update_vendor(
    vendor_id: int,
    data: VendorUpdate,
    db: DBSession,
) -> Vendor:
    vendor = await get_vendor_or_404(vendor_id, db)
    updates = data.model_dump(exclude_unset=True)

    if "name" in updates:
        vendor.name = updates["name"]

    await db.commit()
    await db.refresh(vendor)
    return vendor
