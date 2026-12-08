---
name: rustdesk
description: >
  Open-Source Remote Desktop (rustdesk/rustdesk): Self-hosted TeamViewer /
  AnyDesk alternative written in Rust with E2EE and cross-platform clients
  (Windows, macOS, Linux, Android, iOS). Guides client setup, Docker
  self-hosting of hbbs/hbbr rendezvous and relay servers, firewall ports, and
  key-enforced security (-k _).
argument-hint: "[client|self-host|ports|security]"
license: AGPL-3.0
---

# RustDesk: Open-Source Remote Desktop

RustDesk (`rustdesk/rustdesk`, AGPL-3.0) is a fast, end-to-end encrypted remote desktop client and self-hosted server suite (`hbbs` + `hbbr`).

- **GitHub:** `https://github.com/rustdesk/rustdesk`
- **Docs:** `https://rustdesk.com/docs/en/`

## Quick Client Setup (No Server Needed)

1. Download the client for Windows, macOS, Linux, Android, or iOS from `https://github.com/rustdesk/rustdesk/releases`.
2. By default, clients use RustDesk's public rendezvous/relay servers out of the box.
3. For unattended access, set a permanent password in **Security -> Unlock security settings -> Set permanent password** (or enable 2FA).

## Self-Hosting (`hbbs` + `hbbr` via Docker)

Self-hosting avoids public relay congestion and keeps all signaling/fallback traffic under your control.

### 1. Required Firewall Ports
Open these ports on your VPS/host firewall (RustDesk uses raw TCP/UDP streams, not HTTP-only reverse proxies like Cloudflare Tunnel):
- **TCP:** `21115` (NAT type test), `21116` (TCP hole punching & ID registration), `21117` (Relay `hbbr`), `21118` / `21119` (optional WebSocket/web client)
- **UDP:** `21116` (ID registration & heartbeat)

### 2. Docker Compose (`compose.yml`)
Always pass `-k _` to enforce public-key authentication so unauthorized third parties cannot use your relay:

```yaml
services:
  hbbs:
    container_name: hbbs
    image: rustdesk/rustdesk-server:latest
    command: hbbs -r <YOUR_SERVER_IP_OR_DOMAIN>:21117 -k _
    volumes:
      - ./data:/root
    network_mode: host
    restart: unless-stopped

  hbbr:
    container_name: hbbr
    image: rustdesk/rustdesk-server:latest
    command: hbbr -k _
    volumes:
      - ./data:/root
    network_mode: host
    restart: unless-stopped
```

### 3. Configure Clients
1. Read the generated public key from `./data/id_ed25519.pub`.
2. In each RustDesk client, open **Settings -> Network -> Unlock network settings**:
   - **ID Server:** `<YOUR_SERVER_IP_OR_DOMAIN>`
   - **Relay Server:** `<YOUR_SERVER_IP_OR_DOMAIN>` (optional if `hbbs -r` is set)
   - **Key:** contents of `id_ed25519.pub`

### LAN / Tailscale Tip
If you only need remote access within your Tailnet or LAN, point **ID Server** directly to the host's Tailscale/LAN IP—no public port forwarding required.
