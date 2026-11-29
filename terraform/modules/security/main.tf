resource "aws_default_security_group" "this" {
  vpc_id = var.vpc_id

  ingress = []
  egress  = []

  tags = {
    Name    = "${var.project_name}-default-sg"
    Project = var.project_name
  }
}

resource "aws_security_group" "public" {
  #checkov:skip=CKV2_AWS_5:Attached to module.compute.aws_instance.public via public_security_group_id output.
  description = "Public security group for SSH access"
  name        = "${var.project_name}-public-sg"

  vpc_id = var.vpc_id

  tags = {
    Name    = "${var.project_name}-public-sg"
    Project = var.project_name
  }
}

resource "aws_security_group" "private" {
  #checkov:skip=CKV2_AWS_5:Attached to module.compute.aws_instance.private via private_security_group_id output.
  name        = "${var.project_name}-private-sg"
  description = "SSH access from public EC2"
  vpc_id      = var.vpc_id

  tags = {
    Name    = "${var.project_name}-private-sg"
    Project = var.project_name
  }
}

resource "aws_vpc_security_group_ingress_rule" "public_ssh" {
  description       = "Allow SSH from allowed CIDR to public SG"
  security_group_id = aws_security_group.public.id
  cidr_ipv4         = var.allowed_ssh_cidr
  ip_protocol       = "tcp"
  from_port         = 22
  to_port           = 22
}

resource "aws_vpc_security_group_ingress_rule" "private_ssh" {
  #checkov:skip=CKV_AWS_24:SSH source is exclusively the public security group via referenced_security_group_id; no CIDR ingress.
  description       = "Allow SSH from public SG to private SG"
  security_group_id = aws_security_group.private.id

  referenced_security_group_id = aws_security_group.public.id
  ip_protocol                  = "tcp"
  from_port                    = 22
  to_port                      = 22
}
resource "aws_vpc_security_group_egress_rule" "public_outbound" {
  description       = "Allow public instance outbound traffic"
  security_group_id = aws_security_group.public.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

resource "aws_vpc_security_group_egress_rule" "private_outbound" {
  description       = "Allow private instance outbound traffic through NAT"
  security_group_id = aws_security_group.private.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}
