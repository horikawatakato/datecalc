data "aws_ami" "datecalc" {
  most_recent = true
  owners      = ["self"]

  filter {
    name   = "name"
    values = ["datecalc-*"]
  }
}

data "aws_subnet" "default" {
  availability_zone = "ap-northeast-1d"
  default_for_az    = true
}

resource "aws_instance" "datecalc" {
  ami                     = data.aws_ami.datecalc.id
  instance_type           = "t3.micro"
  subnet_id               = data.aws_subnet.default.id
  vpc_security_group_ids  = [aws_security_group.datecalc.id]
  iam_instance_profile    = aws_iam_instance_profile.ec2.name
  key_name                = "datecalc-key"
  disable_api_termination = true

  credit_specification {
    cpu_credits = "unlimited"
  }

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  root_block_device {
    volume_type = "gp3"
    volume_size = 30
  }

  tags = {
    Name = "datecalc"
  }

  lifecycle {
    # AMI の更新による EC2 の再作成を防ぐ
    ignore_changes  = [ami]
    prevent_destroy = true
  }
}

resource "aws_eip" "datecalc" {
  domain   = "vpc"
  instance = aws_instance.datecalc.id

  lifecycle {
    prevent_destroy = true
  }
}
