provider "aws" {
  region = local.region
}

provider "kubernetes" {
  host                   = module.eks.cluster_endpoint
  cluster_ca_certificate = base64decode(module.eks.cluster_certificate_authority_data)
  exec {
    api_version = "client.authentication.k8s.io/v1beta1"
    command     = "aws"
    args        = ["eks", "get-token", "--cluster-name", module.eks.cluster_name, "--region", local.region]
  }
}

locals {
  name               = "CRUD-master"
  kubernetes_version = "1.32"
  region             = "eu-central-1"

  vpc_cidr = "10.0.0.0/16"
  azs      = ["eu-central-1a", "eu-central-1b", "eu-central-1c"]

  tags = {
    Project     = local.name
    Environment = "dev-reboot"
    Owner       = "emarei"
  }
}

# VPC
module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 6.0"

  name = local.name
  cidr = local.vpc_cidr

  azs             = local.azs
  private_subnets = [for k, v in local.azs : cidrsubnet(local.vpc_cidr, 4, k)]
  public_subnets  = [for k, v in local.azs : cidrsubnet(local.vpc_cidr, 8, k + 48)]
  intra_subnets   = [for k, v in local.azs : cidrsubnet(local.vpc_cidr, 8, k + 52)]

  enable_nat_gateway = true
  single_nat_gateway = true

  public_subnet_tags = {
    "kubernetes.io/role/elb" = 1
  }

  private_subnet_tags = {
    "kubernetes.io/role/internal-elb" = 1
  }

  tags = local.tags
}

# ebs for pvc
module "ebs_csi_irsa" {
  source  = "terraform-aws-modules/iam/aws//modules/iam-role-for-service-accounts-eks"
  version = "~> 5.0"

  role_name             = "ebs-csi-${local.name}"
  attach_ebs_csi_policy = true

  oidc_providers = {
    main = {
      provider_arn               = module.eks.oidc_provider_arn
      namespace_service_accounts = ["kube-system:ebs-csi-controller-sa"]
    }
  }
}

# ALB
module "alb_controller_irsa" {
  source  = "terraform-aws-modules/iam/aws//modules/iam-role-for-service-accounts-eks"
  version = "~> 5.0"

  role_name                              = "alb-controller-${local.name}"
  attach_load_balancer_controller_policy = true

  oidc_providers = {
    main = {
      provider_arn               = module.eks.oidc_provider_arn
      namespace_service_accounts = ["kube-system:aws-load-balancer-controller"]
    }
  }
}

# aws eks
module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "21.16.0"

  kubernetes_version = local.kubernetes_version

  name                   = local.name
  endpoint_public_access = true
  enable_cluster_creator_admin_permissions = true

  addons = {
    coredns = {
      most_recent                 = true
      resolve_conflicts_on_create = "OVERWRITE"
    }
    kube-proxy = {
      most_recent                 = true
      resolve_conflicts_on_create = "OVERWRITE"
    }
    aws-ebs-csi-driver = {
      most_recent              = true
      resolve_conflicts_on_create = "OVERWRITE"
      service_account_role_arn = module.ebs_csi_irsa.iam_role_arn
    }
    vpc-cni = {
      most_recent                 = true
      resolve_conflicts_on_create = "OVERWRITE"
    }
  }

  vpc_id                   = module.vpc.vpc_id
  subnet_ids               = module.vpc.private_subnets
  control_plane_subnet_ids = module.vpc.intra_subnets

  eks_managed_node_groups = {
    CRUD-master-cluster-wg = {
      min_size                              = 1
      max_size                              = 4
      desired_size                          = 4
      ami_type                              = "AL2023_x86_64_STANDARD"
      # attach_cluster_primary_security_group = true
      instance_types                        = ["t3.small"]
      capacity_type                         = "ON_DEMAND"
      cloudinit_pre_nodeadm                 = []

      tags = {
        "k8s.io/cluster-autoscaler/enabled"          = "true"
        "k8s.io/cluster-autoscaler/${local.name}"     = "owned"
      }
    }
  }

  tags = local.tags
}

resource "kubernetes_namespace" "staging" {
  metadata { name = "staging" }
  depends_on = [module.eks]
}

resource "kubernetes_namespace" "production" {
  metadata { name = "production" }
  depends_on = [module.eks]
}

# auto scalar IRSA module
module "cluster_autoscaler_irsa" {
  source  = "terraform-aws-modules/iam/aws//modules/iam-role-for-service-accounts-eks"
  version = "~> 5.0"

  role_name                        = "cluster-autoscaler-${local.name}"
  attach_cluster_autoscaler_policy = true
  cluster_autoscaler_cluster_names = [module.eks.cluster_name]

  oidc_providers = {
    main = {
      provider_arn               = module.eks.oidc_provider_arn
      namespace_service_accounts = ["kube-system:cluster-autoscaler-aws-cluster-autoscaler"]
    }
  }
}

# cloud watch
# resource "aws_eks_addon" "cloudwatch_observability" {
#   cluster_name                = module.eks.cluster_name
#   addon_name                  = "amazon-cloudwatch-observability"
#   resolve_conflicts_on_create = "OVERWRITE"
#   resolve_conflicts_on_update = "OVERWRITE"

#   depends_on = [module.eks]
# }

# alb
resource "helm_release" "alb_controller" {
  name       = "aws-load-balancer-controller"
  repository = "https://aws.github.io/eks-charts"
  chart      = "aws-load-balancer-controller"
  namespace  = "kube-system"
  version    = "1.11.0"

  set = [
    {
      name  = "clusterName"
      value = local.name
    },
    {
      name  = "serviceAccount.create"
      value = "true"
    },
    {
      name  = "serviceAccount.name"
      value = "aws-load-balancer-controller"
    },
    {
      name  = "serviceAccount.annotations.eks\\.amazonaws\\.com/role-arn"
      value = module.alb_controller_irsa.iam_role_arn
    },
    {  
      name  = "vpcId"
      value = module.vpc.vpc_id
    }
  ]

  depends_on = [module.eks]
}


# prometheus
resource "helm_release" "prometheus" {
  name             = "kube-prometheus-stack"
  repository       = "https://prometheus-community.github.io/helm-charts"
  chart            = "kube-prometheus-stack"
  namespace        = "monitoring"
  create_namespace = true
  version          = "69.3.0"

  set = [
    {
      name  = "grafana.enabled"
      value = "true"
    },
    {
      name  = "grafana.adminPassword"
      value = "admin123"
    },
    {
      name  = "prometheus.prometheusSpec.retention"
      value = "3d"
    }
  ]

  depends_on = [module.eks]
}

# install auto scalar 
resource "helm_release" "cluster_autoscaler" {
  name       = "cluster-autoscaler"
  repository = "https://kubernetes.github.io/autoscaler"
  chart      = "cluster-autoscaler"
  namespace  = "kube-system"

  set = [
    {
      name  = "autoDiscovery.clusterName"
      value = local.name
    },
    {
      name  = "awsRegion"
      value = local.region
    },
    {
      name  = "rbac.serviceAccount.annotations.eks\\.amazonaws\\.com/role-arn"
      value = module.cluster_autoscaler_irsa.iam_role_arn
    }
  ]

  depends_on = [module.eks]
}

# cognito
# Cognito User Pool
# resource "aws_cognito_user_pool" "main" {
#   name = "${local.name}-user-pool"

#   password_policy {
#     minimum_length    = 8
#     require_lowercase = true
#     require_numbers   = true
#     require_symbols   = false
#     require_uppercase = true
#   }

#   auto_verified_attributes = ["email"]

#   tags = local.tags
# }

# Cognito User Pool Domain
# resource "aws_cognito_user_pool_domain" "main" {
#   domain       = "crud-master-auth"
#   user_pool_id = aws_cognito_user_pool.main.id
# }

# Cognito User Pool Client
# resource "aws_cognito_user_pool_client" "main" {
#   name         = "${local.name}-client"
#   user_pool_id = aws_cognito_user_pool.main.id

#   generate_secret                      = false
#   allowed_oauth_flows                  = ["implicit"]
#   allowed_oauth_scopes                 = ["email", "openid", "profile"]
#   allowed_oauth_flows_user_pool_client = true
#   callback_urls                        = ["http://localhost"]
#   supported_identity_providers         = ["COGNITO"]

#   explicit_auth_flows = [
#     "ALLOW_USER_PASSWORD_AUTH",
#     "ALLOW_REFRESH_TOKEN_AUTH"
#   ]
# }

