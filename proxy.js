import { NextResponse } from "next/server";
import { verifySession, SESSION_COOKIE } from "./lib/auth";

// Deny by default. Anything not explicitly public requires a valid session.
// The device endpoints (/api/v1/counts, /api/v1/heartbeat) carry their own API-key auth
// and are excluded from the matcher rather than being left open by accident.
//
// Next 16 renamed the `middleware` file convention to `proxy`; it always runs on Node.js.
export async function proxy(req) {
  const session = await verifySession(req.cookies.get(SESSION_COOKIE)?.value);
  if (session) return NextResponse.next();

  if (req.nextUrl.pathname.startsWith("/api/")) {
    return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  }
  const url = req.nextUrl.clone();
  url.pathname = "/login";
  url.search = "";
  return NextResponse.redirect(url);
}

export const config = {
  matcher: [
    "/",
    "/api/v1/dashboard/:path*",
  ],
};
