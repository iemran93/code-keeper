terraform {
  backend "s3" {
    bucket       = "crud-master-tfstate"
    key          = "eks/terraform.tfstate"
    region       = "eu-central-1"
    encrypt      = true
    use_lockfile = true
  }
}
