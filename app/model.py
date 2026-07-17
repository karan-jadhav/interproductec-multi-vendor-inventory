from __future__ import annotations

from sqlalchemy import CheckConstraint, ForeignKey, ForeignKeyConstraint, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Item(Base):
    __tablename__ = "items"
    __table_args__ = (
        CheckConstraint("stock_quantity >= 0",
                        name="ck_items_stock_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(100), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    stock_quantity: Mapped[int] = mapped_column(default=0)

    vendor_links: Mapped[list[ItemVendor]] = relationship(
        back_populates="item",
    )


class Vendor(Base):
    __tablename__ = "vendors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))

    item_links: Mapped[list[ItemVendor]] = relationship(
        back_populates="vendor",
    )


class ItemVendor(Base):
    __tablename__ = "item_vendors"

    item_id: Mapped[int] = mapped_column(
        ForeignKey(Item.id),
        primary_key=True,
    )
    vendor_id: Mapped[int] = mapped_column(
        ForeignKey(Vendor.id),
        primary_key=True,
    )

    item: Mapped[Item] = relationship(back_populates="vendor_links")
    vendor: Mapped[Vendor] = relationship(back_populates="item_links")
    purchase_orders: Mapped[list[PurchaseOrder]] = relationship(
        back_populates="item_vendor",
    )


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"
    __table_args__ = (
        ForeignKeyConstraint(
            ["item_id", "vendor_id"],
            [ItemVendor.item_id, ItemVendor.vendor_id],
        ),
        CheckConstraint(
            "quantity > 0", name="ck_purchase_orders_quantity_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int]
    vendor_id: Mapped[int]
    quantity: Mapped[int]

    item_vendor: Mapped[ItemVendor] = relationship(
        back_populates="purchase_orders",
    )
