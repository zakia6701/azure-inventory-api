# Inventory API

[![CI](https://github.com/zakia6701/azure-inventory-api/actions/workflows/ci.yml/badge.svg)](https://github.com/zakia6701/azure-inventory-api/actions)

A Python REST API for tracking products in inventory, built from scratch on Azure with FastAPI, SQL, Terraform, and GitHub Actions CI.

## The business problem

A small business needs to know, at any moment, what products it has, how many are in stock, and what each one costs, without two products accidentally sharing the same identifier.

This API solves that one problem well: create a product once, with a unique SKU, look it up later, and list everything in stock. A duplicate SKU is rejected, bad input is rejected, and a missing product returns a clear 404 instead of crashing.

## What it does

- Create a product with a name, SKU, price, and quantity
- List all products
- Get one product by ID
- Reject a duplicate SKU with 409 Conflict
- Reject bad input, for example a price that is not a number, with 422
- Return 404 Product not found when an ID does not exist
- Persist products in SQL, so data survives an app restart

It is create and read only right now. There is no update or delete endpoint yet.

## Tech stack

- Python 3.13
- FastAPI, with Pydantic for request validation
- SQLite for products, a fixed-schema SQL store
- pytest and httpx for tests
- GitHub Actions for CI, on every push and pull request
- Terraform in the repo for the Azure home, not deployed yet

## Architecture

```mermaid
flowchart LR
    Client["Client<br/>curl / browser / tests"] --> API["FastAPI<br/>app/main.py"]
    API --> DB[("SQLite<br/>products table<br/>inventory.db")]
    API -->|409 on duplicate SKU| Client
```

Request flow:

1. A client sends an HTTP request, for example `POST /products`.
2. FastAPI routes it to the matching function in `app/main.py`.
3. Pydantic checks the shape of the data first. A bad price never reaches the database.
4. The function runs a SQL query through `app/database.py`.
5. SQLite enforces the UNIQUE rule on `sku`. A duplicate raises an `IntegrityError`, which the API turns into a 409.
6. The API returns JSON, with a status code that says what happened.

## API reference

Base URL when running locally: `http://127.0.0.1:8000`

Interactive docs, built in by FastAPI: `http://127.0.0.1:8000/docs`

| Method | Route | What it does | Success | Errors |
| --- | --- | --- | --- | --- |
| GET | `/` | Health check, API is running | 200 | - |
| GET | `/health` | Health check, status healthy | 200 | - |
| GET | `/products` | List all products | 200, a list | - |
| GET | `/products/{product_id}` | Get one product by ID | 200, one product | 404 Product not found |
| POST | `/products` | Create a product | 201, the created product | 409 SKU already exists, 422 bad input |

Product shape:

```json
{
  "name": "Test Widget",
  "sku": "TEST-1234",
  "price": 19.99,
  "quantity": 5
}
```

- `name`: string
- `sku`: string, unique, like an asset tag
- `price`: number
- `quantity`: integer

Example, create a product:

```bash
curl.exe -X POST http://127.0.0.1:8000/products -H "Content-Type: application/json" -d "{\"name\": \"Test Widget\", \"sku\": \"TEST-1234\", \"price\": 19.99, \"quantity\": 5}"
```

Example, list products:

```bash
curl.exe http://127.0.0.1:8000/products
```

## Project structure

```text
azure-inventory-api/
  app/
    __init__.py
    main.py        # FastAPI app, routes, Product model
    database.py    # SQLite connection, init_db, products table
  terraform/
    main.tf
    outputs.tf
    variables.tf
  tests/
    test_products.py   # 3 pytest tests
  .github/
    workflows/
      ci.yml           # GitHub Actions CI
  requirements.txt     # fastapi, uvicorn
  README.md
```

The database file `inventory.db` is created on first run and is ignored by Git, so it is not committed.

## Run it locally

Prerequisites: Python 3.13.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Then open `http://127.0.0.1:8000/docs` in a browser to try the endpoints, or use `curl.exe` as in the examples above.

On Windows PowerShell, use `curl.exe`, not `curl`, because `curl` in PowerShell is an alias for a different command. Use `python -m` when running pytest, see below for why that matters.

## Run the tests

```bash
python -m pytest -v
```

There are 3 tests in `tests/test_products.py`:

1. `GET /products` returns 200 and a list.
2. Creating a product, then creating the same SKU again, returns 201 the first time and 409 the second time.
3. Posting a product with a bad price returns 422.

Why `python -m pytest`, and not just `pytest`? Running with `-m` tells Python to run pytest from the project folder, so it adds the project folder to the path and `from app.main import app` can find the `app` package. Running bare `pytest` in CI only added the `tests` folder to the path, so it failed with `ModuleNotFoundError: No module named 'app'`, even though the code was fine. That was the first CI failure, fixed in commit `0d2bd92`.

## CI

GitHub Actions runs on every push and pull request, defined in `.github/workflows/ci.yml`:

- Runner: `ubuntu-latest`
- Python: `3.13`
- Steps: checkout, set up Python, install dependencies from `requirements.txt` plus `pytest` and `httpx`, then run `python -m pytest`

Status: green. The first run failed on the `pytest` vs `python -m pytest` import issue above. The fix run passed.

## How to recreate this from scratch

1. Create a Python project with FastAPI and a `Product` model: name, sku, price, quantity.
2. Add SQLite with a `products` table and a UNIQUE constraint on `sku`.
3. Add the routes: `GET /`, `GET /health`, `GET /products`, `GET /products/{product_id}`, `POST /products`.
4. Turn a duplicate SKU `IntegrityError` into a 409, and a missing ID into a 404.
5. Prove persistence: create a product, restart the app, check it is still there.
6. Write 3 pytest tests for list, duplicate SKU, and bad input.
7. Add `.github/workflows/ci.yml` to run `python -m pytest` on every push.
8. Push, read the Actions log if it is red, fix it, and push again until it is green.
9. Write this README, so someone else can run it without asking you.

## What is not built yet

Honest roadmap, not done:

- Stock-movement events in NoSQL, for flexible event data that does not fit a fixed product table
- Terraform deployment to Azure, the Terraform files are in the repo, they are not applied yet
- Azure account activation and live deployment
- Update and delete endpoints for products
- An architecture diagram file and a Loom walkthrough video

## Author

Zaki Ahmed, Systems Administrator at Emerson Electric
