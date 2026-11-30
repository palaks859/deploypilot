# DeployPilot

Automated CI/CD, infrastructure provisioning, observability, self-healing scripts, and deployment control dashboard for **DocuMind**.

## Repository Structure
- /app — DocuMind application code, Dockerfiles, and docker-compose.yml
- /infra — Infrastructure as Code (Terraform / Ansible) for server & network setup
- /monitoring — Prometheus, Grafana, Alertmanager, and logging configs
- /scripts — Scheduled backups, cleanup, health watchers, and Telegram alerts
- /dashboard — DeployPilot React dashboard + lightweight API backend
- /docs — Architecture diagram, runbooks, and phase notes
