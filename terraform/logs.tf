resource "aws_cloudwatch_log_group" "ssm" {
  name              = "/aws/ssm/AWS-RunShellScript"
  retention_in_days = 90
}
