# ---------------------------------------------------------------------------
# AMI: latest Ubuntu 24.04 LTS (Canonical)
# ---------------------------------------------------------------------------
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

# ---------------------------------------------------------------------------
# SSH keys
#   admin  : your key for `ssh ubuntu@...` (saved as <project>-key.pem next to this file)
#   deploy : used only by Jenkins to SSH into the app server
# ---------------------------------------------------------------------------
resource "tls_private_key" "admin" {
  algorithm = "ED25519"
}

resource "aws_key_pair" "admin" {
  key_name   = "${local.name}-admin"
  public_key = tls_private_key.admin.public_key_openssh
}

resource "local_sensitive_file" "admin_private_key" {
  content         = tls_private_key.admin.private_key_openssh
  filename        = "${path.module}/${local.name}-key.pem"
  file_permission = "0400"
}

resource "tls_private_key" "deploy" {
  algorithm = "ED25519"
}

# ---------------------------------------------------------------------------
# Application secrets (stored only in Terraform state and on the app server)
# ---------------------------------------------------------------------------
resource "random_password" "django_secret" {
  length           = 64
  special          = true
  override_special = "-_"
}

resource "random_password" "db" {
  length  = 32
  special = false
}

# ---------------------------------------------------------------------------
# Elastic IPs – stable public addresses that survive instance stop/start
# ---------------------------------------------------------------------------
resource "aws_eip" "app" {
  domain = "vpc"
  tags   = { Name = "${local.name}-app-eip" }
}

resource "aws_eip" "jenkins" {
  domain = "vpc"
  tags   = { Name = "${local.name}-jenkins-eip" }
}

locals {
  app_private_ip = cidrhost(var.public_subnet_cidrs[0], 10) # e.g. 10.0.1.10
  app_public_url = var.domain_name != "" ? "http://${var.domain_name}" : "http://${aws_eip.app.public_ip}"

  allowed_hosts = join(",", compact([
    aws_eip.app.public_ip, var.domain_name, local.app_private_ip, "localhost", "127.0.0.1",
  ]))

  csrf_trusted_origins = join(",", compact([
    "http://${aws_eip.app.public_ip}",
    var.domain_name != "" ? "http://${var.domain_name}" : "",
    var.domain_name != "" ? "https://${var.domain_name}" : "",
  ]))
}

# ---------------------------------------------------------------------------
# App server: Docker + docker compose (PostgreSQL, Django/gunicorn, Nginx)
# ---------------------------------------------------------------------------
resource "aws_instance" "app" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.app_instance_type
  subnet_id              = aws_subnet.public[0].id
  private_ip             = local.app_private_ip
  vpc_security_group_ids = [aws_security_group.app.id]
  key_name               = aws_key_pair.admin.key_name

  user_data = templatefile("${path.module}/templates/app_user_data.sh.tftpl", {
    deploy_public_key    = tls_private_key.deploy.public_key_openssh
    django_secret_key    = random_password.django_secret.result
    db_password          = random_password.db.result
    db_name              = var.db_name
    db_user              = var.db_user
    allowed_hosts        = local.allowed_hosts
    csrf_trusted_origins = local.csrf_trusted_origins
    seed_demo            = var.seed_demo ? "true" : "false"
  })

  root_block_device {
    volume_type           = "gp3"
    volume_size           = var.app_volume_size
    encrypted             = true
    delete_on_termination = true
  }

  metadata_options {
    http_tokens = "required" # IMDSv2 only
  }

  # Don't recreate the server (and lose the database) when a newer AMI is published
  # or the bootstrap script is edited.
  lifecycle {
    ignore_changes = [ami, user_data]
  }

  tags = { Name = "${local.name}-app", Role = "app" }
}

resource "aws_eip_association" "app" {
  instance_id   = aws_instance.app.id
  allocation_id = aws_eip.app.id
}

# ---------------------------------------------------------------------------
# Jenkins server: Jenkins (Java 21) + Docker for building images
# ---------------------------------------------------------------------------
resource "aws_instance" "jenkins" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.jenkins_instance_type
  subnet_id              = aws_subnet.public[1].id
  vpc_security_group_ids = [aws_security_group.jenkins.id]
  key_name               = aws_key_pair.admin.key_name

  user_data = templatefile("${path.module}/templates/jenkins_user_data.sh.tftpl", {
    deploy_private_key_b64 = base64encode(tls_private_key.deploy.private_key_openssh)
    app_private_ip         = local.app_private_ip
    app_public_url         = local.app_public_url
  })

  root_block_device {
    volume_type           = "gp3"
    volume_size           = var.jenkins_volume_size
    encrypted             = true
    delete_on_termination = true
  }

  metadata_options {
    http_tokens = "required"
  }

  lifecycle {
    ignore_changes = [ami, user_data]
  }

  tags = { Name = "${local.name}-jenkins", Role = "ci" }
}

resource "aws_eip_association" "jenkins" {
  instance_id   = aws_instance.jenkins.id
  allocation_id = aws_eip.jenkins.id
}
