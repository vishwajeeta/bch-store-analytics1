import { beat } from "../../../../lib/store";
import { authDevice } from "../../../../lib/auth";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

export async function POST(req) {
  // Previously unauthenticated: anyone could forge "the counter is alive" and hide an
  // outage from the owner. That is the alert path, so it is authenticated like ingest.
  const auth = authDevice(req);
  if (!auth.ok) return Response.json({ error: auth.error }, { status: auth.status });

  const b = (await req.json().catch(() => ({}))) || {};
  try {
    await beat({
      storeId: auth.storeId,
      agentId: b.agent_id || "agent-1",
      queueDepth: Number.isFinite(Number(b.queue_depth)) ? Number(b.queue_depth) : null,
      cameraOk: typeof b.camera_ok === "boolean" ? b.camera_ok : null,
      lastFrameTs: b.last_frame_ts ?? null,
      agentVersion: b.agent_version || null,
    });
    return Response.json({ ok: true, store_id: auth.storeId });
  } catch (err) {
    console.error("heartbeat failed", err);
    return Response.json({ error: "heartbeat failed" }, { status: 503 });
  }
}
