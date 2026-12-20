# Flight Scout

A reusable AI agent skill for **multi-city & round-trip flight fare comparison** with strict anti-trap verification (no self-transfers, no hidden 0-bag fares, no unconfirmed OTA baggage).

## What It Does
1. **Pre-search Q&A:** Confirms route flexibility (including alternate origin/destination hubs), flexible date window, max stops, single-ticket protection, outbound/return baggage, budget cap, and **currency/market region**.
2. **3-Way Fare Matrix:** Compares `Origin ↔ Primary`, `Origin → Alt Hub + Primary → Origin` (Multi-city), and `Alt Hub` baselines in parallel.
3. **Booking-Page & Fare-Tier Verification:** Opens booking summaries to confirm actual free checked bags, compares *Lite + paid bag* vs. *Standard*, checks direct vs. OTA prices, and flags student/youth promos.

## Install

### Quick Paste (Antigravity / Claude Code)
Paste this prompt into your AI agent:
```text
Install the flight-scout skill from https://github.com/AmanJozf/agent-arsenal/tree/main/skills/browser-automation/flight-scout into my skills folder.
```

### Manual
Copy this folder into your agent's skills directory:
- **Antigravity / Gemini CLI:** `~/.gemini/config/skills/flight-scout/`
- **Claude Code:** `~/.claude/skills/flight-scout/`
