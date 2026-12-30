// Small display helpers shared by the pages.

export const PLATFORMS = {
  youtube: "YouTube",
  instagram: "Instagram",
  tiktok: "TikTok",
  facebook: "Facebook",
  x: "X",
  linkedin: "LinkedIn",
  pinterest: "Pinterest",
};

export const STATUS = {
  queued: { label: "Queued", tone: "muted" },
  running: { label: "Agents working", tone: "active" },
  waiting_for_agents: { label: "Waiting for agents", tone: "muted" },
  awaiting_approval: { label: "Needs approval", tone: "attention" },
  changes_requested: { label: "Fixing", tone: "active" },
  approved: { label: "Approved", tone: "good" },
  scheduled: { label: "Scheduled", tone: "good" },
  publishing: { label: "Posting", tone: "active" },
  published: { label: "Posted", tone: "good" },
  rejected: { label: "Rejected", tone: "muted" },
  failed: { label: "Failed", tone: "bad" },
};

export const ACTIVE_STATUSES = new Set(["queued", "running", "changes_requested", "approved", "publishing"]);

export function jobTitle(job) {
  const state = job?.state || {};
  return state.post_title || state.script_draft?.title || job?.topic || state.niche || "Untitled post";
}

export function platformList(platforms = []) {
  return platforms.map((p) => PLATFORMS[p] || p).join(", ");
}

export function timeAgo(unixSeconds) {
  if (!unixSeconds) return "";
  const seconds = Math.round(Date.now() / 1000 - unixSeconds);
  if (seconds < 60) return "just now";
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} h ago`;
  return `${Math.round(hours / 24)} d ago`;
}

export function dateTime(value) {
  if (!value) return "";
  const date = typeof value === "number" ? new Date(value * 1000) : new Date(value);
  return date.toLocaleString(undefined, { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

export function money(value) {
  return value == null ? "n/a" : `$${value.toFixed(value < 1 ? 4 : 2)}`;
}

export function number(value) {
  return value == null ? "" : new Intl.NumberFormat().format(value);
}
