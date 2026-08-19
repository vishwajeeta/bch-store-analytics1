<!-- Converted verbatim from 01_BCH_Store_Analytics_Camera_Audit_and_Delivery_Roadmap.docx (DRAFT v1.0, 11 Aug 2026).
     Source of truth for the delivery sequence and the document set. Where its 'observed state' tables
     disagree with EXISTING_SYSTEM_AUDIT.md, the audit wins - it was read off the device. -->

# Camera Audit & Delivery Roadmap

_What the present Hikvision system can support, what to do first, and which documents guide Research → Build → Verify → Deploy_

| STATUS | PREPARED | PILOT |
|---|---|---|
| DRAFT v1.0 | 11 August 2026 | One store / one entrance |

> **Decision in one sentence Keep the existing four-camera Hikvision system and test one entrance camera with the BCH edge software first. Buy one dedicated dual-lens people-counting camera only if the controlled pilot cannot meet the agreed accuracy target.**

## 1. The very first action

Identify the one camera that clearly sees customers cross the entrance threshold. In Hik-Connect, open each of the four channels and write down which channel (D1, D2, D3, or D4) shows the full doorway. Do not alter recording, network, or smart-event settings yet.

- Take one screenshot from that entrance channel during daylight and one during the busiest period.

- Photograph the exact model label on that physical camera; the supplied screens show the recorder model but not the individual camera model.

- Measure camera mounting height and doorway width, and note whether faces/bodies overlap when two or three people enter together.

- Keep QR codes, verification codes, passwords, serial numbers, and the Hik-Connect account phone number private.

> **Why this comes first People-counting accuracy depends more on entrance view, mounting angle, overlap, and stream quality than on the Hikvision brand name. The entrance-channel evidence determines whether the existing camera is a fair candidate for the pilot.**

## 2. What the screenshots confirm

| Area | Visible evidence | Meaning for BCH |
|---|---|---|
| Recorder | Hikvision DS-7104NI-Q1/M; firmware V4.76.105 build 240820 | A four-channel NVR is installed and already functioning. |
| Cameras | Four wired Hikvision channels are online; all display strong-password status | Existing cameras are available for an RTSP-based software pilot. Exact camera models remain unknown. |
| Remote access | Hik-Connect is enabled, online, bound, and stream encryption is on | Keep Hik-Connect for CCTV viewing. BCH analytics should use local video access plus outbound HTTPS—not exposed inbound ports. |
| Main stream | 1920×1080, H.265, full frame, variable bitrate, 2,048 Kbps | Resolution is potentially adequate, but codec, bitrate, angle, and busy-door performance must be tested. |
| Substream | 640×360, H.265, full frame, variable bitrate, 512 Kbps | Useful for low-bandwidth viewing; probably too small for a difficult group-counting entrance. |
| Time | Recorder is set to GMT+08; NTP is disabled | Event timestamps will not reliably match India local time, Zoho sales, or manual validation until corrected. |
| Events | Motion detection includes human/vehicle filters; perimeter pages show no available compatible channel | These are alarm features, not reliable footfall counts. Their presence does not replace BCH counting software. |
| Storage | Approximately 3.7 TB recording capacity is visible | The NVR can continue retaining CCTV footage; BCH should store only anonymous events and short-lived diagnostic samples when approved. |
| App | Hik-Connect provides live view, playback, sharing, notifications, and device configuration | This is the CCTV administration app, not the proposed business analytics dashboard. |

## 3. Camera recommendation

| Choice | Advantages | Limitations | Recommendation |
|---|---|---|---|
| Existing entrance camera + BCH software | No new camera cost; uses local stream; keeps present CCTV system | Accuracy depends on view and lighting; software must handle tracking, groups, staff, and re-entry | Start here for a controlled one-door pilot. |
| Dedicated Hikvision dual-lens people counter | Purpose-built overhead/depth counting; onboard statistics; better separation of overlapping people | New purchase and installation; model/revision availability must be confirmed; integration differs from normal RTSP CV | Trial one only if the existing-camera pilot misses the acceptance target or the entrance angle cannot be corrected. |
| Replace all present cameras | Consistent new hardware | Highest cost, most disruption, and unnecessary before evidence | Do not do this for the pilot. |

> Recommended product architecture: sensor-agnostic. Support both an RTSP/computer-vision adapter for normal IP cameras and a Hikvision ISAPI adapter for a dedicated people-counting sensor.

## 4. Gaps and risks to close

| Priority | Gap / risk | Required response |
|---|---|---|
| P0 | Individual camera model and entrance channel are unknown | Complete the entrance camera audit card before selecting hardware or tuning software. |
| P0 | Timezone is GMT+08 and NTP is off | Back up settings, then schedule an approved change to Asia/Kolkata (UTC+05:30) and enable reliable time synchronization. |
| P0 | Four channels have generic names | Rename them by location after recording the current mapping: Entrance, Sales Floor, Cash Desk, and Exterior/Other. |
| P0 | Streams use H.265; substream is only 640×360 | During the pilot, create or select a dedicated H.264 analytics stream at a tested resolution/frame rate without degrading CCTV recording. |
| P0 | No proof of accurate counting in groups, staff traffic, or re-entry | Run manual ground-truth sessions and calculate directional error before accepting the camera. |
| P0 | NVR smart-event menu has no compatible channel | Do not assume line-crossing events can supply counts. Use BCH CV or a supported counting-camera API. |
| P0 | Sensitive QR/account/serial details appear in supplied photos | Do not place those images in tickets or documents; rotate any verification secret if it was shared beyond the trusted team. |
| P1 | The present BCH prototype has persistence, authentication, multi-store, staff/re-entry, and reliability gaps | Treat the current code as a prototype; complete the P0 backend and security requirements in the PRD before rollout. |
| P1 | DHCP-assigned addresses can change | Use router reservations for the NVR, cameras, and edge computer; do not expose port forwarding or DDNS. |

## 5. Easy step-by-step implementation sequence

### Phase A — Research and prepare (no production change)

1. Open all four camera channels and identify the entrance channel.

1. Capture the physical camera model label, mounting height, doorway width, and two representative screenshots.

1. Draw the entrance line on a still image and mark which side is IN and which side is OUT.

1. Record three ground-truth sessions: 15 minutes quiet, 30 minutes normal, and 30 minutes busy. A person manually logs every IN and OUT crossing.

1. Agree the business definitions: visitor, party, staff crossing, child, delivery person, rapid re-entry, and abandoned/partial crossing.

1. Export the current NVR configuration or photograph every changed page so rollback is possible.

### Phase B — Make the camera feed analytics-ready

1. During an approved maintenance window, correct the recorder and camera timezone to Asia/Kolkata and enable NTP; confirm timestamps on all four channels.

1. Reserve stable local addresses in the router for the NVR, cameras, and store edge computer.

1. Create a dedicated least-privilege analytics account; never embed the administrator password in code.

1. Test a local RTSP stream from the entrance camera. Prefer a dedicated H.264 stream around 720p or 1080p at 10–15 fps for the pilot; keep normal NVR recording unchanged.

1. Verify the edge computer can reconnect after a camera, router, or computer restart.

### Phase C — Build the P0 software

1. Implement a camera-adapter layer: RTSP_CV for current cameras and HIKVISION_ISAPI for a future dedicated counter.

1. Run person detection and multi-object tracking on the store edge computer; count only confirmed directional crossings of the configured entrance line.

1. Write every count event to a durable local queue first, then send it to the cloud with an idempotency key and retry logic.

1. Store anonymous count events, camera health, store timezone, software version, and quality flags in PostgreSQL. Do not upload continuous video.

1. Build the authenticated responsive web dashboard: Today, This Week, footfall, IN/OUT, parties, sales, conversion, average ticket, trend, coverage, and camera health.

1. Import Zoho sales totals and party/bill counts, then align them to the same India-local business day.

1. Send a daily WhatsApp digest and immediate offline/stale-data alerts through an approved provider.

### Phase D — Verify before going live

1. Replay the three ground-truth sessions and compare system IN and OUT with the manual log.

1. Run at least two live peak-hour tests and one low-light test.

1. Test groups, staff, deliveries, children, hesitation at the line, rapid re-entry, and people walking side-by-side.

1. Disconnect the network for 30 minutes; confirm counts stay in the local queue and upload exactly once after reconnection.

1. Restart the camera, router, edge agent, and computer separately; confirm automatic recovery and health alerts.

1. Perform security, privacy, role/access, backup/restore, and user-acceptance checks.

1. Accept the present camera only when directional counting is within ±5% in the agreed validation set and no critical operational test fails. Otherwise improve placement/stream settings, then trial one dedicated counter.

### Phase E — Deploy and operate

1. Install the edge agent as an auto-start service on a dedicated store computer with a UPS if available.

1. Deploy database migrations, API, dashboard, scheduled Zoho import, WhatsApp digest, and monitoring using separate production credentials.

1. Run a seven-day shadow period: system counts are visible to the team but are not yet used for business decisions.

1. Review daily variance, offline minutes, rejected events, sales coverage, and digest delivery.

1. Approve the six-week pilot only after the shadow-period gate is passed; keep the previous configuration and rollback instructions ready.

1. At pilot end, decide: keep existing camera, reposition it, install one dedicated counter, or stop. Roll out to more stores only after that decision record is signed.

## 6. Acceptance gates

| Gate | Pass condition | If it fails |
|---|---|---|
| G1 — Feed | Stable entrance stream, correct time, full doorway visible, no material recording impact | Fix networking, time, mounting, or stream profile. |
| G2 — Prototype | At least 90% directional accuracy in representative clips | Retune placement/model or test a dedicated counting sensor. |
| G3 — Pilot | Within ±5% directional error across the agreed validation set; critical edge cases documented | Do not use conversion figures operationally. |
| G4 — Reliability | Offline buffering, exactly-once upload, restart recovery, and alerts all pass | Fix agent/API reliability before deployment. |
| G5 — Business | Zoho coverage and definitions are understood; owner accepts dashboard and WhatsApp outputs | Resolve metric definitions and integration gaps. |
| G6 — Rollout | Six-week pilot meets accuracy, uptime, privacy, and usefulness targets | Keep to one store and record a stop/rework decision. |

## 7. Documentation set: what to create and why

The PRD is necessary, but it is not enough. The following documents form the minimum controlled delivery set. The second file delivered with this roadmap is the first full PRD draft.

| Phase | Document | Purpose / output | When |
|---|---|---|---|
| Research | Existing-System Audit | Verified camera, NVR, network, software, constraints, and sensitive-data findings | Now; update after entrance audit |
| Research | Camera Compatibility & Accuracy Research Plan | Test matrix, manual-count method, sample sizes, acceptance gates, and hardware decision | Before buying hardware |
| Research | Metric & Data Dictionary | Exact meaning of visitor, IN, OUT, party, staff, re-entry, sales, conversion, coverage, and business day | Before development |
| Research | Privacy & Security Assessment | Legal/business purpose, retention, access, credential handling, threat model, and incident response | Before live data |
| Define | Product Requirements Document (PRD) | Users, outcomes, scope, requirements, success metrics, risks, and release gates | Draft delivered now |
| Build | Technical Requirements / Architecture Document (TRD) | Components, adapters, deployment topology, security boundaries, failure handling, and technology choices | Before implementation sprint |
| Build | Data & API Contract | Event schemas, idempotency, database tables, retention, APIs, auth, and versioning | Before agent/API work |
| Build | UX Specification | Responsive dashboard screens, empty/error states, role permissions, and accessibility behavior | Before dashboard build |
| Build | Build Plan & Backlog | Milestones, tickets, dependencies, owners, estimates, definition of done, and decision log | Before sprint 1 |
| Verify | Test Strategy & Verification Plan | Unit, integration, end-to-end, accuracy, resilience, security, privacy, and UAT cases | Before feature complete |
| Verify | Camera Accuracy Protocol & Worksheet | Manual ground truth, scenario log, error formulas, excluded intervals, and sign-off | Before camera test |
| Deploy | Deployment & Rollback Plan | Environments, release steps, migrations, smoke tests, rollback triggers, and owner | Before production release |
| Deploy | Operations Runbook | Start/stop/restart, health checks, alerts, backup/restore, incident steps, and support contacts | Before handover |
| Deploy | Store Rollout Checklist | Site survey, prerequisites, installation, calibration, validation, training, and acceptance | Before store 2 |

## 8. Recommended document creation order

- Complete the Existing-System Audit and entrance camera audit card.

- Approve the Research Plan and Metric & Data Dictionary.

- Approve the PRD after resolving P0 open questions.

- Create the TRD, Data/API Contract, UX Specification, and Build Plan.

- Create the Verification Plan and camera accuracy worksheet before feature completion.

- Create the Deployment/Rollback Plan and Operations Runbook before any production release.

- Create the Store Rollout Checklist only after the six-week pilot decision.

> **Documents to produce next 1) Camera Compatibility & Accuracy Research Plan, 2) Metric & Data Dictionary, 3) TRD/Architecture, 4) Data & API Contract, 5) Build Plan, 6) Verification Plan, and 7) Deployment & Operations Runbook. The PRD delivered alongside this roadmap supplies the product baseline for those documents.**

## 9. Information still required

- Which channel is the entrance camera?

- What is the exact model number printed on each of the four cameras, especially the entrance camera?

- What are the entrance camera mounting height, angle, and doorway width?

- Which computer will run the edge agent continuously, and is it on the same local network?

- Which Zoho product and fields contain sales, invoice, store, refund, and customer-party data?

- Which WhatsApp provider/account will send the daily digest?

- How should staff, repeat visits, deliveries, and children be treated in the business metrics?

- What are the store opening hours and official business-day cutoff?

## 10. Evidence handling note

This document intentionally omits the Hik-Connect phone number, verification QR/secret, full serial number, MAC address, credentials, and exact private IP list visible in the screenshots. The review used those images only to establish configuration state.
