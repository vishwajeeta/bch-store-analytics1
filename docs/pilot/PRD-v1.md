<!-- Converted verbatim from 02_BCH_Store_Analytics_PRD_v1.docx (BCH-SA-PRD-001, DRAFT v1.0, 11 Aug 2026).
     This is the CANONICAL product spec. docs/pilot/PRD.md (22 Jul) is superseded by it.
     Where its section 3 'observed state' disagrees with EXISTING_SYSTEM_AUDIT.md, the audit wins. -->

# Product Requirements Document

_BCH Store Analytics — anonymous footfall, conversion, camera health, and daily business reporting_

| STATUS | PREPARED | PILOT |
|---|---|---|
| DRAFT v1.0 | 11 August 2026 | One store / one entrance |

| Field | Value |
|---|---|
| Document ID | BCH-SA-PRD-001 |
| Status | Draft for stakeholder review |
| Version | 1.0 |
| Pilot scope | One store, one entrance, one selected camera feed |
| Primary channel | Responsive web dashboard plus WhatsApp digest |
| Evidence base | BCH planning repository and supplied Hikvision NVR/Hik-Connect screenshots |
| Decision owner | BCH project owner |

> **Product decision Build a sensor-agnostic platform. Pilot the existing entrance camera through an RTSP computer-vision adapter. Preserve the option to use a dedicated Hikvision people-counting camera through an ISAPI adapter if the current view cannot meet the acceptance target.**

## 1. Executive summary

BCH Store Analytics will convert anonymous entrance traffic and point-of-sale data into dependable retail metrics: visitors, IN/OUT, estimated parties, sales, conversion, average ticket, trend, data coverage, and system health. Camera processing happens on a computer inside the store. The cloud receives events and health data, not continuous CCTV video. The owner primarily receives a daily WhatsApp summary and can open an authenticated responsive web dashboard for detail.

The product must work with ordinary Hikvision IP camera streams when the physical view is suitable, while allowing a purpose-built dual-lens counter to be added without rewriting the business platform. The pilot is deliberately limited to one entrance and one store until accuracy, reliability, privacy, and business usefulness are proven.

## 2. Problem and opportunity

The store can review CCTV recordings but cannot reliably answer how many shopping parties entered, how traffic changed by hour or day, whether a sales change came from traffic or conversion, or whether data is missing because a camera or computer was offline. Existing security-event features are not equivalent to a calibrated business counter.

- Business decisions rely on sales without a trustworthy footfall denominator.

- Manual counting is intermittent, expensive, and difficult to reconcile with sales time periods.

- CCTV and Hik-Connect are designed for security viewing, playback, and alerts—not store-performance analytics.

- A reusable platform can support the current camera or a future dedicated counter while keeping dashboards and integrations unchanged.

## 3. Current environment and constraints

| Item | Observed state | Product implication |
|---|---|---|
| NVR | Hikvision DS-7104NI-Q1/M, firmware V4.76.105 build 240820 | Use local interfaces/streams conservatively; analytics must not impair recording. |
| Channels | Four wired Hikvision cameras online | Pilot one entrance channel; exact camera model is a blocking discovery item. |
| Video | Main 1080p H.265; substream 640×360 H.265 | Validate H.264 analytics profile, resolution, frame rate, bitrate, and decoder stability. |
| Time | GMT+08 configured; NTP disabled | Correct time before any metric, sales join, or accuracy test. |
| Remote CCTV | Hik-Connect online with stream encryption | Keep it as the CCTV administration experience; do not use it as the BCH analytics UI. |
| Smart events | Human/vehicle motion filters visible; perimeter page reports no available channel | Do not depend on recorder smart events for footfall. |
| Storage | Approximately 3.7 TB NVR capacity | Continuous footage remains in the CCTV system; cloud analytics stores metadata/events. |
| Existing prototype | Dashboard and an edge-agent concept exist, but production persistence, security, reliability, and metric semantics are incomplete | Use as a learning prototype; rebuild/close P0 gaps before live decisions. |

## 4. Users and jobs to be done

| User | Needs | Primary experience |
|---|---|---|
| Owner / decision maker | See yesterday/today performance, conversion, exceptions, and confidence quickly | Daily WhatsApp digest; mobile web dashboard |
| Store manager | Understand hourly traffic, sales alignment, missing data, and operational actions | Desktop/mobile responsive dashboard |
| Installer / support | Configure entrance, test streams, diagnose offline/stale data, and recover service | Protected administration and health pages |
| Product / analyst | Review accuracy, coverage, definitions, releases, and multi-store readiness | Quality reports, exports, and audit records |

## 5. Product goals and success measures

| Goal | Pilot success measure |
|---|---|
| Accurate directional footfall | Final validation error within ±5% for IN and OUT across the agreed representative validation set; prototype gate ≥90% before live pilot. |
| Trustworthy business metrics | All dashboard values expose business date, last update, data coverage, and quality state; Zoho totals reconcile to an agreed source report. |
| Operational resilience | Agent restarts automatically; network outage buffers locally; retries do not duplicate events; critical offline/stale alerts are delivered. |
| Privacy by design | No face recognition or demographic inference; no continuous video uploaded; access is authenticated and auditable. |
| Useful daily workflow | Owner can understand the daily digest in under one minute and reach detail in two taps/clicks. |
| Pilot availability | At least 95% expected-store-hours data coverage during the six-week pilot, with causes recorded for excluded intervals. |

## 6. Non-goals for the pilot

- Replacing the NVR or all existing CCTV cameras.

- Uploading or storing continuous CCTV video in the cloud.

- Face recognition, customer identity, age/gender/emotion inference, or biometric profiles.

- Loss prevention, queue management, dwell heatmaps, or full-store journey analytics in P0.

- Native iOS/Android applications; a responsive web application and WhatsApp are sufficient for the pilot.

- Multi-store production rollout before the one-store pilot passes its gates.

- Treating security motion or perimeter alarms as authoritative people counts.

## 7. Product scope and priorities

| Priority | Included capabilities |
|---|---|
| P0 — Pilot required | Entrance camera adapter; IN/OUT crossing; anonymous events; local durable buffer; cloud ingestion/database; authenticated dashboard; data coverage/health; Zoho sales join; WhatsApp digest/alerts; India-local time; accuracy and reliability tooling. |
| P1 — After stable counting | Party estimation, staff exclusion workflow, re-entry suppression, manager corrections/annotations, configuration history, richer trend comparison, controlled exports. |
| P2 — After pilot decision | Multi-store fleet, additional entrances, zones/dwell, deployment automation, centralized device management, benchmarking, advanced alert rules. |

## 8. Primary user journeys

### 8.1 Daily owner review

1. At the configured morning time, the owner receives a WhatsApp message for the prior business day.

1. The message shows footfall, parties (if enabled), sales, transactions, conversion, average ticket, comparison, coverage, and any health warning.

1. A secure link opens the responsive dashboard at the same store and date.

### 8.2 Manager investigates a weak day

1. Manager selects store and date range.

1. Dashboard separates traffic change from conversion change and shows hourly alignment.

1. Coverage and camera/Zoho status make missing or stale data obvious.

1. Manager can record an annotation such as holiday, event, closure, or known outage (P1).

### 8.3 Support recovers an offline counter

1. Health page shows last camera frame, last event, last upload, local queue size, software version, and failure reason.

1. Support follows the runbook to test camera, network, agent, API, and database in that order.

1. When service returns, queued events upload once and coverage status recovers without manual data editing.

## 9. Functional requirements

### 9.1 Camera and edge processing

| ID | Requirement | Priority / acceptance |
|---|---|---|
| CAM-001 | System shall support a versioned camera-adapter interface with RTSP_CV and HIKVISION_ISAPI implementations. | P0; adapter selected per entrance without changing downstream event schema. |
| CAM-002 | RTSP_CV shall connect locally using a least-privilege account and a configurable stream profile. | P0; reconnects automatically and never requires public port forwarding. |
| CAM-003 | Configuration shall store entrance line/polygon, IN direction, confidence thresholds, camera/store ID, and India-local timezone. | P0; changes are validated and auditable. |
| CAM-004 | Edge processing shall detect people, maintain track identity across frames, and emit a count only after a confirmed directional crossing. | P0; validated by manual ground truth. |
| CAM-005 | The same track shall not count repeatedly because it hesitates near the line. | P0; edge-case test passes. |
| CAM-006 | Agent shall expose camera connected, frame freshness, processing rate, last event, queue depth, and software/config version. | P0; status visible remotely without live video. |
| CAM-007 | Agent shall save events to a durable local queue before upload and retry with backoff after network/API failure. | P0; 30-minute outage test loses zero accepted events. |
| CAM-008 | Agent and its dependencies shall start automatically after computer restart and recover after camera/router restart. | P0; resilience suite passes. |
| CAM-009 | Party estimation, staff exclusion, and rapid re-entry handling shall use explicit versioned rules and quality flags. | P1; never silently changes historic definitions. |

### 9.2 Event ingestion and data

| ID | Requirement | Priority / acceptance |
|---|---|---|
| DAT-001 | Every event shall carry a globally unique idempotency key, store, entrance, adapter, direction, event time, received time, count, model/config version, and quality status. | P0; duplicate retries create one logical event. |
| DAT-002 | API shall validate authentication, authorization, schema, timestamp bounds, store/camera assignment, and allowed direction before accepting an event. | P0; invalid requests are rejected and logged. |
| DAT-003 | Accepted events and agent heartbeats shall persist in PostgreSQL; dashboard values shall not depend on process memory. | P0; restart does not reset metrics. |
| DAT-004 | Business-day aggregation shall use store timezone and configured opening/cutoff rules. | P0; matches manual India-local examples. |
| DAT-005 | System shall calculate expected minutes, observed minutes, excluded minutes, and data coverage by store/date. | P0; low coverage is visible and suppresses misleading comparisons. |
| DAT-006 | Corrections and exclusions shall append audit records; raw accepted events shall not be silently overwritten. | P1; author, reason, before/after, and time retained. |

### 9.3 Dashboard and administration

| ID | Requirement | Priority / acceptance |
|---|---|---|
| UI-001 | All dashboard and administration routes shall require authenticated role-based access. | P0; anonymous requests receive no business data. |
| UI-002 | Dashboard shall work on common phone and desktop widths and show store, date range, timezone, last update, and coverage state. | P0; responsive UAT passes. |
| UI-003 | Overview shall show IN, OUT, footfall basis, parties if enabled, sales, transactions, conversion, average ticket, comparison, and trend. | P0; each value uses the approved data dictionary. |
| UI-004 | Hourly chart shall distinguish zero from missing data and allow traffic/sales comparison on aligned time buckets. | P0; missing periods are not rendered as genuine zero. |
| UI-005 | Health page shall show last camera frame/event/upload, agent state, queue depth, Zoho sync, WhatsApp delivery, coverage, and active alerts. | P0; stale conditions surface within configured thresholds. |
| UI-006 | Admin shall manage stores, entrances, adapter type, safe non-secret configuration, digest schedule, and user roles. | P0; secrets are stored outside normal form payloads/logs. |
| UI-007 | The product shall not duplicate Hik-Connect live-view/playback features. | P0 scope control. |

### 9.4 Zoho and WhatsApp integrations

| ID | Requirement | Priority / acceptance |
|---|---|---|
| INT-001 | Zoho connector shall import sales, transactions/bills, refunds/cancellations as agreed, store identity, and source-update time. | P0; totals reconcile to a signed sample report. |
| INT-002 | Connector shall be idempotent, retry safely, expose sync coverage/errors, and preserve source identifiers. | P0; repeated sync does not duplicate totals. |
| INT-003 | Conversion shall be calculated only from approved denominator/numerator definitions and sufficient coverage. | P0; unavailable/low-confidence result is labeled, not guessed. |
| INT-004 | WhatsApp digest shall include business date, core KPIs, comparison, coverage/health warning, and secure dashboard link. | P0; scheduled delivery and failure alert tested. |
| INT-005 | Immediate alerts shall cover camera/agent stale, queue backlog, repeated ingestion failure, Zoho sync failure, and digest failure without alert flooding. | P0; deduplication and recovery notifications tested. |

## 10. Metric definitions

| Metric | Pilot definition | Guardrail |
|---|---|---|
| IN | Number of confirmed person tracks crossing the entrance line in the configured inward direction | Exclude partial/unconfirmed crossings; label low-confidence intervals. |
| OUT | Number of confirmed person tracks crossing in the configured outward direction | Do not infer OUT from occupancy or IN. |
| Footfall | Directional visitor count selected by the data dictionary—normally IN for entry traffic | Display the basis; never sum IN+OUT as visitors unless explicitly intended. |
| Parties | Estimated shopping groups entering together under an approved rule/model | P1 until validated; report people and parties separately. |
| Transactions | Eligible completed bills/orders from Zoho for the store/business day | Define treatment of refunds, cancellations, exchanges, and online orders. |
| Sales | Eligible net sales from Zoho in INR for the same scope and business day | Expose source update and coverage. |
| Conversion | Eligible transactions ÷ approved visitor or party denominator × 100 | Do not show as authoritative when coverage/definition is insufficient. |
| Average ticket | Eligible net sales ÷ eligible transactions | Handle zero transactions explicitly. |
| Data coverage | Observed valid analytics minutes ÷ expected open minutes after approved exclusions | Missing data is not zero traffic. |

## 11. High-level system design

> **Data flow Existing IP camera or dedicated counter → store edge adapter/agent → durable local queue → authenticated outbound HTTPS → ingestion API/PostgreSQL → dashboard and WhatsApp. Zoho → scheduled connector → aligned business metrics. Continuous video stays within the CCTV environment.**

| Component | Responsibility | Failure behavior |
|---|---|---|
| Camera adapter | Obtain normalized frames or device counts from supported source | Reconnect with backoff; surface stale/error state. |
| Edge counting agent | Track crossings, create anonymous events, monitor quality | Continue local processing/queueing when cloud is unavailable. |
| Local durable queue | Protect accepted events until acknowledged | Bounded retention; alerts before capacity risk. |
| Ingestion API | Authenticate, validate, deduplicate, persist | Reject invalid events; safe retry for transient failures. |
| PostgreSQL | Events, heartbeats, aggregates, configuration, users, audit | Backups, migrations, restore test, least privilege. |
| Zoho connector | Import and reconcile sales/transaction data | Retry, record coverage/error, do not fabricate missing values. |
| Dashboard | Authenticated decisions, trends, health, admin | Show last-known state and freshness; distinguish missing from zero. |
| Notification service | WhatsApp digest and operational alerts | Deduplicate, retry, record delivery outcome. |

## 12. Non-functional requirements

| Area | Requirement |
|---|---|
| Security | TLS for cloud traffic; authenticated/authorized API and UI; least-privilege camera account; secrets outside source/logs; audit administrative changes; no public camera/NVR ports. |
| Privacy | Anonymous counting only; no biometric identification/demographics; no continuous cloud video; diagnostic images/clips opt-in, minimized, access-controlled, and automatically deleted under an approved retention period. |
| Time integrity | All devices synchronized; events stored with UTC plus store timezone; UI and business-day calculations use Asia/Kolkata for the pilot. |
| Reliability | Durable local queue, idempotent ingestion, bounded retries, auto-start, crash recovery, health telemetry, and tested backup/restore. |
| Performance | Pilot dashboard loads core metrics within 3 seconds on normal broadband; accepted events appear within 2 minutes when connected. |
| Availability | At least 95% expected-store-hours valid coverage during pilot; planned maintenance and approved exclusions visible. |
| Accessibility | Keyboard-operable responsive UI; adequate contrast; labels independent of color; clear empty/error/loading states. |
| Maintainability | Versioned adapter/config/event schema; automated tests; migrations; structured logs; release and rollback procedures. |
| Observability | Metrics/logs/alerts for camera freshness, processing rate, queue, ingest rejects, API errors, database, Zoho sync, digest delivery, and coverage. |

## 13. Security and privacy boundaries

- The NVR and cameras remain on the private store network; BCH requires no router port forwarding, DDNS exposure, or public RTSP.

- The edge agent initiates outbound HTTPS only. Remote support uses an approved secure method, not shared admin credentials.

- Hik-Connect may remain enabled for authorized CCTV operations; it is outside the BCH business-metric data path.

- Screenshot evidence containing QR codes, verification secrets, account phone numbers, serial numbers, MAC addresses, or passwords must not enter product documentation or public issue trackers.

- Any retained diagnostic frame must be purpose-limited, access-controlled, time-limited, and approved in the Privacy & Security Assessment.

## 14. Verification and acceptance plan

| Test group | Minimum coverage | Release gate |
|---|---|---|
| Camera accuracy | Quiet, normal, busy, low-light; solo, side-by-side, groups, hesitation, re-entry, staff, deliveries, children | Manual log versus system by direction; final aggregate within ±5% and scenario weaknesses disclosed. |
| Event integrity | Duplicate send, delayed send, out-of-order event, invalid store/camera, bad timestamp/schema | One logical record per idempotency key; invalid data rejected. |
| Resilience | Internet outage, API failure, camera restart, router restart, agent crash, computer reboot | No accepted-event loss; automatic recovery; alert and recovery notices. |
| Business reconciliation | Sample Zoho days including refund/cancellation edge cases | Signed reconciliation to source report and approved definitions. |
| Security/privacy | Authentication, role boundaries, secret/log review, port exposure, retention, audit | No critical/high finding open. |
| UAT | Owner daily digest; manager range/hour analysis; support health/recovery | Named stakeholders sign off on clarity and usefulness. |
| Rollback | Application, agent, configuration, and database migration rollback | Documented and successfully rehearsed before production. |

## 15. Delivery phases and exit criteria

| Phase | Main outputs | Exit criterion |
|---|---|---|
| 0 — Discovery | Entrance audit, exact model, measurements, ground truth, metric decisions | P0 questions answered; safe test plan approved. |
| 1 — Technical spike | Stable stream, adapter prototype, offline clip counts | ≥90% directional accuracy on representative prototype set. |
| 2 — P0 build | Durable agent, API/DB, dashboard, health, Zoho, WhatsApp | Feature test suite passes; no known critical security issue. |
| 3 — Validation | Peak/low-light accuracy, resilience, reconciliation, UAT, rollback rehearsal | All pilot gates signed; camera choice decision recorded. |
| 4 — Shadow deploy | Production deployment, monitoring, daily comparison | Seven consecutive days with acceptable accuracy, coverage, and operations. |
| 5 — Six-week pilot | Operational use, weekly reviews, variance/incident log | Go/rework/stop decision with evidence. |
| 6 — Rollout design | Store checklist, device management, multi-store architecture | Authorized only after pilot success. |

## 16. Risks and mitigations

| Risk | Impact | Mitigation / decision |
|---|---|---|
| Entrance view is oblique, blocked, or too wide | Poor separation and direction accuracy | Reposition/choose another current camera; if still below gate, trial one overhead dual-lens counter. |
| H.265 decoding or low bitrate drops useful detail | Unstable processing or missed people | Use a dedicated local H.264 analytics profile at tested resolution/fps/bitrate. |
| Wrong time or changing DHCP addresses | Broken sales joins, reconnects, and audit trail | Correct Asia/Kolkata + NTP; router reservations; monitor drift/connectivity. |
| People treated as parties | Misleading conversion | Report people first; introduce parties only with approved definition and separate validation. |
| Staff/re-entry inflates visitors | Biased footfall and conversion | Measure effect; apply explicit P1 exclusion/re-entry rules with quality labels. |
| Prototype loses data on restart/outage | False zero and untrusted dashboard | PostgreSQL persistence, durable edge queue, idempotency, coverage, resilience tests. |
| Weak API/UI authorization | Unauthorized business data or forged events | Deny by default, scoped device credentials, RBAC, audit, security testing. |
| Sensitive CCTV credentials shared | Camera/NVR compromise | Sanitize evidence, rotate exposed verification secret, least privilege, no port forwarding. |
| Zoho definitions do not match store reality | Incorrect conversion/sales | Metric dictionary, reconciliation samples, coverage/refresh visibility, stakeholder sign-off. |
| Pilot expands too early | Cost and operational debt | One store/one entrance gates; formal go/rework/stop decision before rollout. |

## 17. Open questions and decisions required

| ID | Question / decision | Owner / due before |
|---|---|---|
| Q-01 | Which D1–D4 channel is the entrance, and what exact camera model is installed there? | Installer / Phase 0 |
| Q-02 | What are the mounting height, angle, doorway width, lighting changes, and busiest traffic pattern? | Installer + manager / Phase 0 |
| Q-03 | Which edge computer will run continuously, with what CPU/GPU/RAM/OS and UPS coverage? | Technical owner / technical spike |
| Q-04 | What precisely is a visitor, party, staff crossing, re-entry, delivery, child, and eligible transaction? | Business owner / before build |
| Q-05 | Which Zoho product, organization, store fields, transaction statuses, and API credentials apply? | Business + technical owner / before integration |
| Q-06 | Which WhatsApp provider and approved template will be used? | Business owner / before integration |
| Q-07 | What diagnostic image/clip retention, if any, is approved? | Privacy/security owner / before live data |
| Q-08 | Who receives alerts, who can change configuration, and who signs each pilot gate? | Project owner / before deployment |
| Q-09 | If a dedicated counter is needed, which currently supported regional model/revision and warranty channel will be purchased? | Procurement / after failed current-camera gate |

## 18. Product decisions recorded

| Decision | Reason |
|---|---|
| Keep the present CCTV/NVR system for security recording | Analytics must add business insight without disrupting proven CCTV functions. |
| Pilot existing camera first | It is the lowest-cost way to obtain evidence; the stream appears potentially usable but is not yet validated. |
| Design adapters for both RTSP CV and Hikvision ISAPI | Business services should not depend on one sensor type or camera purchase. |
| Use one store and one entrance for P0 | Accuracy and metric semantics must be stable before multiplying operational complexity. |
| Use responsive web + WhatsApp, not a native mobile app | It covers owner and manager workflows with less build and maintenance cost. |
| Keep video local and cloud data anonymous | Minimizes privacy/security exposure and bandwidth while supporting the required metrics. |
| Expose coverage and quality with every KPI | Missing data must never be mistaken for zero traffic or genuine performance. |

## 19. Related documents to create

- Existing-System Audit and entrance camera audit card

- Camera Compatibility & Accuracy Research Plan

- Metric & Data Dictionary

- Privacy & Security Assessment

- Technical Requirements / Architecture Document

- Data & API Contract

- UX Specification

- Build Plan & Backlog

- Verification Plan and Camera Accuracy Worksheet

- Deployment & Rollback Plan

- Operations Runbook and Store Rollout Checklist

## 20. References

> Internal evidence: BCH Store Analytics planning repository; 43 NVR photographs and 15 Hik-Connect screenshots supplied on 11 August 2026. Sensitive identifiers were reviewed but intentionally not reproduced.

> Hikvision dual-lens people-counting camera datasheet (legacy family): DS-2CD6825G0/C series PDF

> Hikvision newer B-revision datasheet: DS-2CD6825G0/C-IS(B) PDF

> Hikvision technology-partner integration reference: People Counting Camera Integration

## Appendix A — Pilot sign-off checklist

| Check | Owner | Status / evidence |
|---|---|---|
| Entrance channel and camera model confirmed | Installer | □ Pending |
| Mounting/doorway measurements and reference frames captured | Installer | □ Pending |
| India-local time and NTP verified after approved change | Installer | □ Pending |
| Metric & Data Dictionary approved | Business owner | □ Pending |
| Camera prototype gate passed | Product + business | □ Pending |
| Persistence, idempotency, outage, and restart tests passed | Technical owner | □ Pending |
| Zoho reconciliation approved | Business owner | □ Pending |
| Security/privacy review approved | Security/privacy owner | □ Pending |
| UAT and rollback rehearsal passed | Project owner | □ Pending |
| Seven-day shadow period passed | Project owner | □ Pending |
