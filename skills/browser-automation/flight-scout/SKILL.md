---
name: flight-scout
description: Search and compare live flight fares across Round-trip, Multi-city (open-jaw), and Alternate-hub options with strict Q&A constraints, single-ticket protection, and booking-page baggage verification.
---

# Flight Scout

Find the cheapest **real** flight itineraries without falling for self-transfer, hidden-baggage, or brutal-layover traps. Works with any browser automation tool (`browser` subagent, `playwright-cli`, `playwright-mcp`) on Google Flights by default (free, zero API keys), with optional scheduled alerts.

## 1. Lock Constraints First (Quick Q&A)

Before running any search, ask the user (or confirm from context) these 6 constraints:
1. **Route & Flexibility:** Primary origin/destination + any acceptable alternate **origin** or **destination** hubs (e.g., depart `BER` vs. `FRA`/`MUC`, or fly into `BLR` and return from `COK`, or compare `COK` vs. `TRV`).
2. **Date Window:** Exact dates or flexible window + trip duration range.
3. **Max Stops:** `1 stop max` (recommended) vs. `any`.
4. **Ticket Protection:** `Single ticket only` (recommended — protected connections) vs. `self-transfer OK`.
5. **Luggage & Budget Cap:** Outbound vs. return bag needs (e.g., `cabin only outbound, 23–30 kg checked bag on return`) and hard price ceiling.
6. **Currency & Market Region:** Preferred display currency and point-of-sale country (e.g., `EUR / Germany` vs. `INR / India`), since fares and available OTAs vary by region.

## 2. Run a 3-Way Fare Matrix

When an alternate **destination or origin** hub is viable, search and compare **three categories** in parallel:
1. **Category 1 — Round-trip (`Origin ↔ Primary`):** Direct-to-destination convenience.
2. **Category 2 — Multi-city / Open-jaw (`Origin → Alt Hub` + `Primary → Origin`):** Often the same price as a round-trip while eliminating one domestic leg.
3. **Category 3 — Round-trip via Alt Hub (`Alt Origin ↔ Primary` or `Origin ↔ Alt Dest`):** Useful as a baseline, but always factor in the extra train/domestic positioning cost and time.

Start with the Google Flights **date grid / calendar picker** (using the locked currency/region) to spot the cheapest days in the window before drilling into individual itineraries.

## 3. Anti-Trap Verification (Mandatory)

Never report a headline "cheapest" price without verifying all four checks:
- **No hidden self-transfers:** Filter out *"Separate tickets booked together"* unless the user explicitly allowed self-transfers.
- **Verify checked bags on the Booking page:** Google Flights' Bags filter in many regions only filters *carry-on* bags. Open the booking summary page for each candidate and confirm **`1st checked bag free`** (or `2 free checked bags`). Reject `0 checked bags`, `"no overhead bin access"`, and **unconfirmed** OTA bag feeds when the user requires confirmed luggage.
- **Show Direct vs. OTA:** List both the airline-direct price and cheapest reputable OTA price.
- **Flag brutal layovers:** Call out layovers over ~8 hours even when technically "1 stop", and note faster-layover alternatives if they are close in price.

## 3.5 Finalist Cross-Check (Multi-Site & Preferred Airlines)

Use **Google Flights** for fast discovery first — do **not** scrape 5 sites upfront (slower and triggers bot checks/CAPTCHAs). Once you have the **top 2–3 finalists**, cross-check them directly:
- **Airline direct site (always recommended):** Confirm exact checked-bag allowance, **fare tiers** (e.g., compare *Economy Lite + paid bag* vs. *Economy Standard* with bag included — Lite often ends up more expensive), seat rules, and **student / youth promos** that aggregators often miss (especially on preferred carriers like **Qatar Airways**, **Etihad**, and **Air India** on Europe ↔ India routes).
- **1 optional meta-search fallback (Skyscanner / Momondo / ITA Matrix):** Check *only* when a low-cost carrier is missing from Google Flights or the user explicitly asks to compare OTAs. Stop immediately if a site presents a CAPTCHA or bot challenge (never bypass it).

## 4. Output Format

Present **up to 6 qualifying options per category** (dropping anything over budget or failing baggage/stop/ticket rules), each with:
- Dates & trip length
- Airline(s) + **Direct vs. OTA price**
- Exact outbound & return times, total duration, and layover city/duration
- Confirmed baggage allowance

End with a concise **Bottom-Line Pick** explaining which category wins on total cost, luggage, and travel time.

## 5. Optional Price Alerts

If the user wants recurring monitoring instead of a one-off search:
- **Google Flights Built-in Tracker (Simplest, Free):** For fixed dates/routes, toggle **"Track prices"** directly on Google Flights to get automatic email alerts with zero setup.
- **Native Scheduler (Custom Criteria, Free):** When tracking flexible windows, checked-bag rules, or hard caps, pair with `automation` / `schedule` + browser checks and notify via `gmail` or Telegram only when a qualifying itinerary drops below the budget cap.
- **Apify Fallback:** Only if the user explicitly wants API-based bulk calendar scraping via the `apify` skill (note that `calendarOnly` scrapers cannot filter 1-stop, single-ticket, or checked-bag rules).
