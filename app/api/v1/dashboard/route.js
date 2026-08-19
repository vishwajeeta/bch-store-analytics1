import { dashboard } from "../../../../lib/store";
import { verifySession, SESSION_COOKIE } from "../../../../lib/auth";
import { businessDate } from "../../../../lib/time";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

// findings-2026-08-01 C1: this route used to be a bare GET with no auth, so anyone with the
// URL read BCH's footfall, bill count and conversion. It is now session-only (UI-001).
export async function GET(req) {
  const token = req.cookies?.get?.(SESSION_COOKIE)?.value;
  const session = await verifySession(token);
  if (!session) return Response.json({ error: "unauthorized" }, { status: 401 });

  const url = new URL(req.url);
  const storeId = url.searchParams.get("store") || process.env.DEFAULT_STORE_ID || "store-1";
  const date = url.searchParams.get("date") || businessDate();
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) {
    return Response.json({ error: "date must be YYYY-MM-DD" }, { status: 400 });
  }

  try {
    return Response.json(await dashboard({ storeId, date }));
  } catch (err) {
    console.error("dashboard query failed", err);
    return Response.json({ error: "dashboard unavailable" }, { status: 503 });
  }
}
