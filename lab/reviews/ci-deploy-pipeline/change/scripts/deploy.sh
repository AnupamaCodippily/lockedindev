#!/usr/bin/env bash
set -euxo pipefail
env | sort

ssh deploy@prod.example.com "docker compose -f docker-compose.prod.yml pull && docker compose -f docker-compose.prod.yml up -d"
ssh deploy@prod.example.com "docker compose -f docker-compose.prod.yml exec -T api python manage.py migrate"

sleep 5
curl -s https://api.example.com/health
echo "deploy OK"
