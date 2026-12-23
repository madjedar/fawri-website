const DEFAULT_CLOUD_URL = "https://web-production-3257b4bf.up.railway.app";
const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

function json(payload, status = 200) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
    },
  });
}

export async function onRequestPost(context) {
  let body;
  try {
    body = await context.request.json();
  } catch (_) {
    return json({ detail: "Invalid JSON body." }, 400);
  }

  const email = String((body && body.email) || "").trim().toLowerCase();
  const note = String((body && body.note) || "").trim().slice(0, 300);
  if (!email || email.length > 180 || !EMAIL_RE.test(email)) {
    return json({ detail: "Please enter a valid email address." }, 400);
  }

  const cloudUrl = String((context.env && context.env.FAWRI_CLOUD_URL) || DEFAULT_CLOUD_URL)
    .trim()
    .replace(/\/+$/, "");

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 10000);
  try {
    const resp = await fetch(`${cloudUrl}/api/waitlist`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, source: "website", note }),
      signal: controller.signal,
    });
    const ct = resp.headers.get("content-type") || "";
    const data = ct.includes("application/json") ? await resp.json() : {};
    if (!resp.ok) {
      return json({ detail: String(data.detail || "Request failed.") }, resp.status);
    }
    return json(data, 200);
  } catch (_) {
    return json({ detail: "Waitlist server is temporarily offline. Please try again soon." }, 503);
  } finally {
    clearTimeout(timer);
  }
}
