# Code-Keeper
This project demonstrate the implementation of a complete pipeline to scan and deploy a microservices-based application.
Overview:
- Setting up source control system locally usign Ansible and Gitlab for microservices source code & infrastructure applications. 
- Pipeline for Create, Update, Delete the infrastrucrue for staging and production.
- CI & CD pipelines for build, test, scan and deploying to staging and production envirenments. 
- Ensuring security and relibility are applied for applications.

## Project structure
| Folder              | Description |
| :---------------- | :------: |
| ./api-gateway ./billing-app ./billing-app | Projects files with Docker file and CI/CD pipeline |
| ./infrastructure/ansible/templates |   Terrafrom and projects template that will pushed to Gitlab with ansible |
| ./infrastructure/ansible/gitlab | Gitlab Docker compose (Gitlab instance/runner) with example .env |
| ./infrastructure/ansible/playbooks | Ansible playbook for Install/Deploy Gitlab locally and configure it |
| ./infrastructure/ansible/roles | Ansible roles for health, variables, projects, templates configuration |
