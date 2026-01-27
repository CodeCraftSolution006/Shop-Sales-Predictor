#!/bin/bash

# APEX ANALYTICS - AWS EC2 PRODUCTION DEPLOYMENT (HTTPS)
# Domain: shopsalespredictor.duckdns.org

echo "🚀 Initializing Production Environment for shopsalespredictor.duckdns.org..."

# 1. System Updates & Core Dependencies
sudo apt-get update
sudo apt-get install -y python3-pip python3-dev libpq-dev git nginx certbot python3-certbot-nginx

# 2. Dependency Ingestion
echo "📦 Installing Intelligence Engine Dependencies..."
pip3 install -r requirements.txt

# 3. Nginx Strategy (HTTP First)
echo "🌐 Configuring Reverse Proxy (HTTP)..."
sudo tee /etc/nginx/sites-available/apex_analytics <<EOF
server {
    listen 80;
    server_name shopsalespredictor.duckdns.org;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF

sudo ln -s /etc/nginx/sites-available/apex_analytics /etc/nginx/sites-enabled
sudo rm /etc/nginx/sites-enabled/default
sudo systemctl restart nginx

# 4. Systemd Persistent Loop
echo "⚙️ Creating Persistent Gunicorn Service..."
sudo tee /etc/systemd/system/apex.service <<EOF
[Unit]
Description=Gunicorn production instance for Apex Analytics
After=network.target

[Service]
User=\$USER
Group=www-data
WorkingDirectory=\$PWD
ExecStart=gunicorn --workers 3 --bind 127.0.0.1:8000 --access-logfile - app:app

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl start apex
sudo systemctl enable apex

# 5. SSL / HTTPS Activation
echo "🔐 Requesting SSL Certificate (HTTPS)..."
echo "NOTE: Ensure your DuckDNS is pointing to this EC2 IP before continuing."
# This will try to automatically fetch and install the SSL cert
sudo certbot --nginx -d shopsalespredictor.duckdns.org --non-interactive --agree-tos -m sultan-demo@example.com --redirect

echo "✅ Deployment Successful! Platform is now LIVE at https://shopsalespredictor.duckdns.org"
