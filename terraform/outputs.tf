output "resource_group_name" {
  description = "Resource group holding the API."
  value       = azurerm_resource_group.main.name
}

output "app_service_plan" {
  description = "Plan name and SKU."
  value       = "${azurerm_service_plan.main.name} (${azurerm_service_plan.main.sku_name})"
}

output "web_app_name" {
  description = "Web app name. The CD workflow needs this as the AZURE_WEBAPP_NAME secret."
  value       = azurerm_linux_web_app.main.name
}

output "api_url" {
  description = "Public base URL of the API."
  value       = "https://${azurerm_linux_web_app.main.default_hostname}"
}

output "docs_url" {
  description = "Interactive OpenAPI docs."
  value       = "https://${azurerm_linux_web_app.main.default_hostname}/docs"
}

output "health_url" {
  description = "Health endpoint the deploy smoke test hits."
  value       = "https://${azurerm_linux_web_app.main.default_hostname}/health"
}
