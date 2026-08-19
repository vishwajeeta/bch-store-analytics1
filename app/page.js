"use client";
import { useEffect, useState } from "react";

const card = { background: "#1b1e1b", border: "1px solid #2c302c", borderRadius: 14, padding: "18px 20px", flex: 1, minWidth: 150 };
const val = { fontSize: 40, fontWeight: 800, letterSpacing: "-0.02em", marginTop: 6 };
const lbl = { fontSize: 12, textTransform: "uppercase", letterSpacing: "0.08em", color: "#828881", fontWeight: 600 };
const note = { fontSize: 11, color: "#828881", marginTop: 6, lineHeight: 1.4 };
const banner = (bg, fg) => ({ background: bg, color: fg, borderRadius: 10, padding: "10px 14px", fontSize: 13, marginTop: 18, lineHeight: 1.5 });

// A metric that cannot be computed renders as "—" with the reason underneath.
// It never renders as 0. A hardcoded zero on a BCH dashboard once passed as a real
// statistic for weeks; docs/findings-2026-08-01.md and CHETAN.md §5 both ban it.
function Metric({ label, value, suffix = "", reason = null, accent = false }) {
  const missing = value == null;
  return (
    <div style={accent && !missing ? { ...card, borderColor: "#ff6a3d" } : card}>
      <div style={lbl}>{label}</div>
      <div style={accent && !missing ? { ...val, color: "#ff6a3d" } : val}>
        {missing ? "—" : `${value}${suffix}`}
      </div>
      {missing && reason ? <div style={note}>{reason}</div> : null}
    </div>
  );
}

export default function Page() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState(null);

  useEffect(() => {
    const load = () =>
      fetch("/api/v1/dashboard")
        .then(async (r) => {
          if (r.status === 401) { window.location.href = "/login"; return null; }
          if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || `HTTP ${r.status}`);
          return r.json();
        })
        .then((j) => { if (j) { setD(j); setErr(null); } })
        .catch((e) => setErr(e.message));
    load();
    const t = setInterval(load, 15000);
    return () => clearInterval(t);
  }, []);

  return (
    <main style={{ maxWidth: 1000, margin: "0 auto", padding: "40px 20px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
        <div>
          <div style={{ fontSize: 13, color: "#ff6a3d", fontWeight: 700, letterSpacing: "0.14em", textTransform: "uppercase" }}>
            Bharath Cycle Hub
          </div>
          <h1 style={{ fontSize: 30, margin: "6px 0 0" }}>Store Analytics</h1>
        </div>
        <span style={{ fontSize: 13, fontWeight: 700, padding: "6px 12px", borderRadius: 999, background: d?.online ? "#16351f" : "#3a1414", color: d?.online ? "#67c088" : "#e2796b" }}>
          {d ? (d.online ? "● COUNTER ONLINE" : "● COUNTER OFFLINE") : "…"}
        </span>
      </div>

      {err ? <div style={banner("#3a1414", "#e2796b")}>Dashboard unavailable: {err}</div> : null}

      {d && !d.durable ? (
        <div style={banner("#3a2a12", "#e0b464")}>
          <strong>Storage is volatile ({d.storage}).</strong> Counts are held in process memory and are lost on
          every restart or cold start. Set <code>DATABASE_URL</code> to make this durable — PRD-v1 DAT-003.
        </div>
      ) : null}

      <div style={{ display: "flex", gap: 14, marginTop: 20, flexWrap: "wrap" }}>
        <Metric label="Entered (IN)" value={d?.in} />
        <Metric label="Exited (OUT)" value={d?.out} />
        <Metric label="Bills (Zoho)" value={d?.bills} reason="Zoho connector not built (ANL-003)" />
        <Metric label="Conversion" value={d?.conversion} suffix="%" accent
                reason={d?.conversion_unavailable_reason} />
        <Metric label="Data coverage" value={d?.coverage_pct} suffix="%"
                reason={d?.coverage_unavailable_reason} />
      </div>

      <p style={{ color: "#828881", fontSize: 13, marginTop: 24, lineHeight: 1.6 }}>
        Store <strong>{d?.store_id || "…"}</strong> · business date <strong>{d?.date || "…"}</strong>{" "}
        ({d?.timezone || "…"}) · footfall basis <strong>{d?.footfall_basis || "…"}</strong> ·
        last heartbeat {d?.last_beat ? new Date(d.last_beat).toLocaleTimeString("en-IN", { timeZone: "Asia/Kolkata" }) : "never"} ·
        refreshes every 15s.
        <br />
        Coverage is observed heartbeat-minutes ÷ expected open minutes. Missing data is not zero traffic.
      </p>
    </main>
  );
}
