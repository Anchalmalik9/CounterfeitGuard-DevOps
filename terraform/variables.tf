# ---------------------------------------------------------------------------
# General
# ---------------------------------------------------------------------------
variable "aws_region" {
  description = "AWS region to deploy into (ap-south-1 = Mumbai)."
  type        = string
  default     = "ap-south-1"
}

variable "project_name" {
  description = "Name prefix used for every resource."
  type        = string
  default     = "counterfeit-guard"
}

variable "environment" {
  description = "Environment label (dev / staging / prod)."
  type        = string
  default     = "dev"
}

# ---------------------------------------------------------------------------
# Networking (VPC)
# ---------------------------------------------------------------------------
variable "vpc_cidr" {
  description = "CIDR block of the VPC."
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidrs" {
  description = "Two public subnets (different AZs) for Jenkins and the app server."
  type        = list(string)
  default     = ["10.0.1.0/24", "10.0.2.0/24"]
}

variable "private_subnet_cidrs" {
  description = "Two private subnets (no internet route) reserved for a future managed database (RDS)."
  type        = list(string)
  default     = ["10.0.11.0/24", "10.0.12.0/24"]
}

variable "admin_cidr" {
  description = "Your public IP in CIDR form (e.g. 203.0.113.25/32). Only this range may SSH into the servers."
  type        = string
  default     = "0.0.0.0/0"

  validation {
    condition     = can(cidrnetmask(var.admin_cidr))
    error_message = "admin_cidr must be a valid IPv4 CIDR, e.g. 203.0.113.25/32."
  }
}

variable "jenkins_allowed_cidr" {
  description = "Who may open the Jenkins UI on port 8080. Keep 0.0.0.0/0 if you want GitHub webhooks to reach Jenkins."
  type        = string
  default     = "0.0.0.0/0"

  validation {
    condition     = can(cidrnetmask(var.jenkins_allowed_cidr))
    error_message = "jenkins_allowed_cidr must be a valid IPv4 CIDR."
  }
}

# ---------------------------------------------------------------------------
# EC2
# ---------------------------------------------------------------------------
variable "jenkins_instance_type" {
  description = "Jenkins needs ~2 GB RAM plus room for Docker builds."
  type        = string
  default     = "t3.medium"
}

variable "app_instance_type" {
  description = "Runs PostgreSQL + Django + Nginx containers."
  type        = string
  default     = "t3.small"
}

variable "jenkins_volume_size" {
  description = "Root disk size (GB) of the Jenkins server."
  type        = number
  default     = 25
}

variable "app_volume_size" {
  description = "Root disk size (GB) of the app server."
  type        = number
  default     = 20
}

# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------
variable "domain_name" {
  description = "Optional domain that will point at the app (added to ALLOWED_HOSTS). Leave empty to use the Elastic IP."
  type        = string
  default     = ""
}

variable "db_name" {
  description = "PostgreSQL database name."
  type        = string
  default     = "counterfeit_guard"
}

variable "db_user" {
  description = "PostgreSQL user name."
  type        = string
  default     = "cg_user"
}

variable "seed_demo" {
  description = "Load demo users/products on start-up (good for project evaluation; set false for real use)."
  type        = bool
  default     = true
}
