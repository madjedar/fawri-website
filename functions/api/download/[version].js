import { fetchReleases, jsonResponse } from "../../_shared/github_releases.js";

export async function onRequestGet(context) {
  const ver = String(context.params.version || "").replace(/^v/i, "").trim();
  const releases = await fetchReleases(context);
  const match = releases.find((r) => r.version === ver);
  if (!match || !match.download_url) {
    return jsonResponse({ detail: `Version v${ver} not found.` }, 404, 0);
  }
  return Response.redirect(match.download_url, 302);
}
