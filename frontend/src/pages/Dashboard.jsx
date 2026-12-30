// What needs you now, and where the latest post is in the pipeline.
import { Plus } from "lucide-react";
import { Link, useNavigate } from "react-router";

import StatusBadge from "../components/StatusBadge.jsx";
import TeamBoard from "../components/TeamBoard.jsx";
import { Button, Empty, Loading, Notice, PageHeader, Panel, Section } from "../components/ui.jsx";
import { useAsync } from "../hooks/useAsync.js";
import { usePolling } from "../hooks/usePolling.js";
import { api } from "../services/api.js";
import { ACTIVE_STATUSES, jobTitle, money, number, platformList, timeAgo } from "../services/format.js";

export default function Dashboard() {
  const navigate = useNavigate();
  const { data, error, loading, reload } = useAsync(async () => {
    const [jobs, agents, usage, providers] = await Promise.all([api.jobs(), api.agents(), api.usage(), api.providers()]);
    return { jobs, agents: agents.agents, usage, providers };
  });
  const latest = data?.jobs?.[0];
  usePolling(() => reload({ quiet: true }), 4000, Boolean(latest && ACTIVE_STATUSES.has(latest.status)));

  if (loading) return <Loading />;
  if (error) return <Notice tone="error">{error.message}</Notice>;

  const waiting = data.jobs.filter((j) => j.status === "awaiting_approval");
  const ready = data.providers.filter((p) => p.configured);
  const spend = Object.values(data.usage.by_provider).reduce((sum, p) => sum + (p.cost_usd || 0), 0);

  return (
    <>
      <PageHeader title="Dashboard">
        <Button variant="primary" onClick={() => navigate("/pipeline?new=1")}>
          <Plus aria-hidden className="size-4" /> New post
        </Button>
      </PageHeader>

      {ready.length === 0 && (
        <Notice tone="info" className="mb-6">
          No AI models are connected yet, so the agents can't write or edit. Add API keys to <code>backend/.env</code>, then check them on the{" "}
          <Link className="underline" to="/settings">Settings</Link> page.
        </Notice>
      )}

      <Section title={waiting.length ? `${waiting.length} ${waiting.length === 1 ? "post is" : "posts are"} waiting for you` : "Waiting for you"}>
        {waiting.length === 0 ? (
          <Empty title="Nothing to review right now">Finished posts land here. Nothing is posted until you approve it.</Empty>
        ) : (
          <Panel className="divide-y divide-line">
            {waiting.map((job) => (
              <div key={job.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
                <div className="min-w-0">
                  <p className="truncate font-semibold">{jobTitle(job)}</p>
                  <p className="text-[13px] text-muted">For {platformList(job.platforms)}, finished {timeAgo(job.updated_at)}</p>
                </div>
                <Button variant="approve" onClick={() => navigate(`/approval?job=${job.id}`)}>Review</Button>
              </div>
            ))}
          </Panel>
        )}
      </Section>

      <Section
        title="Latest post"
        action={latest && <Link to={`/pipeline/${latest.id}`} className="text-[14px] text-muted hover:text-text">Open in Pipeline</Link>}
      >
        {latest ? (
          <>
            <div className="mb-3 flex flex-wrap items-center gap-3">
              <p className="font-semibold">{jobTitle(latest)}</p>
              <StatusBadge status={latest.status} />
              <span className="text-[13px] text-muted">{latest.history.at(-1)?.note}</span>
            </div>
            <TeamBoard agents={data.agents} log={latest.state.agent_log} working={ACTIVE_STATUSES.has(latest.status)} />
          </>
        ) : (
          <Empty title="No posts yet">
            Start one with <strong>New post</strong>. You can give a topic or let the Researcher team pick one.
          </Empty>
        )}
      </Section>

      <div className="grid gap-8 lg:grid-cols-[2fr_1fr]">
        <Section title="Recent posts" className="mb-0">
          {data.jobs.length === 0 ? (
            <p className="text-muted">Posts you start show up here.</p>
          ) : (
            <Panel className="divide-y divide-line">
              {data.jobs.slice(0, 8).map((job) => (
                <Link key={job.id} to={`/pipeline/${job.id}`} className="flex items-center justify-between gap-3 px-4 py-2.5 hover:bg-raised">
                  <span className="min-w-0 truncate">{jobTitle(job)}</span>
                  <span className="flex shrink-0 items-center gap-3">
                    <span className="hidden text-[13px] text-faint sm:inline">{timeAgo(job.updated_at)}</span>
                    <StatusBadge status={job.status} />
                  </span>
                </Link>
              ))}
            </Panel>
          )}
        </Section>

        <Section title="AI models" className="mb-0">
          <Panel className="p-4">
            <dl className="grid grid-cols-2 gap-4">
              <div>
                <dt className="text-[13px] text-muted">Connected</dt>
                <dd className="condensed tabular text-[26px] font-bold">{ready.length}<span className="text-[16px] text-faint">/{data.providers.length}</span></dd>
              </div>
              <div>
                <dt className="text-[13px] text-muted">Calls so far</dt>
                <dd className="condensed tabular text-[26px] font-bold">{number(data.usage.calls)}</dd>
              </div>
            </dl>
            <p className="mt-3 text-[13px] text-muted">
              Estimated spend: {spend ? money(spend) : "add a price table (LLM_PRICES_FILE) to see costs"}.
            </p>
            <Link to="/analytics" className="mt-3 inline-block text-[14px] text-muted hover:text-text">See usage by agent</Link>
          </Panel>
        </Section>
      </div>
    </>
  );
}
