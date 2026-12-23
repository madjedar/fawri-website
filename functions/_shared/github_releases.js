const DEFAULT_REPO = "madjedar/fawri";

// Scrub provider/model tokens that must never appear in public marketing UI.
const _SCRUB_PATTERNS = [
  [/\bno\s+groq\s+key\b/gi, "no API key"],
  [/\bgemini\b|\bgroq\b|\bopenrouter\b|\bwhisper\b|\bgpt-oss\b|\bnemotron\b/gi, "Fawri Cloud"],
];

export function sanitizePublicCopy(text) {
  let out = String(text || "");
  for (const [re, repl] of _SCRUB_PATTERNS) {
    out = out.replace(re, repl);
  }
  return out.trim();
}

function stripMarkdown(block) {
  return block
    .replace(/\r/g, "")
    .split("\n")
    .map((line) => line.replace(/^[-*]\s+/, "").replace(/\*\*/g, "").replace(/`/g, "").trim())
    .filter((line) => line && !line.startsWith("#") && !/^download\s+fawri-setup-/i.test(line))
    .join(" · ");
}

function splitBilingualNotes(body) {
  const raw = String(body || "").replace(/\r/g, "");
  const withoutVerify = raw.split(/###\s*Verification/i)[0] || raw;
  const parts = withoutVerify.split(/###\s*العربية/i);
  const enRaw = parts[0] || "";
  const arRaw = parts[1] || "";
  return {
    notes_en: sanitizePublicCopy(stripMarkdown(enRaw)),
    notes_ar: sanitizePublicCopy(stripMarkdown(arRaw)),
  };
}

function extractSha256(asset, body) {
  if (asset && typeof asset.digest === "string" && asset.digest.startsWith("sha256:")) {
    return asset.digest.slice(7).trim().toLowerCase();
  }
  const m = String(body || "").match(/\b([a-f0-9]{64})\b/i);
  return m ? m[1].toLowerCase() : "";
}

function pickInstallerAsset(assets) {
  if (!Array.isArray(assets) || !assets.length) return null;
  return (
    assets.find((a) => /\.exe$/i.test(a.name || "")) ||
    assets.find((a) => /\.msi$/i.test(a.name || "")) ||
    assets.find((a) => /\.zip$/i.test(a.name || "")) ||
    assets[0]
  );
}

export function normalizeGitHubReleases(rawList) {
  if (!Array.isArray(rawList)) return [];
  const valid = rawList.filter((r) => r && !r.draft);
  const mapped = valid
    .map((r) => {
      const asset = pickInstallerAsset(r.assets);
      if (!asset || !asset.browser_download_url) return null;
      const version = String(r.tag_name || "").replace(/^v/i, "").trim();
      if (!version) return null;
      const sizeBytes = Number(asset.size || 0);
      const { notes_en, notes_ar } = splitBilingualNotes(r.body);
      const downloads = Array.isArray(r.assets)
        ? r.assets.reduce((acc, a) => acc + Number(a.download_count || 0), 0)
        : 0;
      return {
        version,
        channel: r.prerelease ? "beta" : "stable",
        os: "windows",
        file_name: String(asset.name || `Fawri-Setup-v${version}.exe`),
        external_url: String(asset.browser_download_url),
        download_url: String(asset.browser_download_url),
        size_bytes: sizeBytes,
        size_mb: sizeBytes ? Math.round((sizeBytes / (1024 * 1024)) * 100) / 100 : 0,
        sha256: extractSha256(asset, r.body),
        notes_en,
        notes_ar,
        release_date: String(r.published_at || "").slice(0, 10),
        downloads,
        is_latest: false,
      };
    })
    .filter(Boolean);

  if (mapped.length) {
    const firstStable = mapped.find((r) => r.channel === "stable");
    (firstStable || mapped[0]).is_latest = true;
  }
  return mapped;
}

export function buildStats(releases) {
  const total_releases = releases.length;
  const total_downloads = releases.reduce((acc, r) => acc + Number(r.downloads || 0), 0);
  const latest = releases.find((r) => r.is_latest) || releases[0] || null;
  return {
    total_releases,
    total_downloads,
    latest,
    admin_protected: false,
    managed_via: "github",
  };
}

export async function fetchReleases(context) {
  const { env, request } = context;
  const repo = (env && env.FAWRI_GITHUB_REPO) || DEFAULT_REPO;
  const apiUrl = `https://api.github.com/repos/${repo}/releases?per_page=20`;

  try {
    const resp = await fetch(apiUrl, {
      headers: {
        Accept: "application/vnd.github+json",
        "User-Agent": "fawri-website-cloudflare-pages",
      },
      cf: { cacheTtl: 300, cacheEverything: true },
    });
    if (resp.ok) {
      const raw = await resp.json();
      const normalized = normalizeGitHubReleases(raw);
      if (normalized.length) return normalized;
    }
  } catch (_) {
    // Fall back to bundled static releases.json
  }

  try {
    if (env && env.ASSETS) {
      const fallbackResp = await env.ASSETS.fetch(new URL("/releases.json", request.url));
      if (fallbackResp.ok) {
        const data = await fallbackResp.json();
        if (Array.isArray(data.releases)) return data.releases;
      }
    }
  } catch (_) {
    // Return empty array if fallback also fails
  }
  return [];
}

export function jsonResponse(payload, status = 200, maxAge = 60) {
  const cacheHeader =
    maxAge > 0 ? `public, max-age=${maxAge}` : "no-store, no-cache, must-revalidate, max-age=0";
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": cacheHeader,
    },
  });
}
