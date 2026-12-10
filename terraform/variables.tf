variable "subscription_id" {
  description = "Azure subscription ID. Leave null to use ARM_SUBSCRIPTION_ID from the environment."
  type        = string
  default     = null
}

variable "resource_group_name" {
  description = "Resource group that holds the API and its plan."
  type        = string
  default     = "rg-inventory-api"
}

variable "location" {
  description = "Azure region. East US is where the F1 quota was granted."
  type        = string
  default     = "eastus"
}

variable "app_name_prefix" {
  description = "Prefix for the web app name. A random suffix is appended, because *.azurewebsites.net must be globally unique."
  type        = string
  default     = "inventory-api"

  validation {
    condition     = can(regex("^[a-z0-9-]{3,40}$", var.app_name_prefix))
    error_message = "Use lowercase letters, digits and hyphens only, 3 to 40 characters."
  }
}

variable "sku_name" {
  description = "App Service plan SKU. F1 is the free tier and costs nothing."
  type        = string
  default     = "F1"
}

variable "python_version" {
  description = "Python runtime version on the Linux web app."
  type        = string
  default     = "3.13"
}

variable "gunicorn_workers" {
  description = "Gunicorn worker count. Keep this at 1 on F1, which has 1 GB of memory and a daily CPU quota."
  type        = number
  default     = 1
}

variable "db_path" {
  description = "Where SQLite lives on the web app. /home is the only directory App Service persists across restarts."
  type        = string
  default     = "/home/data/inventory.db"
}

variable "tags" {
  description = "Tags applied to every resource."
  type        = map(string)
  default = {
    project     = "azure-inventory-api"
    managed_by  = "terraform"
    environment = "dev"
  }
}
