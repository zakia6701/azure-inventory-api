# Inventory API

[![CI](https://github.com/zakia6701/azure-inventory-api/actions/workflows/ci.yml/badge.svg)](https://github.com/zakia6701/azure-inventory-api/actions/workflows/ci.yml)
[![Deploy](https://github.com/zakia6701/azure-inventory-api/actions/workflows/deploy.yml/badge.svg)](https://github.com/zakia6701/azure-inventory-api/actions/workflows/deploy.yml)
[![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A REST API for tracking products in inventory, with the Azure infrastructure it runs on
defined as code and a pipeline that tests and ships it.

Python and FastAPI for the service. Terraform for the infrastructure. GitHub Actions for
CI and CD, authenticating to Azure with short-lived OIDC tokens rather than stored secrets.

## The problem it solves

A small business needs to know what products it has, how many are in stock, and what each
one costs, without two products accidentally sharing the same identifier.

This API does that one thing properly. Products are created with a unique SKU, looked up by
ID, updated in place, and deleted. A duplicate SKU is rejected by the database, not by
application code that trusts itself to check first. Bad input is rejected before it reaches
SQL. A missing product returns a clear 404 instead of a stack trace.

## Architecture

```mermaid
flowchart LR
    subgraph dev["Workstation"]
        code["FastAPI app<br/>pytest suite"]
        tf["Terraform<br/>terraform/"]
    end

    subgraph gh["GitHub"]
        ci["CI<br/>ruff, pytest, coverage<br/>terraform validate"]
        cd["CD<br/>OIDC login, deploy, smoke test"]
    end

    subgraph azure["Azure"]
        plan["App Service plan<br/>Linux, F1"]
        app["Linux web app<br/>gunicorn + uvicorn workers"]
        db[("SQLite<br/>/home/data/inventory.db<br/>persistent mount")]
        state[("Storage account<br/>Terraform remote state")]
    end

    code -->|push| ci
    ci -->|green on main| cd
    cd -->|zip deploy| app
    tf -->|apply| plan
    tf -->|apply| app
    tf <-->|state| state
    plan --- app
    app --> db
```

Why each piece is there:

- **gunicorn with uvicorn workers**, not bare uvicorn, because App Service expects a process
  manager that can restart a crashed worker.
- **`/home/data/inventory.db`**, not the working directory, because `/home` is the only path
  App Service persists across a restart. Writing anywhere else loses every product silently.
- **Remote state in Azure Storage**, not a local `terraform.tfstate`, so the state is not
  trapped on one machine and the CD job can plan against the same state a human does.
- **OIDC federated credentials**, not a publish profile or client secret, so there is no
  long-lived credential in the repository or in GitHub secrets to leak or rotate.

## Request flow

1. A client sends an HTTP request, for example `POST /products`.
2. FastAPI routes it to a function in `app/main.py`.
3. Pydantic validates the body first. A negative price never reaches the database.
4. The function runs parameterised SQL through `app/database.py`. No string interpolation
   into queries.
5. SQLite enforces `UNIQUE` on `sku`. A duplicate raises `IntegrityError`, which becomes a
   409 rather than a 500.
6. The API returns JSON with a status code that says what actually happened.

## API reference

Base URL when running locally: `http://127.0.0.1:8000`
Interactive docs, generated from the code: `http://127.0.0.1:8000/docs`

| Method | Route | What it does | Success | Errors |
| --- | --- | --- | --- | --- |
| GET | `/` | Service banner and version | 200 | — |
| GET | `/health` | Liveness probe the deploy polls | 200 | — |
| GET | `/products` | List all products | 200 | — |
| GET | `/products/{id}` | Get one product | 200 | 404 |
| POST | `/products` | Create a product | 201 | 409 duplicate SKU, 422 invalid |
| PATCH | `/products/{id}` | Update any subset of fields | 200 | 404, 409, 422 |
| DELETE | `/products/{id}` | Delete a product | 204 | 404 |

Product shape:

```json
{
  "id": 1,
  "name": "Dell WD19S Dock",
  "sku": "DOCK-WD19S",
  "price": 199.99,
  "quantity": 12
}
```

`name` is 1 to 200 characters, `sku` is unique and up to 64 characters, `price` and
`quantity` cannot be negative.

Create a product:

```bash
curl -X POST http://127.0.0.1:8000/products \
  -H "Content-Type: application/json" \
  -d '{"name": "Dell WD19S Dock", "sku": "DOCK-WD19S", "price": 199.99, "quantity": 12}'
```

Update just the stock count:

```bash
curl -X PATCH http://127.0.0.1:8000/products/1 \
  -H "Content-Type: application/json" \
  -d '{"quantity": 7}'
```

On Windows PowerShell use `curl.exe`, because `curl` there is an alias for
`Invoke-WebRequest` and takes different arguments.

## Run it locally

Requires Python 3.12 or 3.13.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Then open `http://127.0.0.1:8000/docs`.

With Docker instead:

```bash
docker build -t inventory-api .
docker run -p 8000:8000 -v inventory-data:/home/data inventory-api
```

## Tests

```bash
python -m pytest --cov=app --cov-report=term-missing
```

23 tests, 100% statement coverage of `app/`. They cover the happy paths, every error code the
API can return, partial updates, six invalid-input cases, and one test that opens a second
connection to prove the data is really in SQLite and not in process memory.

`tests/conftest.py` points `DB_PATH` at a temporary file **before** importing the app, so
running the suite never touches a real `inventory.db`. Each test starts from an empty table.

Run with `python -m pytest`, not bare `pytest`. Bare `pytest` does not put the project root on
`sys.path`, so `from app.main import app` fails with `ModuleNotFoundError` even though the
code is correct. That was this repo's first red CI run.

## Infrastructure

```text
terraform/
  bootstrap/main.tf        # run once: creates the remote state storage account
  providers.tf             # provider versions, azurerm backend as partial config
  main.tf                  # resource group, App Service plan, Linux web app
  variables.tf             # every tunable, with defaults that match the live setup
  outputs.tf               # API URL, web app name for the CD secret
  backend.hcl.example      # copy to backend.hcl, fill in, gitignored
  terraform.tfvars.example
```

First run, which creates the state backend and keeps its own state local on purpose:

```bash
cd terraform/bootstrap
terraform init && terraform apply
terraform output -json backend_config
```

Then the main stack:

```bash
cd terraform
cp backend.hcl.example backend.hcl        # paste the values from above
terraform init -backend-config=backend.hcl
terraform plan
terraform apply
```

The resource group `rg-inventory-api` was created by hand before this Terraform existed, so
import it once instead of letting Terraform try to create a second one:

```bash
terraform import azurerm_resource_group.main \
  "/subscriptions/$ARM_SUBSCRIPTION_ID/resourceGroups/rg-inventory-api"
```

`always_on` is forced to `false` while `sku_name` is `F1`. The free tier does not support it
and the apply fails outright if it is set.

## CI and CD

**CI** (`.github/workflows/ci.yml`) runs on every push and pull request:

- `ruff check` and `ruff format --check`
- `pytest` with coverage on Python 3.12 and 3.13, failing under 90%
- `terraform fmt -check` and `terraform validate` on both stacks, with `-backend=false` so no
  Azure credentials are needed

**CD** (`.github/workflows/deploy.yml`) runs on green pushes to `main`: tests, then an OIDC
login to Azure, a zip deploy of `app/` and `requirements.txt`, then a smoke test that polls
`/health` up to 20 times, because a cold F1 instance is slow to answer its first request. If
`/health` never returns 200 the run fails rather than reporting a deploy that did not work.

A preflight job checks whether the Azure secrets exist and skips the deploy cleanly if they
do not, so the workflow does not show a failed badge on a fresh clone.

Four repository secrets are needed: `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`,
`AZURE_SUBSCRIPTION_ID`, and `AZURE_WEBAPP_NAME`. The first three come from an Entra ID app
registration with a federated credential scoped to this repository, which is what lets the
pipeline authenticate without storing a secret:

```bash
az ad app create --display-name "github-inventory-api"
# then add a federated credential for:
#   subject: repo:zakia6701/azure-inventory-api:ref:refs/heads/main
#   issuer:  https://token.actions.githubusercontent.com
```

`AZURE_WEBAPP_NAME` is the `web_app_name` output from `terraform apply`.

## Status

Built and verified: the API, the test suite, CI, the Terraform for the whole stack, the CD
workflow, and the container image.

Not yet live. The remaining work is account-level, not code-level: the Azure subscription
needs an active payment method after the trial credit expired, and the F1 quota in East US
needs to be at least 1. Once `terraform apply` succeeds, the deploy workflow takes over and
this README gets the live URL.

Also not built, and deliberately out of scope for now:

- Stock-movement events in a document store, for event data that does not fit a fixed table
- Authentication, which this has none of
- Postgres instead of SQLite, which is where this goes if it ever needs concurrent writers

## Author

Zaki Ahmed — Systems Administrator at Emerson Electric, moving into cloud engineering.
