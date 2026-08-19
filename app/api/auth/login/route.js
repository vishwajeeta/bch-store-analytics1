import { checkPassword, mintSession, humanAuthConfigured, SESSION_COOKIE } from "../../../../lib/auth";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

export async function POST(req) {
  if (!humanAuthConfigured()) {
    return Response.json(
      { error: "dashboard auth not configured: set SESSION_SECRET and DASHBOARD_PASSWORD" },
      { status: 503 }
    );
  }

  const form = await req.formData().catch(() => null);
  // Trimmed: the field is type=password, so a stray space picked up while copy-pasting is
  // invisible and reads to the user as "the password is wrong". It cost a real sign-in.
  const password = String(form?.get("password") ?? "").trim();
  if (!checkPassword(password)) {
    return Response.redirect(new URL("/login?e=1", req.url), 303);
  }

  const token = await mintSession("owner");
  // Built by hand rather than with Response.redirect(): that helper returns a response whose
  // headers are immutable, so appending Set-Cookie to it throws TypeError at runtime.
  const secure = req.headers.get("x-forwarded-proto") === "https" || new URL(req.url).protocol === "https:";
  return new Response(null, {
    status: 303,
    headers: {
      location: new URL("/", req.url).toString(),
      "set-cookie":
        `${SESSION_COOKIE}=${token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=${12 * 60 * 60}` +
        (secure ? "; Secure" : ""),
    },
  });
}
