---
name: homedroid
description: >
  Android Home Server (sudiptacmd/homedroid): Turn a spare Android 8+ phone into
  a self-hosted home server without root or Termux. Supports Jellyfin (MediaCodec
  transcoding), Immich, Home Assistant, Vaultwarden, AdGuard Home, Syncthing,
  qBittorrent/Arr stack, Audiobookshelf, Minecraft (Paper), n8n, Caddy, local AI
  (llama.cpp), SSH/SFTP, Tailscale, Cloudflare Tunnel, and Battery guard.
argument-hint: "[setup|modules|ssh|remote|troubleshoot]"
license: GPL-3.0
---

# Homedroid: Turn an Old Android Phone into a Home Server

Homedroid (`sudiptacmd/homedroid`, GPL-3.0) turns a spare Android 8+ smartphone into a self-hosted home server with a single APK—no root access and no manual Termux setup required.

- **GitHub:** `https://github.com/sudiptacmd/homedroid`
- **Website & Guides:** `https://homedroid.seltiv.com/`

## Hardware & OS Requirements

- **OS:** Android 8+ (Android 10+ recommended for better storage/background behavior)
- **RAM Guidance:**
  - **3 GB:** File server (Caddy/filex), Jellyfin, qBittorrent, and small services
  - **4 GB+:** Full media automation stack (Prowlarr, Radarr, Sonarr, Jellyseerr)
  - **6 GB+:** Immich photo backup or local AI (`llama.cpp` 1.5B–3B models)
- **Storage:** Internal storage plus USB OTG drives and microSD cards

## Setup Checklist

1. Download the signed release APK from `https://github.com/sudiptacmd/homedroid/releases` (match device ABI, typically `arm64-v8a`).
2. Install the APK, open Homedroid, and tap **Start server**.
3. Open the web dashboard at `http://<phone-ip>:8800` using the generated password shown under **Dashboard login**.
4. **Prevent Android from killing the server:**
   - **Settings -> Battery settings -> Allow background activity** (unrestricted).
   - On Samsung devices, add Homedroid to **Never sleeping apps**.
   - Follow the in-app **Android 12+ process-limit** guidance (phantom process killer) if `proot` / Alpine services exit unexpectedly.
5. **Protect the battery for 24/7 use:**
   - Keep the phone ventilated; never run a device with a damaged or swollen battery.
   - Enable a manufacturer charge limit (e.g., 80%) if available, or configure Homedroid's **Battery guard** with a smart plug.

## Key Services & Default Ports

| Service | Purpose | Default Port |
|---|---|---|
| Dashboard & Terminal | Vitals, module manager, files, web terminal | `8800` |
| SSH & SFTP | Public-key-only shell (`alpine` enters Alpine Linux), SFTP | `8022` |
| Caddy | Web hosting (`~/www`) | `8080` |
| Jellyfin | Media streaming with MediaCodec hardware transcoding | `8096` |
| Audiobookshelf | Audiobooks and podcasts | `13378` |
| Immich | Photo/video backup (ML disabled) | `2283` |
| Home Assistant | Home automation | `8123` |
| Vaultwarden | Self-hosted Bitwarden password manager | `8000` |
| AdGuard Home | Network-wide DNS ad blocking | UI `3000`, DNS `1053` |
| Syncthing | Peer-to-peer folder sync | UI `8384`, sync `22000` |
| qBittorrent / aria2 | Torrent downloads to shared Media folder | `8081` / `6800` |
| Prowlarr / Radarr / Sonarr / Jellyseerr | Automated media indexers & requests | `9696` / `7878` / `8989` / `5055` |
| Local AI (`llama.cpp`) | OpenAI-compatible `/v1` API & chat | `8090` |
| Minecraft (Paper) | Java Edition server (64-bit phones) | `25565` |
| n8n | Visual workflow automation | `5678` |

## Common Operations

### SSH & Alpine Linux
Add your public key (`~/.ssh/id_ed25519.pub`) in **Settings -> SSH public keys**:

```sh
ssh -p 8022 <phone-ip>                     # shell; run `alpine` to enter Alpine Linux
sftp -P 8022 <phone-ip>                    # transfer files; web root is ~/www
```

If a module install fails inside Alpine, run `PROOT_VERBOSE=2 alpine` over SSH to inspect PRoot startup errors.

### Remote Access (Behind CGNAT / No Port Forwarding)
- **Tailscale:** Enable the Tailscale module and follow its login link for private mesh access + HTTPS.
- **Cloudflare Tunnel:** Enable Cloudflare Tunnel and map a hostname to the target service's local port.
- Avoid exposing plain HTTP LAN ports (`8800`, etc.) directly to the public internet.
