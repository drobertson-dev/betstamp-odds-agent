# GitHub Actions VM Deploy

This repo deploys to a Linux VM with `.github/workflows/deploy.yml`.

The workflow runs on every push to `master` and can also be started manually from
the GitHub Actions tab. It packages the repository from the GitHub runner,
uploads it to the VM over SSH, writes the production `.env` from GitHub
secrets, and runs:

```bash
docker compose up -d --build --remove-orphans
```

## VM Requirements

- Docker Engine and the Docker Compose plugin are installed.
- Ports `80` and `443` are open in the cloud firewall.
- The SSH user can run Docker without `sudo`.
- DNS points `APP_DOMAIN` to the VM public IP if HTTPS is desired.

For the default Ubuntu image, the SSH user is usually `ubuntu`.

## Required GitHub Secrets

Add these in:

`Settings` -> `Secrets and variables` -> `Actions` -> `Secrets`

```text
VM_HOST=your VM public IP or hostname
VM_USER=ubuntu
VM_SSH_KEY=private SSH key that can log into the VM
APP_DOMAIN=https://your-domain.com
DEMO_PASSWORD=your demo login password
POSTGRES_PASSWORD=long random database password
```

Set at least one model provider key:

```text
ANTHROPIC_API_KEY=...
OPENAI_API_KEY=...
```

Optional:

```text
ACME_EMAIL=you@example.com
```

## Optional GitHub Variables

Add these in:

`Settings` -> `Secrets and variables` -> `Actions` -> `Variables`

```text
DEPLOY_PATH=/home/ubuntu/betstamp-odds-agent
VM_SSH_PORT=22
DEFAULT_AGENT_MODEL=anthropic:claude-opus-4-6
```

If omitted, the workflow uses those defaults.

## First Deploy

After the secrets are set, push to `master` or run the workflow manually:

`Actions` -> `Deploy to VM` -> `Run workflow`

The first deploy will take longer because Docker builds both app images.
