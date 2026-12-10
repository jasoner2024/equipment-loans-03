terraform {
  required_version = ">= 1.6"
}

# Change terraform/q1-3/main.tf so that it has:
# 1. A Terraform variable base_cidr (text, default 10.20.0.0/16).

variable "base_cidr" {
  type = string
  default = "10.20.0.0/16"
}
# 2. A Terraform variable labs (a list of text, default ["COM1", "COM3", "UTWN"]).
variable "labs" {
  type = list(string)
  default = [ "COM1", "COM2", "UTWN" ]
}
# 3. Lab number n in the list (counting from 1) gets network number n of size /24. 
locals {
  bits = (24 - split("/", var.base_cidr)[1])

# With the defaults: COM1 = 10.20.1.0/24, COM3 = 10.20.2.0/24, UTWN = 10.20.3.0/24. Terraform works the networks out: do not type them in.
  networks = {
    for i, lab in var.labs : lab => cidrsubnet(var.base_cidr, local.bits, i + 1)
  }

}
# 4. A Terraform output networks: a map from lab to network.
output "networks" {
  value = local.networks
}


# 5. The same map written as JSON to out/networks.json.
resource "local_file" "networks_json" {
  content  = jsonencode(local.networks)
  filename = "${path.module}/out/networks.json"
}
