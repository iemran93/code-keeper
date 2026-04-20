# Code-Keeper

A complete CI/CD pipeline implementation for a microservices application deployed to AWS EKS, featuring self-hosted GitLab with automated provisioning and infrastructure as code.

## Overview

This project demonstrates a production-grade DevOps workflow built around three microservices:

- **API Gateway** — Entry point routing requests to downstream services
- **Inventory Service** — Movie catalog CRUD operations backed by PostgreSQL
- **Billing Service** — Order processing via RabbitMQ message queue

The entire stack runs on AWS EKS with dedicated staging and production environments, fully automated through GitLab CI/CD pipelines.

## Architecture

### Pipeline
![Pipeline](./assets/code-keeper.png)

### Repositories

Four independent GitLab repositories, each with its own pipeline:

| Repository | Purpose |
|------------|---------|
| `infrastructure` | Terraform configuration for AWS resources |
| `api-gateway` | API Gateway microservice |
| `inventory-app` | Inventory microservice |
| `billing-app` | Billing microservice |

## Prerequisites

Before starting, ensure you have installed:

- Docker and Docker Compose (Can be done with ansible "Install-Docker" play)
- Ansible
- Terraform v1.11+
- AWS CLI (configured with appropriate credentials)
- kubectl
- Python 3.13+
- Git

## Setup

### 1. Deploy GitLab via Ansible

Ansible provisions Docker, deploys the GitLab and Runner containers, and configures the instance.

```bash
cd infrastructure/ansible

# install Docker on target machine
ansible-playbook -i inventory/hosts.yml playbooks/install-docker.yml --ask-become-pass

# deploy GitLab and Runner containers
ansible-playbook -i inventory/hosts.yml playbooks/deploy-gitlab.yml --ask-become-pass

# configure GitLab (create projects, CI/CD variables, register runner)
ansible-playbook -i inventory/hosts.yml playbooks/configure-gitlab.yml --ask-vault-pass
```

Access GitLab at `http://localhost` with the root credentials defined in your `.env` file.

If signing in with root not working use these command to reset:
```bash
docker exec -it gitlab-instance gitlab-rails runner "u = User.find_by(username: 'root'); u.password = <strong-password>; u.password_confirmation = <strong-password>; u.save!; puts u.errors.full_messages"

```

### 2. Bootstrap Infrastructure

The first infrastructure provisioning must happen manually since GitLab cannot yet manage its own infrastructure (chicken-and-egg).

```bash
cd infrastructure/ansible/templates/terraform
terraform init
terraform apply
```

This provisions:
- VPC with public, private, and intra subnets across two availability zones
- EKS cluster with managed node groups
- ALB for ingress
- ECR repositories for container images
- IAM roles (IRSA for pods)

Repeat for `inventory-app`, `billing-app`, and `infrastructure`. From this point on, all infrastructure changes flow through the pipeline.

## CI/CD Pipelines

### Application Pipeline (per microservice)

```
┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────────────┐
│  build  │──▶│  test   │──▶│  scan   │──▶│ containerization│
└─────────┘   └─────────┘   └─────────┘   └─────────────────┘
                                                   │
                                                   ▼
┌────────────────┐   ┌──────────┐   ┌──────────────────┐
│ deploy-staging │──▶│ approval │──▶│ deploy-production│
└────────────────┘   └──────────┘   └──────────────────┘
```

| Stage | Purpose |
|-------|---------|
| `build` | Install dependencies via `make setup` |
| `test` | Run `pytest` test suite |
| `scan` | SonarCloud static analysis |
| `containerization` | Build and push Docker image to registry with commit SHA tag |
| `deploy-staging` | `kubectl set image` on staging namespace |
| `approval` | Manual gate requiring stakeholder approval |
| `deploy-production` | `kubectl set image` on production namespace |

### Infrastructure Pipeline

```
init → validate → plan → apply-staging → approval → apply-production
```

## Security

This project follows these security practices:

- **Protected branches only** — pipelines trigger only on `main` via `only: - main`
- **Secrets in GitLab CI/CD variables** — AWS credentials, Docker Hub tokens, and SonarCloud tokens are masked variables, never committed to code
- **Ansible Vault** — sensitive variables in `group_vars/vault.yml` are encrypted at rest
- **IRSA for pods** — Kubernetes pods authenticate to AWS via IAM Roles for Service Accounts instead of static credentials
- **Least privilege IAM** — runner IAM role has only the permissions needed for deployment
- **Commit SHA image tagging** — never deploy with `:latest`; every deployment is traceable to a specific commit

## Required GitLab CI/CD Variables

Set via Ansible in `configure-gitlab.yml` or manually per project:

| Variable | Scope | Purpose |
|----------|-------|---------|
| `AWS_ACCESS_KEY_ID` | All app repos | Authenticate to AWS |
| `AWS_SECRET_ACCESS_KEY` | All app repos | Authenticate to AWS |
| `AWS_REGION` | All app repos | AWS region |
| `EKS_CLUSTER_STAGING` | All app repos | Staging cluster name |
| `EKS_CLUSTER_PROD` | All app repos | Production cluster name |
| `REGISTRY_USER` | All app repos | Docker Hub username |
| `REGISTRY_PASS` | All app repos | Docker Hub password (masked) |
| `SONAR_TOKEN` | All app repos | SonarCloud authentication (masked) |

## Code Example: Application `.gitlab-ci.yml`

```yaml
stages:
  - build
  - test
  - scan
  - containerization
  - deploy-staging
  - approval
  - deploy-production

build:
  stage: build
  image: python:3.13-slim
  before_script:
    - apt-get update && apt-get install -y make
  script:
    - make setup

test:
  stage: test
  image: python:3.13-slim
  script:
    - make test

scan:
  stage: scan
  image: sonarsource/sonar-scanner-cli
  script:
    - sonar-scanner -Dsonar.login=$SONAR_TOKEN
  only: [main]

containerization:
  stage: containerization
  image: docker:29.4.0
  services:
    - docker:29.4.0-dind
  variables:
    IMAGE_NAME: $REGISTRY_USER/api-gateway
    DOCKER_TLS_CERTDIR: "/certs"
  before_script:
    - docker login -u $REGISTRY_USER -p $REGISTRY_PASS
  script:
    - docker build -t $IMAGE_NAME:$CI_COMMIT_SHA .
    - docker push $IMAGE_NAME:$CI_COMMIT_SHA

deploy-staging:
  stage: deploy-staging
  image: amazon/aws-cli
  before_script:
    - curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
    - chmod +x kubectl && mv kubectl /usr/local/bin/
    - aws eks update-kubeconfig --region $AWS_REGION --name $EKS_CLUSTER_STAGING
  script:
    - kubectl set image deployment/api-gateway api-gateway=$REGISTRY_USER/api-gateway:$CI_COMMIT_SHA -n staging
    - kubectl rollout status deployment/api-gateway -n staging
  only: [main]

approval:
  stage: approval
  when: manual
  script:
    - echo "Approved for production"

deploy-production:
  stage: deploy-production
  image: amazon/aws-cli
  before_script:
    - curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
    - chmod +x kubectl && mv kubectl /usr/local/bin/
    - aws eks update-kubeconfig --region $AWS_REGION --name $EKS_CLUSTER_PROD
  script:
    - kubectl set image deployment/api-gateway api-gateway=$REGISTRY_USER/api-gateway:$CI_COMMIT_SHA -n production
    - kubectl rollout status deployment/api-gateway -n production
  needs: [approval]
  when: on_success
```

## Known Issues & Troubleshooting

### GitLab 422 on Login

If the root user is missing a namespace or organization, login returns 422. Fix via Rails console:

```bash
docker exec -it gitlab-instance gitlab-rails console
```

```ruby
user = User.find_by(username: 'root')
org = Organizations::Organization.first || Organizations::Organization.create!(name: 'Default', path: 'default')
namespace = Namespaces::UserNamespace.create!(owner: user, path: user.username, name: user.username, organization: org)
user.namespace = namespace
user.password = 'YourPassword'
user.password_confirmation = 'YourPassword'
user.save!
```

### PostgreSQL Permission Denied in GitLab Container

Caused by using named Docker volumes. Use local bind mounts instead:

```yaml
volumes:
  - /srv/gitlab/config:/etc/gitlab
  - /srv/gitlab/logs:/var/log/gitlab
  - /srv/gitlab/data:/var/opt/gitlab
```

### Runner Not Picking Up Jobs

Verify runner is registered and set to run untagged jobs:

```bash
docker exec -it gitlab_runner gitlab-runner list
```

## Teardown

```bash
# stop GitLab
docker compose -f gitlab/docker-compose.yml down -v

# destroy AWS infrastructure
cd infrastructure/terraform
terraform destroy

# clean up GitLab data
sudo rm -rf /srv/gitlab
```

## Future Improvements

- Migrate PostgreSQL workloads from in-cluster StatefulSets to Amazon RDS
- Replace in-cluster RabbitMQ with Amazon MQ
- Add infrastructure security scanning via `tfsec`
- Integrate `infracost` for pipeline cost estimation
- Add automated rollback on deployment failure
- HTTPS ingress via AWS ACM and a custom domain

## Screenshots/Implementations
- Check ./assets folder for screentshots of gitlab, aws, sonar implementations.


