# ---------------------------------------------------------
# CounterfeitGuard deployment outputs
# ---------------------------------------------------------

output "app_url" {
  description = "Public URL of CounterfeitGuard."
  value       = local.app_public_url
}

output "jenkins_url" {
  description = "Jenkins web dashboard."
  value       = "http://${aws_eip.jenkins.public_ip}:8080"
}

# ---------------------------------------------------------
# Public and private IP addresses
# ---------------------------------------------------------

output "app_public_ip" {
  description = "Public Elastic IP of the application server."
  value       = aws_eip.app.public_ip
}

output "jenkins_public_ip" {
  description = "Public Elastic IP of the Jenkins server."
  value       = aws_eip.jenkins.public_ip
}

output "app_private_ip" {
  description = "Private IP used by Jenkins to deploy to the application server."
  value       = aws_instance.app.private_ip
}

output "jenkins_private_ip" {
  description = "Private IP of the Jenkins server."
  value       = aws_instance.jenkins.private_ip
}

# ---------------------------------------------------------
# SSH commands
# ---------------------------------------------------------

output "ssh_app" {
  description = "SSH command for the application server."
  value       = "ssh -i ${local_sensitive_file.admin_private_key.filename} ubuntu@${aws_eip.app.public_ip}"
}

output "ssh_jenkins" {
  description = "SSH command for the Jenkins server."
  value       = "ssh -i ${local_sensitive_file.admin_private_key.filename} ubuntu@${aws_eip.jenkins.public_ip}"
}

# ---------------------------------------------------------
# Jenkins initial administrator password
# ---------------------------------------------------------

output "jenkins_initial_password_command" {
  description = "Command to retrieve the Jenkins initial administrator password."
  value       = "ssh -i ${local_sensitive_file.admin_private_key.filename} ubuntu@${aws_eip.jenkins.public_ip} 'sudo cat /var/lib/jenkins/secrets/initialAdminPassword'"
}

# ---------------------------------------------------------
# VPC and subnet information
# ---------------------------------------------------------

output "vpc_id" {
  description = "ID of the CounterfeitGuard VPC."
  value       = aws_vpc.main.id
}

output "public_subnet_ids" {
  description = "IDs of the two public subnets."
  value       = aws_subnet.public[*].id
}

# ---------------------------------------------------------
# PostgreSQL credentials
# ---------------------------------------------------------

output "db_password" {
  description = "PostgreSQL password. Retrieve using terraform output -raw db_password."
  value       = random_password.db.result
  sensitive   = true
}