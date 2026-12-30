// What's going out and when, and what has already been posted.
import { Link } from "react-router";

import StatusBadge from "../components/StatusBadge.jsx";
import { Empty, Loading, Notice, PageHeader, Section } from "../components/ui.jsx";
import { useAsync } from "../hooks/useAsync.js";
import { api } from "../services/api.js";
import { PLATFORMS, jobTitle } from "../services/format.js";

function entries(jobs) {
  const rows = [];
  for (const job of jobs) {
    const posted = job.state.post_ids || {};
    for (const [platform, slot] of Object.entries(job.state.schedule || {})) {
      const post = posted[platform];
      if (!["approved", "scheduled", "published", "awaiting_approval"].includes(job.status)) continue;
      const at = post?.posted_at ? post.posted_at * 1000 : slot.unix * 1000;
      rows.push({ job, platform, at, posted: Boolean(post), url: post?.url, pending: job.status === "awaiting_approval" });
    }
  }
  return rows.sort((a, b) => a.at - b.at);
}

function byDay(rows) {
  const days = new Map();
  for (const row of rows) {
    const day = new Date(row.at).toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" });
    if (!days.has(day)) days.set(day, []);
    days.get(day).push(row);
  }
  return [...days.entries()];
}

function Day({ day, rows }) {
  return (
    <div className="grid gap-2 border-t border-line py-4 sm:grid-cols-[200px_1fr]">
      <h3 className="text-[15px]">{day}</h3>
      <ul className="flex flex-col gap-2">
        {rows.map((r) => (
          <li key={`${r.job.id}-${r.platform}`} className="flex flex-wrap items-center gap-x-4 gap-y-1">
            <span className="tabular w-14 text-muted">{new Date(r.at).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" })}</span>
            <span className="w-24 font-semibold">{PLATFORMS[r.platform] || r.platform}</span>
            <Link to={`/pipeline/${r.job.id}`} className="min-w-0 flex-1 truncate hover:underline">{jobTitle(r.job)}</Link>
            {r.posted ? (r.url ? <a href={r.url} target="_blank" rel="noreferrer" className="text-[14px] text-t6 hover:underline">View post</a> : <span className="text-[14px] text-t6">Posted</span>)
              : <StatusBadge status={r.pending ? "awaiting_approval" : "scheduled"} />}
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function Calendar() {
  const { data, error, loading } = useAsync(() => api.jobs());
  if (loading) return <Loading />;
  if (error) return <Notice tone="error">{error.message}</Notice>;

  const rows = entries(data);
  const now = Date.now();
  const upcoming = rows.filter((r) => !r.posted && r.at >= now - 60_000);
  const posted = rows.filter((r) => r.posted).reverse();

  return (
    <>
      <PageHeader title="Calendar" description="Posting times come from the Schedule agent. Posts waiting for approval are shown at their planned time." />
      <Section title="Coming up">
        {upcoming.length ? byDay(upcoming).map(([day, list]) => <Day key={day} day={day} rows={list} />) : (
          <Empty title="Nothing scheduled">Approved posts show up here at their posting time.</Empty>
        )}
      </Section>
      <Section title="Posted">
        {posted.length ? byDay(posted).map(([day, list]) => <Day key={day} day={day} rows={list} />) : <p className="text-muted">Nothing posted yet.</p>}
      </Section>
    </>
  );
}
