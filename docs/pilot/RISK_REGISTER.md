# RISK REGISTER (Pre-Mortem) — BCH Store Analytics Pilot
Assume it failed. Here is why, and how each is killed. Pairs with [TRD.md](TRD.md) §5.

| # | Risk | Likelihood (raw) | Impact | Mitigation | After mitigation |
|---|------|:---:|:---:|-----------|:---:|
| 1 | Cloud can't reach camera (NAT / dynamic IP) | High | Fatal | Edge agent talks camera locally; **pushes outbound** over HTTPS. No port-forward. | Low |
| 2 | Net / power cut → data loss | High | High | Local **SQLite buffer** syncs on reconnect; laptop **battery = UPS**. | Low |
| 3 | Silent death (agent stops, nobody knows) | High | Fatal | **Heartbeat 60s** → watchdog → **phone alert** on 5-min gap. | Low |
| 4 | No owner → rots in 2 weeks | High | Fatal | **Named owner** checks health dashboard daily (see BUILD_PLAN). | Low |
| 5 | Group miscount (75% customers = kids+parents) | High | Med | Top-down angle + tracking; **guard refiner** measures group ratio 1 wk → bake factor. | Med |
| 6 | Camera angled, not top-down → occlusion | Med | Med | Owner re-angles top-down (confirmed). Add ₹5k top-down cam only if needed. | Low |
| 7 | Laptop sleeps / not auto-start | Med | High | Disable sleep + lid-sleep; **auto-start on boot**; battery bridges cuts. | Low |
| 8 | Zoho token expiry / noisy join | Med | Med | OAuth **refresh token**; coarse daily metric first (entries vs invoices); idempotent ids. | Low |
| 9 | Laptop too weak for CV | Med | Med | Use YOLOv8**n** (nano) on sub-stream 640px; 1 door needs only ~5–10 fps. Verify in Phase 1. | Low |
| 10 | Wrong tool as brain (tab/DVR) | Low | High | Brain = laptop only. Tab = front-end. CP Plus basic DVR = security only. Written in scope. | Low |
| 11 | Pilot works, scale collapses | Med | High | Identical edge package per store + fleet health dashboard + config-as-code. | Med |
| 12 | Privacy / legal (if face added) | Low now | High | **No face / no demographics.** Anonymous line-cross only. Repeat = Zoho phone. | Low |

## Meta-lesson
The pipe is a chain: `camera → laptop → cloud → Zoho → phone`. One silent break kills all. The whole design exists to make breaks **loud** (heartbeat) and **recoverable** (buffer). Ship the 3 non-negotiables or don't start.
