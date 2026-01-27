---
description: how to deploy the application' to AWS EC2
---

# 🚀 AWS Production Deployment (HTTPS)

Follow these steps to launch **https://shopsalespredictor.duckdns.org** on your AWS EC2.

### 1. **DNS Mapping (CRITICAL)**
Before connecting to the server:
- Log in to your **DuckDNS** account.
- Point `shopsalespredictor` to your **EC2 Public IP address**.
- Wait 60 seconds for the DNS to propagate.

### 2. **EC2 Instance Preparation**
- Launch an EC2 instance (Ubuntu 22.04 LTS).
- In the **Security Group**, open these ports:
  - **Port 80** (HTTP)
  - **Port 443** (HTTPS)
  - **Port 22** (SSH)

### 3. **Terminal Connection**
```bash
ssh -i your-key.pem ubuntu@your-ec2-public-ip
git clone <your-repo-url>
cd <repo-folder>
```

### 4. **Environment Secrets**
```bash
nano .env
# Add your DATABASE_URL and SECRET_KEY
```

### 5. **One-Command Cloud Launch**
Run the production script. It will install **Nginx**, **Gunicorn**, and **SSL/HTTPS**:
```bash
chmod +x scripts/deploy_setup.sh
# // turbo
./scripts/deploy_setup.sh
```

### 6. **Verification**
The platform is now fully managed by the system.
- Check Status: `sudo systemctl status apex`
- View Logs: `sudo journalctl -u apex -f`

**Your engine is now live and secure at https://shopsalespredictor.duckdns.org** 🔒📡📈
