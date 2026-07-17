from uuid import uuid4

import pytest
from httpx import AsyncClient


pytestmark = pytest.mark.asyncio


def unique_value(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex}"


async def test_item_endpoints(client: AsyncClient) -> None:
    item_data = {
        "sku": unique_value("SKU"),
        "name": "Tomato",
        "stock_quantity": 10,
    }

    create_response = await client.post("/items", json=item_data)
    assert create_response.status_code == 201
    item = create_response.json()
    item_id = item["id"]

    duplicate_response = await client.post("/items", json=item_data)
    assert duplicate_response.status_code == 409

    list_response = await client.get("/items")
    assert list_response.status_code == 200
    assert any(result["id"] == item_id for result in list_response.json())

    get_response = await client.get(f"/items/{item_id}")
    assert get_response.status_code == 200
    assert get_response.json() == item

    update_response = await client.patch(
        f"/items/{item_id}",
        json={"name": "Cherry Tomato", "stock_quantity": 25},
    )
    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Cherry Tomato"
    assert update_response.json()["stock_quantity"] == 25

    null_response = await client.patch(
        f"/items/{item_id}",
        json={"name": None},
    )
    assert null_response.status_code == 422


async def test_vendor_endpoints(client: AsyncClient) -> None:
    create_response = await client.post(
        "/vendors",
        json={"name": unique_value("Vendor")},
    )
    assert create_response.status_code == 201
    vendor = create_response.json()
    vendor_id = vendor["id"]

    list_response = await client.get("/vendors")
    assert list_response.status_code == 200
    assert any(result["id"] == vendor_id for result in list_response.json())

    get_response = await client.get(f"/vendors/{vendor_id}")
    assert get_response.status_code == 200
    assert get_response.json() == vendor

    update_response = await client.patch(
        f"/vendors/{vendor_id}",
        json={"name": "Updated Vendor"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Updated Vendor"

    null_response = await client.patch(
        f"/vendors/{vendor_id}",
        json={"name": None},
    )
    assert null_response.status_code == 422


async def test_purchase_order_requires_approved_vendor(
    client: AsyncClient,
) -> None:
    item_response = await client.post(
        "/items",
        json={
            "sku": unique_value("SKU"),
            "name": "Flour",
            "stock_quantity": 20,
        },
    )
    assert item_response.status_code == 201
    item_id = item_response.json()["id"]

    vendor_response = await client.post(
        "/vendors",
        json={"name": unique_value("Vendor")},
    )
    assert vendor_response.status_code == 201
    vendor_id = vendor_response.json()["id"]

    order_data = {
        "item_id": item_id,
        "vendor_id": vendor_id,
        "quantity": 5,
    }

    unapproved_response = await client.post(
        "/purchase-orders",
        json=order_data,
    )
    assert unapproved_response.status_code == 400
    assert unapproved_response.json()["detail"] == (
        "Vendor is not approved for this item"
    )

    approve_response = await client.put(
        f"/items/{item_id}/vendors/{vendor_id}"
    )
    assert approve_response.status_code == 204

    approved_vendors_response = await client.get(f"/items/{item_id}/vendors")
    assert approved_vendors_response.status_code == 200
    assert approved_vendors_response.json() == [vendor_response.json()]

    remove_response = await client.delete(
        f"/items/{item_id}/vendors/{vendor_id}"
    )
    assert remove_response.status_code == 204

    restore_response = await client.put(
        f"/items/{item_id}/vendors/{vendor_id}"
    )
    assert restore_response.status_code == 204

    create_order_response = await client.post(
        "/purchase-orders",
        json=order_data,
    )
    assert create_order_response.status_code == 201
    purchase_order = create_order_response.json()

    list_orders_response = await client.get(
        "/purchase-orders",
        params={"item_id": item_id, "vendor_id": vendor_id},
    )
    assert list_orders_response.status_code == 200
    assert list_orders_response.json() == [purchase_order]

    get_order_response = await client.get(
        f"/purchase-orders/{purchase_order['id']}"
    )
    assert get_order_response.status_code == 200
    assert get_order_response.json() == purchase_order
