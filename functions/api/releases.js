import { fetchReleases, jsonResponse } from "../_shared/github_releases.js";

export async function onRequestGet(context) {
  const releases = await fetchReleases(context);
  return jsonResponse({ releases }, 200, 120);
}
