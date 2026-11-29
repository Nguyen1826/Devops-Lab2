data "aws_ami" "amazon_linux" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["al2023-ami-2023.*-kernel-*-x86_64"]
    ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}

  filter {
    name   = "architecture"
    values = ["x86_64"]
    ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
    ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}

  filter {
    name   = "root-device-type"
    values = ["ebs"]
    ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}

  filter {
    name   = "state"
    values = ["available"]
    ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}
  ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}

resource "aws_instance" "public" {
  ami           = data.aws_ami.amazon_linux.id
  instance_type = var.instance_type
  key_name      = var.key_name

  subnet_id                   = var.public_subnet_id
  vpc_security_group_ids      = [var.public_security_group_id]
  associate_public_ip_address = true
  ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name

  root_block_device {
    volume_size           = 8
    volume_type           = "gp3"
    encrypted             = true
    delete_on_termination = true
    ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}

  metadata_options {
    http_tokens = "required"
    ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}

  tags = {
    Name    = "${var.project_name  ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}-public-ec2"
    Project = var.project_name
    ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}
  ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}

resource "aws_instance" "private" {
  ami           = data.aws_ami.amazon_linux.id
  instance_type = var.instance_type
  key_name      = var.key_name

  subnet_id                   = var.private_subnet_id
  vpc_security_group_ids      = [var.private_security_group_id]
  associate_public_ip_address = false
  ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name

  root_block_device {
    volume_size           = 8
    volume_type           = "gp3"
    encrypted             = true
    delete_on_termination = true
    ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}

  metadata_options {
    http_tokens = "required"
    ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}

  tags = {
    Name    = "${var.project_name  ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}-private-ec2"
    Project = var.project_name
    ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}
  ebs_optimized = true
  monitoring = true
  iam_instance_profile = aws_iam_instance_profile.ec2_profile.name
}