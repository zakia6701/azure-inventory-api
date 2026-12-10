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

  # Remote state in Azure Storage, supplied as partial config so no
  # account names or keys are committed:
  #
  #   terraform init -backend-config=backend.hcl
  #
  # Create the backend once with the stack in ./bootstrap, then copy
  # backend.hcl.example to backend.hcl and fill it in.
  #
  # To run with local state instead, comment out the backend block below.
  backend "azurerm" {}
}

provider "azurerm" {
  features {}

  # Reads ARM_SUBSCRIPTION_ID from the environment when left null,
  # which is how the CI deploy job supplies it.
  subscription_id = var.subscription_id
}
