output "cluster_name" {
  value = module.eks.cluster_name
}

output "cluster_endpoint" {
  value = module.eks.cluster_endpoint
}

output "cluster_region" {
  value = local.region
}

output "vpc_id" {
  value = module.vpc.vpc_id
}

# Output the values we need for testing
# output "cognito_user_pool_id" {
#   value = aws_cognito_user_pool.main.id
# }

# output "cognito_client_id" {
#   value = aws_cognito_user_pool_client.main.id
# }

# output "cognito_domain" {
#   value = "https://crud-master-auth.auth.${local.region}.amazoncognito.com"
# }


