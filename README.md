# DeployPilot

Standalone CI/CD, monitoring, and self-healing platform deploying **TaskFlow** (React frontend, FastAPI backend, PostgreSQL, Redis).

## Repository Structure
- pp/ — TaskFlow application (frontend + FastAPI backend)
- infra/ — Terraform / Ansible infrastructure definitions
- monitoring/ — Prometheus, Grafana, and Alertmanager configurations
- scripts/ — Backup, cleanup, self-healing, and reporting scripts
- dashboard/ — DeployPilot React dashboard + API service
- .github/workflows/ — GitHub Actions CI/CD workflows
- docs/ — Architecture diagram, screenshots, and demo assets
