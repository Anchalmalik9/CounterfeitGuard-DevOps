
variable "aws_region" {
  description = "AWS region for CounterfeitGuard."
  type        = string
  default     = "ap-southeast-2"
}

variable "project_name" {
  description = "Project name used for AWS resource naming."
  type        = string
  default     = "counterfeit-guard"
}

variable "environment" {
  description = "Deployment environment."
  type        = string
  default     = "dev"
}

variable "vpc_cidr" {
  description = "CIDR block for the main VPC."
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidrs" {
  description = "Two public subnets: Jenkins and application server."
  type        = list(string)

  default = [
    "10.0.1.0/24",
    "10.0.2.0/24"
  ]

  validation {
    condition     = length(var.public_subnet_cidrs) == 2
    error_message = "Exactly two public subnet CIDRs are required."
  }
}

variable "admin_cidr" {
  description = "Your public IP address in CIDR notation, ending in /32."
  type        = string

  validation {
    condition = (
      can(cidrnetmask(var.admin_cidr)) &&
      var.admin_cidr != "0.0.0.0/0"
    )
    error_message = "Provide your public IPv4 CIDR, such as 203.0.113.25/32. Do not use 0.0.0.0/0."
  }
}

variable "jenkins_allowed_cidr" {
  description = "Your public IP allowed to access Jenkins on port 8080."
  type        = string

  validation {
    condition = (
      can(cidrnetmask(var.jenkins_allowed_cidr)) &&
      var.jenkins_allowed_cidr != "0.0.0.0/0"
    )
    error_message = "Provide a restricted IPv4 CIDR, such as 203.0.113.25/32."
  }
}

variable "jenkins_instance_type" {
  description = "EC2 instance type for Jenkins."
  type        = string
  default     = "c7i-flex.large"
}

variable "app_instance_type" {
  description = "EC2 instance type for the Django application and PostgreSQL."
  type        = string
  default     = "c7i-flex.large"
}

variable "jenkins_volume_size" {
  description = "Jenkins EC2 root volume size in GB."
  type        = number
  default     = 30
}

variable "app_volume_size" {
  description = "Application EC2 root volume size in GB."
  type        = number
  default     = 25
}

variable "domain_name" {
  description = "Optional domain name. Leave empty to use the application Elastic IP."
  type        = string
  default     = ""
}

variable "db_name" {
  description = "PostgreSQL database name."
  type        = string
  default     = "counterfeit_guard"
}

variable "db_user" {
  description = "PostgreSQL database username."
  type        = string
  default     = "cg_user"
}

variable "seed_demo" {
  description = "Whether to load demonstration data during deployment."
  type        = bool
  default     = true
}
