terraform {
  required_version = ">= 1.7, < 2"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
  backend "s3" {}
}

variable "subnet_id" { type = string }
variable "hostname" { type = string }
variable "zone_id" { type = string }
variable "configuration_secret_arn" { type = string }
variable "instance_type" {
  type    = string
  default = "t3.large"
}

data "aws_subnet" "host" { id = var.subnet_id }
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]
  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
}
resource "aws_s3_bucket" "releases" { bucket_prefix = "codementor-releases-" }
resource "aws_s3_bucket_public_access_block" "releases" {
  bucket                  = aws_s3_bucket.releases.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
resource "aws_security_group" "host" {
  name_prefix = "codementor-"
  vpc_id      = data.aws_subnet.host.vpc_id
  dynamic "ingress" {
    for_each = toset([80, 443])
    content {
      from_port   = ingress.value
      to_port     = ingress.value
      protocol    = "tcp"
      cidr_blocks = ["0.0.0.0/0"]
    }
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
resource "aws_iam_role" "host" {
  name_prefix = "codementor-host-"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "ec2.amazonaws.com" }, Action = "sts:AssumeRole" }]
  })
}
resource "aws_iam_role_policy_attachment" "ssm" {
  role       = aws_iam_role.host.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}
resource "aws_iam_role_policy" "read_release" {
  role = aws_iam_role.host.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = "s3:GetObject", Resource = "${aws_s3_bucket.releases.arn}/releases/*" },
      { Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = var.configuration_secret_arn }
    ]
  })
}
resource "aws_iam_instance_profile" "host" { role = aws_iam_role.host.name }
resource "aws_instance" "host" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  subnet_id              = var.subnet_id
  vpc_security_group_ids = [aws_security_group.host.id]
  iam_instance_profile   = aws_iam_instance_profile.host.name
  metadata_options {
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }
  root_block_device {
    volume_size           = 40
    volume_type           = "gp3"
    encrypted             = true
    delete_on_termination = false
  }
  user_data = <<-SCRIPT
    #!/bin/bash
    set -eu
    apt-get update
    DEBIAN_FRONTEND=noninteractive apt-get install -y docker.io docker-compose-v2
    snap install aws-cli --classic
    systemctl enable --now docker
    install -d -m 0700 /opt/codementor/releases
  SCRIPT
  lifecycle { ignore_changes = [ami] }
  tags = { Name = "codementor" }
}
resource "aws_eip" "host" {
  domain   = "vpc"
  instance = aws_instance.host.id
}
resource "aws_route53_record" "host" {
  zone_id = var.zone_id
  name    = var.hostname
  type    = "A"
  ttl     = 300
  records = [aws_eip.host.public_ip]
}
output "instance_id" { value = aws_instance.host.id }
output "release_bucket" { value = aws_s3_bucket.releases.id }
output "url" { value = "https://${var.hostname}" }
