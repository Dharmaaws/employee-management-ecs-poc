variable "aws_region" {
  description = "AWS region for this POC"
  type        = string
  default     = "ap-south-1"
}

variable "project_name" {
  type    = string
  default = "employee-management"
}

variable "environment" {
  type    = string
  default = "poc"
}

variable "github_owner" {
  description = "GitHub organization or username that owns the repository"
  type        = string
}

variable "github_repo" {
  description = "GitHub repository name"
  type        = string
}

variable "github_branch" {
  description = "Branch permitted to assume the deployment role"
  type        = string
  default     = "main"
}

variable "vpc_cidr" {
  type    = string
  default = "10.20.0.0/16"
}

variable "public_subnet_cidrs" {
  type    = list(string)
  default = ["10.20.1.0/24", "10.20.2.0/24"]
}
