// All 30 agents by team, with the AI model each one uses.
import { Link } from "react-router";

import { TEAMS } from "../components/teams.js";
import { Loading, Notice, PageHeader } from "../components/ui.jsx";
import { useAsync } from "../hooks/useAsync.js";
import { api } from "../services/api.js";

const PROVIDER_NAMES = { gpt: "GPT", claude: "Claude", gemini: "Gemini", perplexity: "Perplexity", grok: "Grok", runway: "Runway", veo: "Veo", kling: "Kling", "gpt-image": "GPT Image", "gemini-image": "Gemini Image" };
const KIND_WORDS = { text: "writes", image: "makes images", video: "makes video" };

function model(agent) {
  if (!agent.uses_llm) return "Uses tools, no AI model";
  const { provider, fallback, model: name } = agent.effective;
  const main = `${PROVIDER_NAMES[provider] || provider}${name ? ` (${name})` : ""}`;
  return fallback ? `${main}, then ${PROVIDER_NAMES[fallback] || fallback}` : main;
}

export default function Agents() {
  const { data, error, loading } = useAsync(() => api.agents());
  if (loading) return <Loading />;
  if (error) return <Notice tone="error">{error.message}</Notice>;

  return (
    <>
      <PageHeader title="Agents" description="Thirty agents in six teams. Change which AI model an agent uses on the Settings page." />
      <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-3">
        {TEAMS.map((team) => (
          <section key={team.key} style={{ "--team": team.color }} className="rounded-lg border border-line bg-panel">
            <div className="h-1 rounded-t-lg bg-(--team)" />
            <h2 className="px-4 pt-3 pb-1 text-[19px]">
              <span className="tabular mr-2 text-(--team)">{team.number}</span>{team.name}
            </h2>
            <ul className="divide-y divide-line">
              {data.agents.filter((a) => a.team === team.key).map((agent) => (
                <li key={agent.key} className="px-4 py-3">
                  <p className="font-semibold">{agent.name}</p>
                  <p className="text-[13px] text-muted">
                    {agent.uses_llm && <span className="text-(--team)">{KIND_WORDS[agent.kind]} with </span>}
                    {model(agent)}
                  </p>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
      <p className="mt-6 text-[14px] text-muted">
        Each agent's code, prompt and connections live in <code>ai-agents/&lt;team&gt;/&lt;agent&gt;/</code>.{" "}
        <Link to="/settings" className="underline">Change models</Link>
      </p>
    </>
  );
}
