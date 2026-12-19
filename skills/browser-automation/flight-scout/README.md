# Flight Scout

A reusable AI agent skill for **multi-city & round-trip flight fare comparison** with strict anti-trap verification (no self-transfers, no hidden 0-bag fares, no unconfirmed OTA baggage).

## What It Does
1. **Pre-search Q&A:** Confirms max stops, single-ticket protection, outbound/return baggage requirements, flexible date window, and budget cap.
2. **3-Way Fare Matrix:** Compares `Origin ↔ Primary`, `Origin → Alt Hub + Primary → Origin` (Multi-city), and `Origin ↔ Alt Hub` in parallel.
3. **Booking-Page Verification:** Opens booking summaries to confirm actual free checked bags and compares airline-direct vs. OTA prices.

## Install

Copy this folder into your agent's skills directory:
- **Antigravity / Gemini CLI:** `~/.gemini/config/skills/flight-scout/`
- **Claude Code:** `~/.claude/skills/flight-scout/`
