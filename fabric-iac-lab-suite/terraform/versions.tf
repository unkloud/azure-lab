terraform {
  required_version = ">= 1.11.0"

  required_providers {
    fabric = {
      source  = "microsoft/fabric"
      version = "~> 1.15"
    }
  }
}

provider "fabric" {
  # 使用本地 Azure CLI 身份。先运行 `az login --allow-no-subscriptions`。
  # CI 场景改用窄权限的专用 workload identity/service principal。
  use_cli = true
}
