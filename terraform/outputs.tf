output "app_url" {
  description = "Public URL of CounterfeitGuard (live after the first Jenkins deployment)."
  value       = local.app_public_url
}

output "jenkins_url" {
  description = "Jenkins web UI."
  value       = "http://${aws_eip.jenkins.public_ip}:8080"
}

output "app_public_ip" {
  value = aws_eip.app.public_ip
}

output "jenkins_public_ip" {
  value = aws_eip.jenkins.public_ip
}

output "app_private_ip" {
  description = "Private VPC address Jenkins uses to deploy."
  value       = aws_instance.app.private_ip
}

output "ssh_app" {
  value = "ssh -i ${local_sensitive_file.admin_private_key.filename} ubuntu@${aws_eip.app.public_ip}"
}

output "ssh_jenkins" {
  value = "ssh -i ${local_sensitive_file.admin_private_key.filename} ubuntu@${aws_eip.jenkins.public_ip}"
}

output "jenkins_initial_password_command" {
  description = "Run this to get the one-time Jenkins unlock password."
  value       = "ssh -i ${local_sensitive_file.admin_private_key.filename} ubuntu@${aws_eip.jenkins.public_ip} 'sudo cat /var/lib/jenkins/secrets/initialAdminPassword'"
}

output "vpc_id" {
  value = aws_vpc.main.id
}

output "public_subnet_ids" {
  value = aws_subnet.public[*].id
}

output "private_subnet_ids" {
  value = aws_subnet.private[*].id
}

output "db_password" {
  description = "PostgreSQL password (terraform output -raw db_password)."
  value       = random_password.db.result
  sensitive   = true
}
