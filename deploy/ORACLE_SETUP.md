# Oracle Cloud Setup — Skills4Future Backend VM

Provision the Always-Free ARM VM that hosts the backend stack. Frontend is on Netlify.

## 1. Create the VM (one-time, Oracle Console)
- **Shape:** VM.Standard.A1.Flex (Ampere ARM) — **4 OCPU / 24 GB RAM** (Always Free).
- **Image:** Canonical **Ubuntu 24.04 LTS (aarch64)**.
- **Boot volume:** 100–200 GB (Always Free allows up to 200 GB total block storage).
- **SSH keys:** upload your public key (no password login).
- **VCN:** allow a public IP.

## 2. Network / firewall (MANDATORY — this is the real exposure control)
The compose files publish container ports on the host; Compose *appends* port mappings, so exposure is
controlled at the firewall, not the compose file. Lock it down at **both** layers:

**a) Oracle VCN Security List / NSG — Ingress rules (allow only):**
| Port | Proto | Source | Purpose |
|---|---|---|---|
| 22 | TCP | your IP/CIDR only | SSH |
| 80 | TCP | 0.0.0.0/0 | HTTP (Caddy → redirects to 443) |
| 443 | TCP | 0.0.0.0/0 | HTTPS (Caddy → API) |

**Do NOT** open 8000 / 5432 / 6379 / 11434 to the internet.

**b) Host `ufw` (defense in depth):**
```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```
> Oracle Ubuntu images also ship iptables rules; ufw manages them. Ensure ufw is active after reboot.

## 3. Base packages + Docker (ARM native)
```bash
sudo apt-get update && sudo apt-get -y upgrade
# Docker Engine + Compose plugin (official convenience script installs arm64 builds)
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker "$USER"   # log out/in so 'docker' works without sudo
docker --version && docker compose version
sudo timedatectl set-timezone UTC
```

## 4. Get the code + secrets
```bash
git clone https://github.com/YashMmodi-7504/skills4future.git
cd skills4future
cp deploy/.env.production.example server/.env
# Edit server/.env — set REAL values:
#   S4F_DB_PASSWORD=<strong random>
#   S4F_SECURITY_JWT_SECRET=<64+ random chars>
#   GROK_API_KEY=<your Groq Cloud key>       (GROK_BASE_URL=https://api.groq.com/openai/v1)
#   S4F_SECURITY_CORS_ALLOW_ORIGINS=["https://<your-netlify-site>.netlify.app"]
# Keep the compose Ollama embedding override (bge-m3 / 1024) — do not switch to gemini.
nano server/.env
```
Generate strong secrets: `openssl rand -hex 32` (JWT), `openssl rand -base64 24` (DB password).

## 5. First deploy (builds images, pulls bge-m3, migrates, bootstraps KB)
```bash
./deploy/production-deploy.sh --bootstrap
```
This pulls the ~1.2 GB bge-m3 model into a persistent volume (first run is the slow one), runs migrations,
embeds the committed knowledge base, and starts the backend. Re-runs without `--bootstrap` are fast.

## 6. Seed the demo/admin users (one-time)
```bash
docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml \
  --profile app run --rm --entrypoint python migrate scripts/init_seed.py
# creates admin/trainer/student local accounts (rotate passwords for production)
```

## 7. TLS reverse proxy (Caddy — automatic Let's Encrypt)
```bash
sudo apt-get -y install caddy
sudo tee /etc/caddy/Caddyfile >/dev/null <<'EOF'
api.yourdomain.com {
    encode gzip
    reverse_proxy 127.0.0.1:8000
}
EOF
sudo systemctl restart caddy
```
Point DNS `A` record `api.yourdomain.com` → the VM public IP. Caddy fetches a certificate automatically.

## 8. Connect the frontend (Netlify)
In Netlify → Site settings → Environment:
- `NEXT_PUBLIC_API_BASE_URL = https://api.yourdomain.com/api/v1`
- `NEXT_PUBLIC_ENVIRONMENT = production`
Redeploy the Netlify site. Ensure the backend `S4F_SECURITY_CORS_ALLOW_ORIGINS` includes the Netlify origin.

## 9. Verify
```bash
ADMIN_EMAIL=admin@skills4future.local ADMIN_PASSWORD=... ./deploy/health-check.sh
curl -s https://api.yourdomain.com/api/v1/health   # -> {"status":"ok"...}
```

## ARM compatibility (verified)
All images are multi-arch (arm64): `pgvector/pgvector:pg16`, `redis:7-alpine`, `ollama/ollama:latest`,
`python:3.12-slim`, `node:20-slim`. Python wheels used (`psycopg[binary]`, `pgvector`, `pydantic`,
`httpx`, `pypdf`…) all ship arm64 builds — no source compilation. Ollama runs bge-m3 on ARM CPU (no GPU).
