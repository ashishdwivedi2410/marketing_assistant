// Every post and where it is: the team board, its history, and what the agents produced.
import { Plus } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";

import MediaPreview from "../components/MediaPreview.jsx";
import NewJobForm from "../components/NewJobForm.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import TeamBoard from "../components/TeamBoard.jsx";
import { Button, Empty, Loading, Notice, PageHeader, Panel, Section } from "../components/ui.jsx";
import { useAsync } from "../hooks/useAsync.js";
import { usePolling } from "../hooks/usePolling.js";
import { api } from "../services/api.js";
import { ACTIVE_STATUSES, STATUS, dateTime, jobTitle, number, platformList, timeAgo } from "../services/format.js";

const TABS = ["Script", "Scenes", "Research", "Agent log"];

export default function Pipeline() {
  const { jobId } = useParams();
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const creating = params.get("new") === "1";
  const [filter, setFilter] = useState("");

  const list = useAsync(() => api.jobs(filter || undefined), [filter]);
  const agents = useAsync(() => api.agents().then((r) => r.agents));
  const anyActive = list.data?.some((j) => ACTIVE_STATUSES.has(j.status));
  usePolling(() => list.reload({ quiet: true }), 4000, Boolean(anyActive));

  return (
    <>
      <PageHeader title="Pipeline" description="Each post moves through six teams, then waits for your approval.">
        <Button variant="primary" onClick={() => setParams({ new: "1" })}>
          <Plus aria-hidden className="size-4" /> New post
        </Button>
      </PageHeader>

      {creating && (
        <Panel className="mb-8 p-5">
          <h2 className="mb-4 text-[19px]">New post</h2>
          <NewJobForm onCreated={(job) => { list.reload({ quiet: true }); navigate(`/pipeline/${job.id}`); }} onCancel={() => setParams({})} />
        </Panel>
      )}

      <div className="grid gap-8 xl:grid-cols-[300px_1fr]">
        <aside>
          <label className="mb-3 flex flex-col gap-1.5 text-[14px]">
            <span className="sr-only">Show</span>
            <select value={filter} onChange={(e) => setFilter(e.target.value)}>
              <option value="">All posts</option>
              {Object.entries(STATUS).map(([key, { label }]) => <option key={key} value={key}>{label}</option>)}
            </select>
          </label>
          {list.loading ? <Loading /> : list.error ? <Notice tone="error">{list.error.message}</Notice> : list.data.length === 0 ? (
            <Empty title="No posts here">Start one with New post.</Empty>
          ) : (
            <ul className="flex flex-col gap-1">
              {list.data.map((job) => (
                <li key={job.id}>
                  <Link
                    to={`/pipeline/${job.id}`}
                    aria-current={job.id === jobId ? "page" : undefined}
                    className={`flex flex-col gap-1 rounded-md px-3 py-2.5 ${job.id === jobId ? "bg-raised" : "hover:bg-panel"}`}
                  >
                    <span className="truncate font-semibold">{jobTitle(job)}</span>
                    <span className="flex items-center justify-between gap-2">
                      <span className="text-[13px] text-faint">{timeAgo(job.created_at)}</span>
                      <StatusBadge status={job.status} />
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </aside>

        <div className="min-w-0">
          {jobId ? <JobDetail key={jobId} jobId={jobId} agents={agents.data || []} onChange={() => list.reload({ quiet: true })} /> : (
            <Empty title="Pick a post">Choose a post on the left to see every agent's progress and output.</Empty>
          )}
        </div>
      </div>
    </>
  );
}

function JobDetail({ jobId, agents, onChange }) {
  const navigate = useNavigate();
  const { data: job, error, loading, reload } = useAsync(() => api.job(jobId), [jobId]);
  const [tab, setTab] = useState(TABS[0]);
  const working = job && ACTIVE_STATUSES.has(job.status);
  usePolling(async () => { await reload({ quiet: true }); onChange(); }, 3000, Boolean(working));

  if (loading) return <Loading />;
  if (error) return <Notice tone="error">{error.message}</Notice>;
  const state = job.state;
  const last = job.history.at(-1);

  return (
    <article>
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="condensed text-[26px]">{jobTitle(job)}</h2>
          <p className="text-[14px] text-muted">For {platformList(job.platforms)}. Started {dateTime(job.created_at)}.</p>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge status={job.status} />
          {job.status === "awaiting_approval" && <Button variant="approve" onClick={() => navigate(`/approval?job=${job.id}`)}>Review</Button>}
        </div>
      </div>

      {last?.note && (
        <Notice tone={job.status === "failed" ? "error" : "info"} className="mb-5">
          {last.note}
          {job.status === "waiting_for_agents" && " Set AI_AGENTS_PATH in backend/.env to the ai-agents folder."}
        </Notice>
      )}

      <TeamBoard agents={agents} log={state.agent_log} working={working} detailed />

      <div className="mt-8 grid gap-8 lg:grid-cols-[1fr_220px]">
        <div className="min-w-0">
          <div role="tablist" className="mb-4 flex gap-1 border-b border-line">
            {TABS.map((t) => (
              <button key={t} role="tab" type="button" aria-selected={tab === t} onClick={() => setTab(t)}
                      className={`-mb-px border-b-2 px-3 py-2 text-[14px] ${tab === t ? "border-text font-semibold" : "border-transparent text-muted hover:text-text"}`}>
                {t}
              </button>
            ))}
          </div>
          {tab === "Script" && <ScriptTab state={state} />}
          {tab === "Scenes" && <ScenesTab plan={state.scene_plan} />}
          {tab === "Research" && <ResearchTab state={state} />}
          {tab === "Agent log" && <LogTab log={state.agent_log} />}
        </div>

        <div className="flex flex-col gap-6">
          {state.final_video && <MediaPreview jobId={job.id} mediaKey="final_video" label="Finished video" />}
          <Section title="History" className="mb-0">
            <ol className="flex flex-col gap-3 border-l border-line pl-4">
              {[...job.history].reverse().map((step, i) => (
                <li key={i} className="text-[13px]">
                  <p className="font-semibold">{STATUS[step.status]?.label || step.status}</p>
                  <p className="text-muted">{step.note}</p>
                  <p className="text-faint">{dateTime(step.at)}</p>
                </li>
              ))}
            </ol>
          </Section>
        </div>
      </div>
    </article>
  );
}

function Block({ label, children }) {
  return (
    <div className="mb-5">
      <h3 className="mb-1.5 text-[14px] text-muted">{label}</h3>
      {children}
    </div>
  );
}

function ScriptTab({ state }) {
  const final = state.script_final;
  const draft = state.script_draft;
  if (!final && !draft) return <p className="text-muted">The Script & Hook team hasn't written anything yet.</p>;
  return (
    <div className="max-w-[68ch]">
      {final?.hook && <Block label="Opening line"><p className="condensed text-[22px] font-bold">{final.hook}</p></Block>}
      <Block label="Script"><p className="whitespace-pre-line">{final?.script || draft?.script}</p></Block>
      {state.post_caption && <Block label="Caption"><p>{state.post_caption}</p></Block>}
      {state.hashtags?.length > 0 && <Block label="Hashtags"><p className="text-muted">{state.hashtags.join(" ")}</p></Block>}
      {state.script_score && (
        <Block label="Editor's score">
          <p><span className="tabular font-semibold">{state.script_score.score}/10</span>{state.script_score.feedback?.length > 0 && `: ${state.script_score.feedback.join("; ")}`}</p>
        </Block>
      )}
      {state.fact_check_report?.claims?.length > 0 && (
        <Block label="Fact check">
          <ul className="flex flex-col gap-1 text-[14px]">
            {state.fact_check_report.claims.map((c, i) => (
              <li key={i}><span className={c.verdict === "supported" ? "text-t6" : "text-t2"}>{c.verdict}</span>: {c.claim}</li>
            ))}
          </ul>
        </Block>
      )}
    </div>
  );
}

function ScenesTab({ plan }) {
  if (!plan?.scenes) return <p className="text-muted">The Video Gen team hasn't planned the scenes yet.</p>;
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-[14px]">
        <thead className="text-[13px] text-muted">
          <tr><th className="py-2 pr-4 font-normal">Time</th><th className="py-2 pr-4 font-normal">Shot</th><th className="py-2 pr-4 font-normal">Voiceover</th><th className="py-2 font-normal">On screen</th></tr>
        </thead>
        <tbody className="divide-y divide-line">
          {plan.scenes.map((s) => (
            <tr key={s.id} className="align-top">
              <td className="tabular py-2 pr-4 whitespace-nowrap text-muted">{s.start.toFixed(1)}–{s.end.toFixed(1)}s</td>
              <td className="py-2 pr-4">{s.shot}</td>
              <td className="py-2 pr-4">{s.voiceover}</td>
              <td className="py-2 text-muted">{s.on_screen_text}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ResearchTab({ state }) {
  const ranked = state.ranked_topics || [];
  const trends = state.trend_candidates?.topics || [];
  const xWatch = state.competitor_x_posts || {};
  const xPosts = xWatch.posts || [];
  if (!ranked.length && !trends.length && !xPosts.length) return <p className="text-muted">The Researcher team hasn't reported yet.</p>;
  return (
    <div className="max-w-[72ch]">
      {ranked.length > 0 && (
        <Block label="Topics, best first">
          <ol className="flex flex-col gap-2">
            {ranked.map((t, i) => (
              <li key={i}><span className="font-semibold">{t.topic}</span> <span className="tabular text-muted">({t.score}/10)</span><br /><span className="text-[14px] text-muted">{t.angle || t.reason}</span></li>
            ))}
          </ol>
        </Block>
      )}
      {trends.length > 0 && (
        <Block label="Rising now">
          <ul className="flex flex-col gap-1.5 text-[14px]">
            {trends.map((t, i) => <li key={i}><span className="font-semibold">{t.topic}</span>: {t.why}</li>)}
          </ul>
        </Block>
      )}
      {xPosts.length > 0 && (
        <Block label="Competitors on X, last 24 hours">
          {xWatch.summary && <p className="mb-3 text-[14px]">{xWatch.summary}</p>}
          <ul className="flex flex-col gap-2.5 text-[14px]">
            {xPosts.map((p, i) => (
              <li key={i}>
                <a href={p.url} target="_blank" rel="noreferrer" className="font-semibold hover:underline">@{p.account}</a>{" "}
                <span className="tabular text-muted">{number(p.views)} views, {number(p.likes)} likes</span>
                <br />
                <span className="text-muted">{p.text}</span>
                {p.why_it_works && <><br /><span className="text-faint">{p.why_it_works}</span></>}
              </li>
            ))}
          </ul>
        </Block>
      )}
    </div>
  );
}

function LogTab({ log = [] }) {
  if (!log.length) return <p className="text-muted">No agent has run yet.</p>;
  return (
    <ol className="flex flex-col divide-y divide-line text-[14px]">
      {[...log].reverse().map((entry, i) => (
        <li key={i} className="flex flex-wrap items-baseline gap-x-3 py-2">
          <span className={`font-semibold ${entry.ok ? "" : "text-danger"}`}>{entry.agent.replace(/_agent$/, "").replace(/_/g, " ")}</span>
          <span className="tabular text-[13px] text-faint">{entry.seconds}s</span>
          <span className="basis-full text-muted sm:basis-auto">{entry.ok ? entry.note : entry.error}</span>
        </li>
      ))}
    </ol>
  );
}
