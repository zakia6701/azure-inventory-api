# Inventory API infrastructure.
#
# Creates: a resource group, a Linux App Service plan on the free F1 tier,
# and a Python web app running the FastAPI app behind gunicorn.
#
# The resource group already existed before this file did. Import it once
# rather than letting Terraform try to create it a second time:
#
#   terraform import azurerm_resource_group.main \
#     /subscriptions/$ARM_SUBSCRIPTION_ID/resourceGroups/rg-inventory-api

resource "random_string" "suffix" {
  length  = 6
  lower   = true
  numeric = true
  special = false
  upper   = false
}

resource "azurerm_resource_group" "main" {
  name     = var.resource_group_name
  location = var.location
  tags     = var.tags
}

resource "azurerm_service_plan" "main" {
  name                = "asp-${var.app_name_prefix}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  os_type             = "Linux"
  sku_name            = var.sku_name
  tags                = var.tags
}

resource "azurerm_linux_web_app" "main" {
  name                = "${var.app_name_prefix}-${random_string.suffix.result}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_service_plan.main.location
  service_plan_id     = azurerm_service_plan.main.id

  https_only = true
  tags       = var.tags

  # always_on is forced off on F1: the free tier does not support it and
  # the apply fails outright if it is set true.
  site_config {
    always_on  = var.sku_name == "F1" ? false : true
    ftps_state = "Disabled"

    application_stack {
      python_version = var.python_version
    }

    app_command_line = "gunicorn -w ${var.gunicorn_workers} -k uvicorn.workers.UvicornWorker app.main:app --bind=0.0.0.0:8000 --timeout 120"
  }

  # DB_PATH is the setting that makes the data survive. Without it SQLite
  # writes to the ephemeral working directory and every product disappears
  # on restart; /home is the only persistent mount on App Service.
  # SCM_DO_BUILD_DURING_DEPLOYMENT tells Oryx to install requirements.txt
  # on the server during deployment.
  app_settings = {
    DB_PATH                             = var.db_path
    SCM_DO_BUILD_DURING_DEPLOYMENT      = "true"
    ENABLE_ORYX_BUILD                   = "true"
    WEBSITES_ENABLE_APP_SERVICE_STORAGE = "true"
    PYTHONUNBUFFERED                    = "1"
  }

  logs {
    http_logs {
      file_system {
        retention_in_days = 3
        retention_in_mb   = 25
      }
    }

    application_logs {
      file_system_level = "Information"
    }
  }

  lifecycle {
    # The CD workflow pushes code to this app. Don't let Terraform fight it.
    ignore_changes = [
      site_config[0].application_stack[0].python_version,
    ]
  }
}
