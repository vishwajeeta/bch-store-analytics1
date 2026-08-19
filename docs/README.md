# Docs — BCH Store Analytics

Everything written about this project, in one place, in reading order.

**Start with [`pilot/SPEC_RECONCILIATION.md`](pilot/SPEC_RECONCILIATION.md).** There are three
overlapping requirement documents here; that page says which one wins on which topic, and lists
every conflict between them. Building from the wrong one is the failure mode this repo is closest to.

## Proving it before spending on it

[`../STORE_TEST.md`](../STORE_TEST.md) — the one command that answers *is there a bottleneck
that stops us building this ourselves*, run at the store on real hardware. Seven questions,
a verdict, and a folder of evidence including recorded clips. The clips are what let every
later feature be built without another store visit. Written 12 Aug 2026, rehearsed against
a synthetic clip with known ground truth before the visit.

Its scorer, [`../agent/score.py`](../agent/score.py), closes `findings-2026-08-01.md` B5 —
gates G2 and G3 had no way to be scored at all until it existed.

## Where this is going

| Doc | What it answers | Written |
|---|---|---|
| [`vision/PRD-STORE-INTELLIGENCE.md`](vision/PRD-STORE-INTELLIGENCE.md) | **The programme.** 40+ use cases across traffic, layout heat maps, service, loss and the AI layer, in five delivery tiers; the zone model that unlocks them; and §7, the staff-monitoring position. Read this to understand what the footfall counter is the first brick of | 12 Aug 2026 |

## The 11 Aug 2026 set — read these first

| # | Doc | What it answers | Written |
|---|---|---|---|
| 0a | [`pilot/SPEC_RECONCILIATION.md`](pilot/SPEC_RECONCILIATION.md) | **Which document wins.** Precedence, plus 9 named conflicts and the ruling on each | 11 Aug 2026 |
| 0b | [`pilot/EXISTING_SYSTEM_AUDIT.md`](pilot/EXISTING_SYSTEM_AUDIT.md) | The hardware, read off the device from 58 photographs: recorder, streams, time, storage, network, what each camera actually sees. **Beats every other doc on observed state** | 11 Aug 2026 |
| 0c | [`pilot/PRD-v1.md`](pilot/PRD-v1.md) | `BCH-SA-PRD-001` — canonical product spec. Requirement IDs `CAM-`/`DAT-`/`UI-`/`INT-` that the code comments cite | 11 Aug 2026 |
| 0d | [`pilot/ROADMAP-v1.md`](pilot/ROADMAP-v1.md) | Delivery phases A–E, gates G1–G6, and the 13 documents this project still needs | 11 Aug 2026 |

The single most important finding in that set: **no camera channel frames a doorway**
(`EXISTING_SYSTEM_AUDIT.md` §4.1). Every document written before 11 Aug assumed one did.

## The earlier set — history and depth

| # | Doc | What it answers | Written |
|---|---|---|---|
| 1 | [`pilot/PRD.md`](pilot/PRD.md) | **Superseded** by `pilot/PRD-v1.md`. Kept for history | 22 Jul 2026 |
| 2 | [`pilot/TRD.md`](pilot/TRD.md) | The original technical design — camera → laptop → cloud → Zoho → phone | 22 Jul 2026 |
| 3 | [`pilot/BUILD_PLAN.md`](pilot/BUILD_PLAN.md) | The 4 phases, acceptance test per phase, what Ibrahim must supply | 22 Jul 2026 |
| 4 | [`pilot/RISK_REGISTER.md`](pilot/RISK_REGISTER.md) | Pre-mortem — 12 ways this dies and how each is killed | 22 Jul 2026 |
| 5 | [`findings-2026-08-01.md`](findings-2026-08-01.md) | **What is actually wrong with the code today**, file and line | 1 Aug 2026 |
| 6 | [`market-scan.md`](market-scan.md) | What the competitors built in software, and what to copy in what order | 1 Aug 2026 |
| 7 | [`vendor-kivo-2026-07-31.md`](vendor-kivo-2026-07-31.md) | The Kivo/W3Villa demo, screen by screen, with quotes | 31 Jul 2026 |
| 8 | [`requirements-v2.md`](requirements-v2.md) | Metric definitions done properly, plus the vendor question list | 31 Jul 2026 |
| 9 | [`tech-design-v2.md`](tech-design-v2.md) | The architecture at 4–7 stores, event contract, acceptance criteria | 31 Jul 2026 |

## How the docs relate

Docs 1–4 are **the pilot spec** — one store, prove it works. They are the plan of record and the
code in this repo was built from them.

Docs 5–9 came out of the Kivo vendor evaluation on 31 Jul 2026 and a full read of the code on
1 Aug. They do not replace the pilot spec. They do three things it did not:

- **5** lists the defects that would break the clone to store 2
- **6** answers "what have the companies already in this business actually built"
- **8/9** define each metric precisely enough to argue about, and set the bar any vendor must clear

## Where the two specs disagree

Read [`findings-2026-08-01.md`](findings-2026-08-01.md) §E first. The short version: the pilot TRD
says the cloud must **not** be Vercel serverless; what shipped is Vercel serverless with an
in-memory store. ANL-001 fixes that by adding Postgres and keeping Vercel. When ANL-001 lands,
[`pilot/TRD.md`](pilot/TRD.md) §2 should be corrected so nobody rebuilds on Railway later.

## Ground rules for anything added here

- **Never write a fact you have not read.** Every claim in docs 5–9 cites a file, a line, a
  timestamp in the recording, or a URL. Keep it that way.
- **No placeholder ever renders as a real number.** If a value is not computable it is absent or it
  throws — it never displays a plausible zero.
- Numbers get re-derived, not copied. A number carried from one doc to another is not a number.
