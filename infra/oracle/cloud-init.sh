#!/bin/bash
# Paste into Oracle console → Create instance → Advanced → "Paste cloud-init script".
# Ubuntu 24.04 on VM.Standard.E2.1.Micro (amd64) or VM.Standard.A1.Flex (arm64). Installs Docker, opens 80/443, clones the app, starts it.
set -eux
apt-get update -qq && apt-get install -y -qq docker.io docker-compose-v2 git
systemctl enable --now docker
usermod -aG docker ubuntu
# Oracle Ubuntu images block everything except SSH in iptables: open web ports
iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
netfilter-persistent save || true
fallocate -l 4G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile && echo '/swapfile none swap sw 0 0' >> /etc/fstab
mkdir -p /opt/aphelion/data && chown -R ubuntu:ubuntu /opt/aphelion
sudo -u ubuntu git clone -q https://github.com/withaphelion-afk/Aphelion.git /opt/aphelion/app
touch /opt/aphelion/.env && chmod 600 /opt/aphelion/.env && chown ubuntu:ubuntu /opt/aphelion/.env
mkdir -p /opt/aphelion/app/infra/oracle; IP=$(curl -s https://ifconfig.me); RAM=$(awk '/MemTotal/{print int($2/1024)}' /proc/meminfo); APPMEM=$([ $RAM -lt 2000 ] && echo 1500m || echo 6g)
printf "SITE=%s.sslip.io\nAPP_MEM=%s\n" "${IP//./-}" "$APPMEM" > /opt/aphelion/app/infra/oracle/.env
echo "ready: secrets go in /opt/aphelion/.env, then the Deploy workflow starts the app" > /opt/aphelion/READY
