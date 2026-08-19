# Spec reconciliation — which document wins

**Written 11 Aug 2026.** There are now **three** overlapping requirement documents in this repo plus a
new hardware audit. Left alone, that guarantees the next developer builds from the wrong one. This page
fixes the precedence and lists every real conflict.

## Precedence

| Rank | Document | Authority over |
|---|---|---|
| 1 | [`EXISTING_SYSTEM_AUDIT.md`](EXISTING_SYSTEM_AUDIT.md) | **Any statement of fact about the hardware.** Read off the device, 11 Aug 2026. Beats every document below on observed state. |
| 2 | [`PRD-v1.md`](PRD-v1.md) (`BCH-SA-PRD-001`) | Product scope, requirement IDs, metric definitions, gates, non-goals — **for the pilot (Tier 1) only** |
| 2b | [`../vision/PRD-STORE-INTELLIGENCE.md`](../vision/PRD-STORE-INTELLIGENCE.md) (`BCH-SI-PRD-001`) | **The programme beyond the pilot**: zone model, heat maps, staff productivity, the AI layer, tiers 2–5, and the staff-privacy position. Does not override `PRD-v1` on anything shipping now; it says what that pilot is the first brick of. Where the two touch, `PRD-v1` wins for Tier 1 and this wins for everything after. |
| 3 | [`ROADMAP-v1.md`](ROADMAP-v1.md) | Delivery sequence, phases A–E, gates G1–G6, which document to write when |
| 4 | [`../requirements-v2.md`](../requirements-v2.md) | Retained for the **metric depth and the commercial analysis** PRD-v1 does not carry: dwell, engager, unattended walk-in, bounce floor, the Kivo/W3Villa cost arithmetic |
| 5 | [`../findings-2026-08-01.md`](../findings-2026-08-01.md) | The **code defect list**. Still accurate, still open. This is `ANL-006`. |
| — | [`PRD.md`](PRD.md), [`TRD.md`](TRD.md), [`BUILD_PLAN.md`](BUILD_PLAN.md) | **Superseded / historical.** Do not build from them. |

Rule of thumb: **facts from the audit, scope from PRD-v1, order from the roadmap, defects from findings.**

## Conflicts, and the ruling on each

| # | Conflict | Ruling |
|---|---|---|
| C1 | `PRD.md` §8: "existing door cam can be re-angled top-down (owner confirmed)". `PRD-v1` Q-01 and `ROADMAP-v1` §1 both assume an entrance channel exists and only its identity is unknown. | **Both are wrong.** The live 4-up view shows showroom floor, office, billing desks and workshop. No channel frames a doorway — audit §4.1. The entrance camera does not exist yet. This is now the top blocker. |
| C2 | Accuracy target: `PRD.md` §4 "≥ 90 % vs a 2-hour manual audit" vs `PRD-v1` §5 "±5 %, prototype gate ≥ 90 %" vs `requirements-v2` §6.1 "≤ 5 % absolute error". | **`PRD-v1` wins**: ≥ 90 % is the *prototype* gate (G2), ±5 % is the *pilot* gate (G3). The three documents were never in real conflict — they were describing two different gates. |
| C3 | Fallback counter model: `PRD.md` §7 `iDS-2CD6810F/C` (~₹45k) vs `PRD-v1` §20 `DS-2CD6825G0/C` / `DS-2CD6825G0/C-IS(B)`. | **Closed by regulation, 12 Aug 2026 — both are moot.** New Hikvision and Dahua cameras cannot be sold in India since 1 April 2026 under MeitY's Essential Requirements / STQC regime. Neither model can be bought here, so `PRD-v1` Q-09 needs no answer. Existing installed cameras are unaffected. See the correction banner in [`CAMERA_BUYING_GUIDE.md`](CAMERA_BUYING_GUIDE.md). |
| C4 | Cloud host: `TRD.md` §2 "**NOT** Vercel serverless — use Railway/Render/Fly/VPS" vs what shipped (Vercel + in-memory) vs `findings` §E (keep Vercel, add Postgres). | **Keep Vercel, add Postgres.** Everything else in the estate is on Vercel. `TRD.md` §2 is stale; this file is the correction. |
| C5 | Pilot length: `PRD.md` §9 "1 week green → clone to stores 2–4" vs `PRD-v1` §15 "7-day shadow, then 6-week pilot, then rollout design" vs `requirements-v2` §13 "6 weeks". | **`PRD-v1` §15 wins.** One green week is not evidence of anything at a store that is open seven days. |
| C6 | Conversion denominator: current code divides bills by **people** (`lib/store.js`), all three specs say **parties**. | Specs win. Report people first, parties as a separate labelled number — `PRD-v1` §10 and `findings` B1. |
| C7 | Store count and pilot site: `PRD.md` says Yelahanka; `requirements-v2` §15 asks which of the 4 stores is the pilot and suggests the highest-traffic one. | **Open.** Ibrahim's call. The audit was taken at whichever store hosts this NVR — confirm which. |
| C8 | `PRD-v1` §3 records "NTP disabled" and stops there. | Audit §2 goes further: the clock is *correct for GMT+08*, exactly **+2:30 ahead of IST**, and **Hik-Connect Platform Time Sync is ON**, which may re-overwrite a manual timezone change. Follow the audit. |
| C9 | `PRD-v1` §3 records main stream 1080p H.265 @ 2048 Kbps as "potentially adequate". | Audit §5 adds two facts it did not have: the device's own recommendation is **3840–6400 Kbps** (so the stream runs 2–3× under), and **H.265+ is enabled**. Treat a dedicated H.264 analytics profile as required, not optional. |
| C10 | **Face recognition.** `requirements-v2` N2, `PRD-v1` §6 and `CHETAN.md` §7 all ban it outright. On 12 Aug 2026 Ibrahim asked for staff face and body enrolment for productivity tracking. | **The ban was written about customers and does not read across to staff.** The line is *who*, not *whether*: staff may be identified (employment relationship, notice and consent obtainable, and BCH already runs face-recognition attendance); customers stay anonymous, always, with anonymous re-ID capped at 60 minutes on the edge. Governed by [`../vision/PRD-STORE-INTELLIGENCE.md`](../vision/PRD-STORE-INTELLIGENCE.md) §7, which gates the whole capability behind written notice, per-employee consent, retention limits and access audit. Read §7.2 before building any of it. |

## What no document currently covers

Write these before the corresponding build work starts (`ROADMAP-v1` §7 names them):

- **Metric & Data Dictionary** — `PRD-v1` §10 is a start but leaves staff, re-entry, delivery, child and
  eligible-transaction undefined (Q-04). `requirements-v2` §6 has the deeper definitions; merge them.
- **Data & API Contract** — event schema, idempotency key format, table DDL.
- **Privacy & Security Assessment** — required before live data (Q-07 retention).
- **Camera Accuracy Protocol & Worksheet** — no ground-truth sheet exists, so gate G2/G3 cannot be
  scored. `findings` B5 flagged this on 1 Aug and it is still true.
