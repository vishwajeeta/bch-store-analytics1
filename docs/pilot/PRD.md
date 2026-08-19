> ## ⚠️ SUPERSEDED — 11 Aug 2026
>
> The canonical product spec is now [`PRD-v1.md`](PRD-v1.md) (`BCH-SA-PRD-001`).
> Keep this file for history; do not build from it. Four of its statements are now known to be wrong
> or contradicted — see [`SPEC_RECONCILIATION.md`](SPEC_RECONCILIATION.md):
>
> - §8 "existing door cam can be re-angled top-down (owner confirmed)" — **no channel sees a door**
>   ([`EXISTING_SYSTEM_AUDIT.md`](EXISTING_SYSTEM_AUDIT.md) §4.1)
> - §4 accuracy "≥ 90 %" — that is now the *prototype* gate; the pilot gate is **±5 %**
> - §7 fallback counter `iDS-2CD6810F/C` — PRD-v1 §20 cites `DS-2CD6825G0/C` and `-IS(B)`
> - §9 "1 week green → clone to stores 2–4" — replaced by 7-day shadow + 6-week pilot

# PRD — BCH Store Analytics Pilot
Owner: Syed Ibrahim · Status: **Superseded** · Store: Bharath Cycle Hub, Yelahanka (1 main door)

## 1. Objective
Know, per store per day: **how many people entered, how many left without buying, and conversion %** — automatically, cheaply, with data we own — then clone to all stores. Later: verify staff productivity against time worked.

## 2. Problem
Today we have cameras but zero counting. We don't know real footfall, walkouts, or true conversion. Decisions on staffing, offers, layout are blind. Paid people-counter hardware (₹45k+) and SaaS (per-store monthly) don't scale to 2,000 stores.

## 3. Users
| User | Needs |
|------|-------|
| Owner (Ibrahim) | EOD phone summary + dashboard: in / out / bought / conversion, per-store + all-stores |
| Guard (refiner) | Simple tab screen: tag group size + bought y/n (pilot only, 1 week) |
| Ops / Store Manager | Peak-hour footfall to plan staffing |

## 4. Goals & Success Metrics (pilot exit criteria)
- Counting accuracy **≥ 90%** vs a 2-hour manual audit.
- Pipeline uptime **≥ 95%** (measured by heartbeat).
- Daily conversion computed **automatically** (footfall vs Zoho invoices).
- Owner receives **EOD push** every day with no manual step.
- Cost **≤ ₹10k** (achieved: ~₹0, reuse existing gear).

## 5. Use Cases
**P0 — Pilot (must have)**
- Count people IN and OUT at main door.
- Conversion = footfall_in − Zoho invoices → walkouts + %.
- Owner phone alert: EOD summary + "counter offline" health alert.

**P1 — Next (existing cams, software only)**
- Zone "gathering" map (busy vs dead zones) from existing cams.
- Staff productivity cross-check: camera time-at-station vs job-card units (mechanic).
- Security: after-hours intrusion / restricted-zone alert (warehouse theft gap).

**P2 — Scale**
- Multi-store fleet dashboard, per-store + aggregate.
- Per-store benchmarking (conversion, footfall trends).

**Explicitly NOT doing:** facial recognition, age/gender demographics (DPDP Act 2023 risk); rented SaaS counters.

## 6. Scope
**In:** 1 door, 1 store pilot; CV counting on spare laptop; Zoho join; phone alerts; tab front-end; cloud dashboard built to scale.
**Out (pilot):** heatmap pixel-overlay, face, multi-door, hardware purchase.

## 7. Hardware (locked — reuse, ~₹0)
| Role | Device |
|------|--------|
| Brain | Spare store laptop, runs CV 24×7 (battery = free UPS) |
| Eyes | Existing camera over door, re-angled top-down (RTSP) |
| Front-end | Existing tab (guard tagging + dashboard viewer) |
| Alerts | Owner phone (WhatsApp or Telegram) |
| Sales truth | Zoho POS (API) |

Fallback if accuracy poor: add 1 dumb IP cam top-down (~₹5k) or, for 98% accuracy later, Hikvision `iDS-2CD6810F/C` dual-lens counter (~₹45k). Not needed for pilot.

## 8. Assumptions & Constraints
- Existing door cam can be re-angled top-down (owner confirmed).
- Laptop stays powered, sleep disabled, auto-starts on boot.
- Store has internet for outbound cloud push (LAN reaches camera).
- Zoho POS API access available.
- Accuracy gap in pilot covered by guard-refiner for 1 week, then dropped.

## 9. Rollout
Pilot (1 store, 1 week green) → clone edge agent to stores 2–4 → fleet dashboard → 2,000-store playbook (identical laptop/mini-PC image per store).
