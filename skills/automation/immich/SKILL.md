---
name: immich
description: Self-hosted Google Photos alternative (immich-app/immich) running via Docker Compose on a mini PC, NAS, Raspberry Pi, or spare PC. Covers official Docker deployment, automatic phone backups, Tailscale remote access, and 3-2-1 backup strategies so your photo library is never a single point of failure.
---

# Immich — Self-Hosted Photo & Video Cloud

Deploy **Immich** (`immich.app` / `immich-app/immich`) on your own hardware to replace monthly cloud photo subscriptions with a private, fast, Google Photos–style library featuring automatic phone backups and local ML for face and object search.

## When to Use

- Setting up a private, zero-subscription photo and video server on a mini PC, NAS, Raspberry Pi, or spare PC.
- Consolidating scattered photos from phones, laptops, and old drives into one searchable timeline.
- Adding remote access (Tailscale) and automated 3-2-1 backups so your home server is never a single point of failure.

## Official Docker Compose Setup

```bash
mkdir ./immich-app && cd ./immich-app
wget -O docker-compose.yml https://github.com/immich-app/immich/releases/latest/download/docker-compose.yml
wget -O .env https://github.com/immich-app/immich/releases/latest/download/example.env
```

1. **Edit `.env` before starting:**
   - Set `UPLOAD_LOCATION` to your large storage path (e.g., an external SSD/HDD or NAS mount—avoid storing large libraries on a Raspberry Pi SD card).
   - Change `DB_PASSWORD` to a strong random password (alphanumeric).
2. **Start Immich:**
   ```bash
   docker compose up -d
   ```
3. **Open the web UI:** `http://<your-server-ip>:2283`, create the admin account, and install the **Immich** mobile app (iOS / Android) for automatic background backups.

## Remote Access (Outside Home Wi-Fi)

- **Easiest & safest:** Install **Tailscale** on your Immich host and your phone/laptop. Point the Immich mobile app to your host's Tailscale IP/MagicDNS (`http://<tailscale-host>:2283`) so backups and browsing work over mobile data or away Wi-Fi without opening router ports.

## Backup Strategy (Never Skip This)

Self-hosting means **you** are responsible for redundancy—one external drive is **not** a backup:
1. **Local mirror / copy:** Sync `UPLOAD_LOCATION` + database dumps (`pg_dumpall`) to a second drive or NAS using `rsync` or `restic`.
2. **Off-site encrypted copy (3-2-1 rule):** Back up encrypted snapshots to an off-site target (e.g., Backblaze B2, Hetzner Storage Box, or a second drive stored elsewhere) via `restic` or `rclone`.
