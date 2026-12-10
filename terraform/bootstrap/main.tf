# One-time bootstrap: creates the Azure Storage account that holds the
# remote Terraform state for the main stack in ../
#
# This stack keeps its own state local, on purpose. Something has to exist
# before remote state can, and that chicken-and-egg problem is why this is
# a separate directory rather than part of the main stack.
#
#   cd terraform/bootstrap
#   terraform init
#   terraform apply
#   terraform output -json          # feed these into ../backend.hcl
#
# Run it once. After that you never touch this directory again.

terraform {
  required_version = ">= 1.6.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

provider "azurerm" {
  features {}
  subscription_id = var.subscription_id
}

variable "subscription_id" {
  description = "Azure subscription ID. Leave null to use ARM_SUBSCRIPTION_ID."
  type        = string
  default     = null
}

variable "location" {
  type    = string
  default = "eastus"
}

resource "random_string" "suffix" {
  length  = 8
  lower   = true
  numeric = true
  special = false
  upper   = false
}

resource "azurerm_resource_group" "tfstate" {
  name     = "rg-tfstate"
  location = var.location

  tags = {
    purpose    = "terraform-remote-state"
    managed_by = "terraform"
  }
}

resource "azurerm_storage_account" "tfstate" {
  name                     = "sttfstate${random_string.suffix.result}"
  resource_group_name      = azurerm_resource_group.tfstate.name
  location                 = azurerm_resource_group.tfstate.location
  account_tier             = "Standard"
  account_replication_type = "LRS"

  # State files hold resource IDs and sometimes secrets. Lock the account down.
  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false

  blob_properties {
    # Lets you roll back a state file you corrupted.
    versioning_enabled = true

    delete_retention_policy {
      days = 30
    }
  }

  tags = {
    purpose    = "terraform-remote-state"
    managed_by = "terraform"
  }
}

resource "azurerm_storage_container" "tfstate" {
  name                  = "tfstate"
  storage_account_id    = azurerm_storage_account.tfstate.id
  container_access_type = "private"
}

output "backend_config" {
  description = "Paste these values into ../backend.hcl"
  value = {
    resource_group_name  = azurerm_resource_group.tfstate.name
    storage_account_name = azurerm_storage_account.tfstate.name
    container_name       = azurerm_storage_container.tfstate.name
    key                  = "inventory-api.tfstate"
    use_azuread_auth     = true
  }
}
