# Multi-Vendor Inventory System

Implementation of the technical assessment.

Tech stack: FastAPI, SQLAlchemy, PostgreSQL

## Running the submission

Docker is the only prerequisite.

```bash
docker compose up --build
```

The API runs at `http://localhost:8000`. Swagger UI is available at `http://localhost:8000/docs`.

PostgreSQL starts in the same Compose project. The API waits for it to become healthy and creates the tables on startup.

To stop both containers:

```bash
docker compose down
```

## API

### Items

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/items` | Create an item |
| `GET` | `/items` | List items |
| `GET` | `/items/{item_id}` | Get an item |
| `PATCH` | `/items/{item_id}` | Update its name or stock quantity |

### Vendors

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/vendors` | Create a vendor |
| `GET` | `/vendors` | List vendors |
| `GET` | `/vendors/{vendor_id}` | Get a vendor |
| `PATCH` | `/vendors/{vendor_id}` | Update a vendor |

### Item vendors

| Method | Path | Description |
| --- | --- | --- |
| `PUT` | `/items/{item_id}/vendors/{vendor_id}` | Approve a vendor for an item |
| `GET` | `/items/{item_id}/vendors` | List vendors approved for an item |
| `DELETE` | `/items/{item_id}/vendors/{vendor_id}` | Remove an approval |

### Purchase orders

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/purchase-orders` | Create a purchase order |
| `GET` | `/purchase-orders` | List purchase orders |
| `GET` | `/purchase-orders/{order_id}` | Get a purchase order |

`GET /items` and `GET /vendors` accept `limit` and `offset`. Purchase orders can also be filtered by `item_id` and `vendor_id`.

## Purchase order validation

Before creating a purchase order, the API checks for the `(item_id, vendor_id)` pair in `item_vendors`. The same pair is enforced by a composite foreign key on `purchase_orders`.

## Tests

With the containers running:

```bash
docker compose exec api pytest
```

Test data is rolled back after each test.
