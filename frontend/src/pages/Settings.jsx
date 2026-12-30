// Which AI providers are connected, and which model each agent uses.
import { useState } from "react";

import { TEAMS } from "../components/teams.js";
import { Button, Loading, Notice, PageHeader, Panel, Section } from "../components/ui.jsx";
import { useAsync } from "../hooks/useAsync.js";
import { api } from "../services/api.js";

const KIND_TITLES = { text: "Writing and research", image: "Images", video: "Video" };

export default function Settings() {
  const { data, error, loading, reload } = useAsync(async () => {
    const [providers, agents] = await Promise.all([api.providers(), api.agentModels()]);
    return { providers, agents };
  });
  if (loading) return <Loading />;
  if (error) return <Notice tone="error">{error.message}</Notice>;

  const byKind = (kind) => data.providers.filter((p) => p.kind === kind);

  return (
    <>
      <PageHeader title="Settings" />

      <Section title="AI providers">
        <p className="-mt-2 mb-4 max-w-[70ch] text-[14px] text-muted">
          API keys live in <code>backend/.env</code>, never in the browser. A provider shows as connected once its key is set and the backend restarts.
        </p>
        <div className="grid gap-6 lg:grid-cols-3">
          {Object.keys(KIND_TITLES).map((kind) => (
            <Panel key={kind} className="divide-y divide-line">
              <h3 className="px-4 py-3 text-[16px]">{KIND_TITLES[kind]}</h3>
              {byKind(kind).map((p) => <ProviderRow key={p.name} provider={p} />)}
            </Panel>
          ))}
        </div>
      </Section>

      <Section title="Model per agent">
        <p className="-mt-2 mb-4 max-w-[70ch] text-[14px] text-muted">
          If the main provider fails or has no key, the agent uses the backup. Leave the model empty to use the provider's default from the backend.
        </p>
        {TEAMS.map((team) => {
          const agents = data.agents.filter((a) => a.team === team.key && a.uses_llm);
          if (!agents.length) return null;
          return (
            <div key={team.key} className="mb-6" style={{ "--team": team.color }}>
              <h3 className="mb-2 text-[16px]"><span className="tabular mr-2 text-(--team)">{team.number}</span>{team.name}</h3>
              <Panel className="divide-y divide-line">
                {agents.map((agent) => <AgentRow key={agent.key} agent={agent} options={byKind(agent.kind)} onSaved={() => reload({ quiet: true })} />)}
              </Panel>
            </div>
          );
        })}
      </Section>
    </>
  );
}

function ProviderRow({ provider }) {
  const [reply, setReply] = useState(null);
  const [busy, setBusy] = useState(false);

  async function test() {
    setBusy(true);
    try {
      const res = await api.testProvider(provider.name);
      setReply({ tone: "success", text: `${res.model}: ${res.text}` });
    } catch (err) {
      setReply({ tone: "error", text: err.message });
    }
    setBusy(false);
  }

  return (
    <div className="px-4 py-3">
      <div className="flex items-center justify-between gap-3">
        <div className="min-w-0">
          <p className="font-semibold">{provider.display_name}</p>
          <p className="truncate text-[13px] text-muted">{provider.configured ? `Connected. Default model: ${provider.default_model || "not set"}` : "No API key"}</p>
        </div>
        {provider.kind === "text" && provider.configured && <Button busy={busy} onClick={test}>Test</Button>}
      </div>
      {reply && <Notice tone={reply.tone} className="mt-2">{reply.text}</Notice>}
    </div>
  );
}

function AgentRow({ agent, options, onSaved }) {
  const saved = agent.effective;
  const [choice, setChoice] = useState({ provider: saved.provider, fallback: saved.fallback, model: agent.override?.model || "" });
  const [busy, setBusy] = useState(null);
  const [message, setMessage] = useState(null);
  const changed = choice.provider !== saved.provider || choice.fallback !== saved.fallback || (choice.model || null) !== (agent.override?.model || null);

  async function save() {
    setBusy("save");
    setMessage(null);
    try {
      await api.setAgentModel(agent.key, { provider: choice.provider, fallback: choice.fallback || null, model: choice.model || null });
      setMessage({ tone: "success", text: "Saved" });
      onSaved();
    } catch (err) {
      setMessage({ tone: "error", text: err.message });
    }
    setBusy(null);
  }

  async function reset() {
    setBusy("reset");
    await api.resetAgentModel(agent.key).catch(() => {});
    setChoice({ ...agent.default, model: "" });
    setMessage({ tone: "success", text: "Back to the default" });
    setBusy(null);
    onSaved();
  }

  const select = (field) => (
    <select value={choice[field] || ""} onChange={(e) => setChoice({ ...choice, [field]: e.target.value })} aria-label={`${agent.name} ${field}`}>
      {field === "fallback" && <option value="">No backup</option>}
      {options.map((p) => <option key={p.name} value={p.name}>{p.display_name}{p.configured ? "" : " (no key)"}</option>)}
    </select>
  );

  return (
    <div className="grid items-center gap-3 px-4 py-3 md:grid-cols-[160px_1fr_1fr_1fr_auto]">
      <p className="font-semibold">{agent.name}</p>
      <label className="flex flex-col gap-1 text-[13px] text-muted">Main{select("provider")}</label>
      <label className="flex flex-col gap-1 text-[13px] text-muted">Backup{select("fallback")}</label>
      <label className="flex flex-col gap-1 text-[13px] text-muted">
        Model
        <input value={choice.model} onChange={(e) => setChoice({ ...choice, model: e.target.value })} placeholder="Provider default" />
      </label>
      <div className="flex items-center gap-2 md:self-end">
        <Button variant="primary" busy={busy === "save"} disabled={!changed} onClick={save}>Save</Button>
        {agent.override && <Button variant="quiet" busy={busy === "reset"} onClick={reset}>Reset</Button>}
        {message && <span className={`text-[13px] ${message.tone === "error" ? "text-danger" : "text-t6"}`} role="status">{message.text}</span>}
      </div>
    </div>
  );
}
