import { fetchReleases, jsonResponse } from "../../_shared/github_releases.js";

export async function onRequestGet(context) {
  const url = new URL(context.request.url);
  const channel = (url.searchParams.get("channel") || "").trim().toLowerCase();
  const releases = await fetchReleases(context);
  const filtered = channel ? releases.filter((r) => r.channel === channel) : releases;
  const latest = filtered.find((r) => r.is_latest) || filtered[0];
  if (!latest) return jsonResponse({ detail: "No releases published yet." }, 404, 0);
  return jsonResponse(latest, 200, 120);
}
