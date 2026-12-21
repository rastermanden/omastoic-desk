// Hardened Cloudflare Pages Function for OmaStoic Desk non-binding waitlist (D1 + Resend).
// Truth Gate Lock: paid_checkout_enabled MUST remain false until docs/physical-test-checklist.md passes.
export const PAID_CHECKOUT_ENABLED = false;

const ALLOWED_EDITIONS = new Set(["standard-walnut", "founders-brass"]);
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export async function onRequestPost(context) {
  const { request, env } = context;
  const cors = {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
  };

  let body;
  try {
    body = await request.json();
  } catch {
    return new Response(JSON.stringify({ error: "Invalid JSON body." }), { status: 400, headers: cors });
  }

  // Honeypot spam trap
  if (body.company_website && String(body.company_website).trim().length > 0) {
    return new Response(JSON.stringify({ ok: true, paid_checkout_enabled: PAID_CHECKOUT_ENABLED }), { status: 200, headers: cors });
  }

  const email = String(body.email || "").trim().toLowerCase();
  const edition = String(body.edition || "standard-walnut").trim();
  const notes = String(body.notes || "").trim().slice(0, 200);

  if (!EMAIL_RE.test(email) || email.length > 254) {
    return new Response(JSON.stringify({ error: "Please enter a valid email address." }), { status: 400, headers: cors });
  }
  if (!ALLOWED_EDITIONS.has(edition)) {
    return new Response(JSON.stringify({ error: "Invalid edition selected." }), { status: 400, headers: cors });
  }

  if (env && env.DB) {
    await env.DB.prepare(
      "INSERT INTO waitlist_signups (email, edition, notes) VALUES (?1, ?2, ?3) ON CONFLICT(email) DO UPDATE SET edition = excluded.edition, notes = excluded.notes"
    ).bind(email, edition, notes).run();
  }

  if (env && env.RESEND_API_KEY && env.WAITLIST_FROM_EMAIL) {
    await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: {
        "Authorization": `Bearer ${env.RESEND_API_KEY}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        from: env.WAITLIST_FROM_EMAIL,
        to: [email],
        subject: "OmaStoic Desk — You are on the Batch 01 Waitlist",
        text: `Thanks for reserving your spot for OmaStoic Desk (${edition}). No payment has been taken. We will notify you once Rev A physical prototypes pass full testing.`,
      }),
    });
  }

  return new Response(
    JSON.stringify({ ok: true, paid_checkout_enabled: PAID_CHECKOUT_ENABLED }),
    { status: 200, headers: cors }
  );
}
