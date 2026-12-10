terraform {
  required_providers {
    local = {
        source = "hashicorp/local"
    }
  }
}

variable "lab" {
  type = string
}

variable "items" {
  type = list(object({
    id = string
    name = string
  }))
}

resource "local_file" "lab_sheet" {
  filename = "${path.root}/out/${var.lab}.json"
  content = jsonencode({
    lab = var.lab
    count = length(var.items)
    items = sort([for item in var.items : item.id])
  })
}

output "file" {
    value = local_file.lab_sheet.filename
}

output "item_count" {
  value = length(var.items)
}

# 1. Create the module in terraform/modules/lab-sheet/ with:
#    - Terraform variables lab (text) and items (a list of objects, each with id and name).
#    - A file out/<lab>.json in the folder where Terraform runs (terraform/q2-3/), holding 
# {"lab": ..., "count": <number of items>, "items": [the item IDs, sorted]}.
#    - Terraform outputs file (the path of the file) and item_count.
