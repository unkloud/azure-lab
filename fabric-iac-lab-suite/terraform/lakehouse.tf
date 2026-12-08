variable "workspace_id" {
  description = "现有 trial Fabric workspace 的 ID，用于免费的 item 实验。"
  type        = string
}

resource "fabric_lakehouse" "hands_on" {
  display_name = "FabricHandsOnLakehouse"
  workspace_id = var.workspace_id
}
