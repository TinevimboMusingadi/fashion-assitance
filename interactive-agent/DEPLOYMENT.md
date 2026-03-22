# Interactive Agent: GCP VM Deployment (Phase 3 & 4)

Deploy the Interactive Agent backend on a GCP Compute Engine VM so the Vercel Next.js app can connect via `wss://agent.yourdomain.com/ws`.

## Quick deploy (summary)

1. **Backend env:** Set `GEMINI_API_KEY` (and optionally `FIREBASE_SERVICE_ACCOUNT_KEY`) in `.env` or GCP Secret Manager.
2. **Run the backend:** Either `python run_server.py` (local/VM) or `docker run ... --env-file .env ...` (see “Run with Docker” in [README.md](README.md)).
3. **Point the frontend:** In the Vercel project, set `NEXT_PUBLIC_INTERACTIVE_AGENT_WS` to your backend WebSocket URL (e.g. `wss://agent.yourdomain.com/ws` for production, or `ws://localhost:8000/ws` for local).
4. **Redeploy** the Next.js app so it uses the new WebSocket URL.

Detailed steps for GCP VM (create VM, Docker, reverse proxy, TLS) are below.

---

## Prerequisites

- Google Cloud account and `gcloud` CLI installed and logged in.
- A domain (e.g. `agent.yourdomain.com`) that you can point to the VM’s external IP (for TLS with Let’s Encrypt).

---

## Phase 3: GCP VM and TLS

### 1. GCP project and Compute Engine API

```bash
# Set your project
export PROJECT_ID=your-gcp-project-id
gcloud config set project $PROJECT_ID

# Enable Compute Engine API
gcloud services enable compute.googleapis.com
```

### 2. Create the VM

```bash
# Pick region, e.g. us-central1
export REGION=us-central1

gcloud compute instances create interactive-agent-vm \
  --project=$PROJECT_ID \
  --zone=${REGION}-a \
  --machine-type=e2-small \
  --image-family=ubuntu-2204-lts \
  --image-project=ubuntu-os-cloud \
  --boot-disk-size=20GB \
  --boot-disk-type=pd-standard \
  --tags=http-server,https-server

# Note the external IP
gcloud compute instances describe interactive-agent-vm \
  --zone=${REGION}-a --format='get(networkInterfaces[0].accessConfigs[0].natIP)'
```

### 3. Firewall

- Default VPC often allows `http-server` and `https-server` (tcp:80, tcp:443). If not:

```bash
gcloud compute firewall-rules create allow-http-https \
  --allow tcp:80,tcp:443 \
  --source-ranges 0.0.0.0/0 \
  --target-tags http-server,https-server
```

- Restrict SSH (optional): restrict `tcp:22` to your IP or use IAP.

### 4. SSH and install Docker

```bash
gcloud compute ssh interactive-agent-vm --zone=${REGION}-a
```

On the VM:

```bash
sudo apt update
sudo apt install -y docker.io
sudo usermod -aG docker $USER
# Log out and back in (or new SSH session) for docker group to apply
```

Optional: install Docker Compose:

```bash
sudo apt install -y docker-compose-plugin
```

### 5. Deploy the backend

On the VM (after cloning the repo or copying the `interactive-agent/` folder):

```bash
cd interactive-agent   # or path where Dockerfile lives

# Create .env with secrets (see Phase 4 for Secret Manager option)
echo "GEMINI_API_KEY=your_key" > .env
# If using Firebase: append FIREBASE_SERVICE_ACCOUNT_KEY='{"type":"service_account",...}'

docker build -t interactive-agent .
docker run -d \
  --name interactive-agent \
  -p 8000:8000 \
  --restart unless-stopped \
  --env-file .env \
  -v $(pwd)/screenshots:/app/screenshots \
  -v $(pwd)/playwright-profile:/app/playwright-profile \
  interactive-agent
```

### 6. Reverse proxy and TLS

**Option A: Caddy (simplest, auto TLS)**

```bash
sudo apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update
sudo apt install -y caddy

# Configure (replace agent.yourdomain.com with your domain)
echo 'agent.yourdomain.com {
  reverse_proxy 127.0.0.1:8000
}' | sudo tee /etc/caddy/Caddyfile

sudo systemctl reload caddy
```

Ensure DNS: `agent.yourdomain.com` → VM external IP. Caddy will obtain a Let’s Encrypt certificate automatically.

**Option B: Nginx + certbot**

```bash
sudo apt install -y nginx certbot python3-certbot-nginx
# Configure Nginx to proxy / and /ws to 127.0.0.1:8000, then:
sudo certbot --nginx -d agent.yourdomain.com
```

Example Nginx server block:

```nginx
server {
    listen 80;
    server_name agent.yourdomain.com;
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 7. Vercel

In the Vercel project (Dripcheck):

- **Environment variable:** `NEXT_PUBLIC_INTERACTIVE_AGENT_WS` = `wss://agent.yourdomain.com/ws`
- Redeploy so the frontend uses the production WebSocket URL.

### 8. Verify

Open the production app → Dashboard → “Live agent” → Connect. Speak and confirm voice and tools work against the GCP backend.

---

## Phase 4: Hardening (optional)

### Health endpoint

- `GET /health` returns 200 and `{"status": "ok"}`. Optional: extend it to return `{ "gemini": "ok", "playwright": "ok" }` with quick checks (e.g. config present, Playwright not broken). Use this for load balancer or uptime checks.

### Secrets (GCP Secret Manager)

1. Create secrets:

```bash
# Create secrets (paste the actual values or use file)
echo -n "your_gemini_api_key" | gcloud secrets create GEMINI_API_KEY --data-file=-
# For Firebase key (single line JSON):
gcloud secrets create FIREBASE_SERVICE_ACCOUNT_KEY --data-file=path/to/service-account.json
```

2. Grant the VM’s service account access:

```bash
export SA_EMAIL=$(gcloud compute instances describe interactive-agent-vm \
  --zone=${REGION}-a --format='get(serviceAccounts[0].email)')
gcloud secrets add-iam-policy-binding GEMINI_API_KEY \
  --member="serviceAccount:${SA_EMAIL}" --role="roles/secretmanager.secretAccessor"
# Repeat for FIREBASE_SERVICE_ACCOUNT_KEY if used
```

3. On VM start, fetch and export (e.g. in a small bootstrap script or systemd unit):

```bash
export GEMINI_API_KEY=$(gcloud secrets versions access latest --secret=GEMINI_API_KEY)
# Then start Docker with these env vars
docker run -d ... -e GEMINI_API_KEY=$GEMINI_API_KEY ...
```

### Restart policy

- Already used above: `--restart unless-stopped` so the container restarts after VM reboot.

### Logging

- Python app logs to stdout; Docker captures it. For GCP:
  - Install the Cloud Logging agent on the VM to ingest container logs, or
  - Run with `docker run ... --log-driver=gcplogs ...` if available.
- Optional: create an alert if `GET /health` fails or WebSocket error rate spikes.

---

## Summary

| Step | Action |
|------|--------|
| 1 | Enable Compute Engine API |
| 2 | Create Ubuntu VM (e2-small), note external IP |
| 3 | Firewall: allow 80, 443; restrict 22 if desired |
| 4 | SSH → install Docker (and optional docker-compose) |
| 5 | Clone/copy repo, create .env, `docker build` and `docker run` with `--restart unless-stopped` |
| 6 | Install Caddy or Nginx; proxy to 127.0.0.1:8000; TLS (Caddy auto or certbot) |
| 7 | Set `NEXT_PUBLIC_INTERACTIVE_AGENT_WS=wss://agent.yourdomain.com/ws` on Vercel and redeploy |
| 8 | Verify from production app |

Phase 4: use `/health` for checks, Secret Manager for keys, keep `--restart unless-stopped`, and optionally send logs to Cloud Logging and add alerts.
