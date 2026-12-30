// Review finished posts. Nothing is posted until someone approves it here.
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router";

import MediaPreview from "../components/MediaPreview.jsx";
import { Button, Empty, Loading, Notice, PageHeader, Panel } from "../components/ui.jsx";
import { useAsync } from "../hooks/useAsync.js";
import { api } from "../services/api.js";
import { PLATFORMS, dateTime, jobTitle, timeAgo } from "../services/format.js";

export default function ApprovalDesk() {
  const [params, setParams] = useSearchParams();
  const queue = useAsync(() => api.approvalQueue());
  const [done, setDone] = useState(null);
  const selectedId = params.get("job") || queue.data?.[0]?.id;
  const selected = queue.data?.find((j) => j.id === selectedId);

  async function finished(message) {
    setDone(message);
    setParams({});
    await queue.reload({ quiet: true });
  }

  return (
    <>
      <PageHeader title="Approval desk" description="Watch the video, check the words, then approve, ask for changes, or reject." />
      {done && <Notice tone="success" className="mb-6">{done}</Notice>}

      {queue.loading ? <Loading /> : queue.error ? <Notice tone="error">{queue.error.message}</Notice> : !queue.data.length ? (
        <Empty title="All caught up">Posts appear here when the agents finish them.</Empty>
      ) : (
        <div className="grid gap-8 xl:grid-cols-[260px_1fr]">
          <ul className="flex flex-col gap-1" aria-label="Waiting for review">
            {queue.data.map((job) => (
              <li key={job.id}>
                <button type="button" onClick={() => { setDone(null); setParams({ job: job.id }); }}
                        aria-current={job.id === selectedId ? "true" : undefined}
                        className={`w-full rounded-md px-3 py-2.5 text-left ${job.id === selectedId ? "bg-raised" : "hover:bg-panel"}`}>
                  <span className="block truncate font-semibold">{jobTitle(job)}</span>
                  <span className="text-[13px] text-faint">finished {timeAgo(job.updated_at)}</span>
                </button>
              </li>
            ))}
          </ul>
          {selected ? <Review key={selected.id} job={selected} onDone={finished} /> : <Empty title="Pick a post to review" />}
        </div>
      )}
    </>
  );
}

function Review({ job, onDone }) {
  const pkg = job.state.review_package || {};
  const [mode, setMode] = useState(null); // "changes" | "reject"
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(null);
  const [error, setError] = useState(null);
  const [cover, setCover] = useState(0);
  const covers = job.state.cover_options || [];
  useEffect(() => setText(""), [mode]);

  async function act(action) {
    setBusy(action);
    setError(null);
    try {
      if (action === "approve") {
        await api.approve(job.id);
        await onDone(`Approved "${jobTitle(job)}". The Uploader posts it at its scheduled time.`);
      } else if (action === "changes") {
        await api.requestChanges(job.id, text);
        await onDone(`Changes requested. The agents are reworking "${jobTitle(job)}" and it will come back here.`);
      } else {
        await api.reject(job.id, text);
        await onDone(`Rejected "${jobTitle(job)}". It won't be posted.`);
      }
    } catch (err) {
      setError(err.message);
      setBusy(null);
    }
  }

  return (
    <article className="grid gap-8 lg:grid-cols-[minmax(240px,320px)_1fr]">
      <div className="flex flex-col gap-3">
        <MediaPreview jobId={job.id} mediaKey="final_video" label={`Video: ${jobTitle(job)}`} />
        {pkg.video?.seconds && <p className="tabular text-center text-[13px] text-muted">{Math.round(pkg.video.seconds)} seconds, 1080x1920</p>}
      </div>

      <div className="min-w-0 max-w-[70ch]">
        <h2 className="condensed text-[26px]">{pkg.title || jobTitle(job)}</h2>
        <p className="mt-3 whitespace-pre-line">{pkg.caption}</p>
        {pkg.hashtags?.length > 0 && <p className="mt-2 text-muted">{pkg.hashtags.join(" ")}</p>}

        <dl className="mt-6 grid gap-x-6 gap-y-3 sm:grid-cols-2">
          {Object.entries(pkg.schedule || {}).map(([platform, slot]) => (
            <div key={platform}>
              <dt className="text-[13px] text-muted">{PLATFORMS[platform] || platform}</dt>
              <dd>{dateTime(slot.at)}</dd>
              <dd className="text-[13px] text-faint">{slot.basis}</dd>
            </div>
          ))}
        </dl>

        {pkg.fact_check_flags?.length > 0 && (
          <Notice tone="info" className="mt-6">
            <p className="font-semibold text-text">The fact checker changed or flagged {pkg.fact_check_flags.length} claim{pkg.fact_check_flags.length > 1 ? "s" : ""}</p>
            <ul className="mt-1 list-disc pl-5">
              {pkg.fact_check_flags.map((c, i) => <li key={i}>{c.verdict}: {c.claim}</li>)}
            </ul>
          </Notice>
        )}

        {covers.length > 0 && (
          <div className="mt-6">
            <h3 className="mb-2 text-[14px] text-muted">Cover</h3>
            <div className="w-36"><MediaPreview jobId={job.id} mediaKey="cover_options" index={cover} kind="image" label="Cover image" /></div>
            {covers.length > 1 && (
              <div className="mt-2 flex gap-2">
                {covers.map((_, i) => <Button key={i} variant={i === cover ? "primary" : "secondary"} onClick={() => setCover(i)}>{i + 1}</Button>)}
              </div>
            )}
          </div>
        )}

        <Panel className="mt-8 p-4">
          {mode ? (
            <div className="flex flex-col gap-3">
              <label className="flex flex-col gap-1.5 text-[14px]">
                <span className="font-semibold">{mode === "changes" ? "What should change?" : "Why reject it?"}</span>
                <textarea rows={3} value={text} onChange={(e) => setText(e.target.value)} autoFocus
                          placeholder={mode === "changes" ? "e.g. Make the hook punchier and use a brighter cover" : "e.g. Off-brand topic"} />
              </label>
              <div className="flex flex-wrap gap-2">
                <Button variant={mode === "changes" ? "primary" : "danger"} busy={busy === mode} disabled={!text.trim()} onClick={() => act(mode)}>
                  {mode === "changes" ? "Send for changes" : "Reject post"}
                </Button>
                <Button variant="quiet" onClick={() => setMode(null)}>Cancel</Button>
              </div>
            </div>
          ) : (
            <div className="flex flex-wrap items-center gap-2">
              <Button variant="approve" busy={busy === "approve"} onClick={() => act("approve")}>Approve</Button>
              <Button onClick={() => setMode("changes")}>Request changes</Button>
              <Button variant="danger" onClick={() => setMode("reject")}>Reject</Button>
            </div>
          )}
          {error && <Notice tone="error" className="mt-3">{error}</Notice>}
        </Panel>
      </div>
    </article>
  );
}
