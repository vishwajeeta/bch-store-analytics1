import { addCounts } from "../../../../lib/store";
import { authDevice } from "../../../../lib/auth";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

export async function POST(req) {
  const auth = authDevice(req);
  if (!auth.ok) return Response.json({ error: auth.error }, { status: auth.status });

  const body = await req.json().catch(() => null);
  const list = Array.isArray(body) ? body : body?.events;
  if (!Array.isArray(list)) return Response.json({ error: "expected an array of events" }, { status: 400 });
  if (list.length > 1000) return Response.json({ error: "batch too large (max 1000)" }, { status: 413 });

  try {
    const { accepted, duplicates, rejected } = await addCounts(list, { storeId: auth.storeId });
    // Rejections are reported, never silently dropped (DAT-002).
    return Response.json({
      ok: true,
      store_id: auth.storeId,
      accepted,
      duplicates,
      rejected: rejected.length,
      rejected_reasons: rejected.slice(0, 20).map((r) => r.why),
    });
  } catch (err) {
    console.error("counts ingest failed", err);
    // 5xx, so the agent keeps the batch queued and retries (CAM-007).
    return Response.json({ error: "ingest failed" }, { status: 503 });
  }
}
