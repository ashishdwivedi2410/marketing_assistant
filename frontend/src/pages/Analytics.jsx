// What the AI models cost per agent, and how posts perform.
import { Empty, Loading, Notice, PageHeader, Panel, Section } from "../components/ui.jsx";
import { useAsync } from "../hooks/useAsync.js";
import { api } from "../services/api.js";
import { PLATFORMS, dateTime, money, number } from "../services/format.js";

function UsageTable({ rows, label }) {
  const sorted = Object.entries(rows).sort((a, b) => b[1].calls - a[1].calls);
  if (!sorted.length) return <p className="text-muted">No model calls yet.</p>;
  return (
    <Panel className="overflow-x-auto">
      <table className="tabular w-full text-left text-[14px]">
        <thead className="text-[13px] text-muted">
          <tr className="border-b border-line">
            <th className="px-4 py-2 font-normal">{label}</th>
            <th className="px-4 py-2 text-right font-normal">Calls</th>
            <th className="px-4 py-2 text-right font-normal">Failed</th>
            <th className="px-4 py-2 text-right font-normal">Tokens in</th>
            <th className="px-4 py-2 text-right font-normal">Tokens out</th>
            <th className="px-4 py-2 text-right font-normal">Cost</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {sorted.map(([name, r]) => (
            <tr key={name}>
              <td className="px-4 py-2">{name.replace(/_agent$/, "").replace(/_/g, " ")}</td>
              <td className="px-4 py-2 text-right">{number(r.calls)}</td>
              <td className={`px-4 py-2 text-right ${r.failed ? "text-danger" : "text-faint"}`}>{number(r.failed)}</td>
              <td className="px-4 py-2 text-right">{number(r.input_tokens)}</td>
              <td className="px-4 py-2 text-right">{number(r.output_tokens)}</td>
              <td className="px-4 py-2 text-right">{r.cost_usd ? money(r.cost_usd) : <span className="text-faint">n/a</span>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Panel>
  );
}

export default function Analytics() {
  const { data, error, loading } = useAsync(async () => {
    const [usage, posts, trends] = await Promise.all([api.usage(), api.postMetrics(), api.research("trend_candidates")]);
    return { usage, posts, trends };
  });
  if (loading) return <Loading />;
  if (error) return <Notice tone="error">{error.message}</Notice>;

  const latestTrends = data.trends.at(-1)?.data?.topics || [];
  const posts = [...data.posts].reverse();

  return (
    <>
      <PageHeader title="Analytics" description="Costs show once you add a price table (LLM_PRICES_FILE) in the backend." />

      <Section title="Post results">
        {posts.length ? (
          <Panel className="overflow-x-auto">
            <table className="tabular w-full text-left text-[14px]">
              <thead className="text-[13px] text-muted">
                <tr className="border-b border-line">
                  <th className="px-4 py-2 font-normal">Platform</th><th className="px-4 py-2 font-normal">Post</th>
                  <th className="px-4 py-2 text-right font-normal">Views</th><th className="px-4 py-2 text-right font-normal">Likes</th>
                  <th className="px-4 py-2 text-right font-normal">Comments</th><th className="px-4 py-2 font-normal">Measured</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {posts.map((p, i) => (
                  <tr key={i}>
                    <td className="px-4 py-2">{PLATFORMS[p.platform] || p.platform}</td>
                    <td className="max-w-[16ch] truncate px-4 py-2 text-muted">{p.post_id}</td>
                    <td className="px-4 py-2 text-right">{number(p.metrics.views)}</td>
                    <td className="px-4 py-2 text-right">{number(p.metrics.likes)}</td>
                    <td className="px-4 py-2 text-right">{number(p.metrics.comments)}</td>
                    <td className="px-4 py-2 text-muted">{dateTime(p.at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Panel>
        ) : (
          <Empty title="No results yet">The Analytics agent measures each post 1 hour, 24 hours and 7 days after it goes out.</Empty>
        )}
      </Section>

      <Section title="AI model use by agent"><UsageTable rows={data.usage.by_agent} label="Agent" /></Section>
      <Section title="AI model use by provider"><UsageTable rows={data.usage.by_provider} label="Provider" /></Section>

      <Section title="Latest rising topics">
        {latestTrends.length ? (
          <ul className="flex max-w-[72ch] flex-col gap-2">
            {latestTrends.map((t, i) => (
              <li key={i}><span className="font-semibold">{t.topic}</span> <span className="tabular text-muted">({t.trend_score}/10)</span><br /><span className="text-[14px] text-muted">{t.why}</span></li>
            ))}
          </ul>
        ) : <p className="text-muted">The Trends agent's findings appear here after a post runs.</p>}
      </Section>
    </>
  );
}
