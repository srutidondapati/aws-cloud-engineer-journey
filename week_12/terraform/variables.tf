variable "region" {
  type    = string
  default = "us-west-1"
}

variable "project" {
  type    = string
  default = "propertylite"
}

variable "vpc_cidr" {
  type    = string
  default = "10.0.0.0/16"
}

variable "app_port" {
  type    = number
  default = 8080
}

variable "health_check_path" {
  type    = string
  default = "/health"
}

variable "github_repo" {
  type    = string
  default = "srutidondapati/aws-cloud-engineer-journey"
}
