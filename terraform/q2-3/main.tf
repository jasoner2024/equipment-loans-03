terraform {
  required_version = ">= 1.6"
}

locals {
  labs = yamldecode(file("${path.module}/../items.yaml")).labs
}

module "lab_sheet" {
  source = "../modules/lab-sheet"

  for_each = local.labs

  lab = each.key
  items = each.value
}

output "files" {
  value = {for lab, m in module.lab_sheet : lab => m.file }
}

output "total_items" {
  value = sum([for m in module.lab_sheet : m.item_count])
}