import { humanAuthConfigured } from "../../lib/auth";

export const dynamic = "force-dynamic";

const wrap = { maxWidth: 380, margin: "12vh auto", padding: "0 20px" };
const box = { background: "#1b1e1b", border: "1px solid #2c302c", borderRadius: 14, padding: 24 };
const input = {
  width: "100%", padding: "11px 12px", borderRadius: 9, border: "1px solid #2c302c",
  background: "#0f1211", color: "#eef0ec", fontSize: 15, boxSizing: "border-box",
};
const button = {
  width: "100%", marginTop: 12, padding: "11px 12px", borderRadius: 9, border: 0,
  background: "#ff6a3d", color: "#160b06", fontSize: 15, fontWeight: 700, cursor: "pointer",
};

export default async function Login({ searchParams }) {
  const params = await searchParams;
  const configured = humanAuthConfigured();

  return (
    <main style={wrap}>
      <div style={{ fontSize: 13, color: "#ff6a3d", fontWeight: 700, letterSpacing: "0.14em", textTransform: "uppercase" }}>
        Bharath Cycle Hub
      </div>
      <h1 style={{ fontSize: 24, margin: "6px 0 18px" }}>Store Analytics</h1>

      {configured ? (
        <form style={box} method="post" action="/api/auth/login">
          <label style={{ fontSize: 12, color: "#828881", fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.08em" }}>
            Password
          </label>
          <input style={{ ...input, marginTop: 8 }} type="password" name="password" autoFocus required />
          <button style={button} type="submit">Sign in</button>
          {params?.e ? (
            <p style={{ color: "#e2796b", fontSize: 13, marginBottom: 0 }}>Wrong password.</p>
          ) : null}
        </form>
      ) : (
        <div style={box}>
          <p style={{ margin: 0, fontWeight: 700 }}>Setup required</p>
          <p style={{ color: "#a9afa6", fontSize: 14, lineHeight: 1.55 }}>
            This dashboard shows business data, so it refuses to serve anything until authentication is
            configured. Set both environment variables, then redeploy:
          </p>
          <pre style={{ background: "#0f1211", border: "1px solid #2c302c", borderRadius: 9, padding: 12, fontSize: 12, overflowX: "auto" }}>
{`SESSION_SECRET=<32+ random chars>
DASHBOARD_PASSWORD=<owner password>`}
          </pre>
          <p style={{ color: "#828881", fontSize: 12, margin: 0 }}>
            Failing closed is deliberate — see docs/findings-2026-08-01.md §C.
          </p>
        </div>
      )}
    </main>
  );
}
