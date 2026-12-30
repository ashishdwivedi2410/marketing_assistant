// The six teams and their 30 agents, lit up as each agent finishes.
import { Check, Circle, CircleDashed, Clock, X } from "lucide-react";

import { TEAMS, agentStates } from "./teams.js";

const ICONS = { done: Check, failed: X, skipped: CircleDashed, waiting: Circle, later: Clock };
const WORDS = { done: "Done", failed: "Failed", skipped: "Skipped", waiting: "Waiting", later: "After review" };

export default function TeamBoard({ agents = [], log = [], working = false, detailed = false }) {
  const states = agentStates(agents, log);
  // While agents are working, the first team with an agent still waiting is the one running.
  const activeTeam = working ? TEAMS.find((t) => agents.some((a) => a.team === t.key && states[a.key]?.state === "waiting"))?.key : null;

  // Columns follow the board's own width (container queries): 6 when wide, 3 in the job view, 2 on phones.
  return (
    <div className="@container">
    <ol className="grid grid-cols-2 gap-px overflow-hidden rounded-lg border border-line bg-line @xl:grid-cols-3 @5xl:grid-cols-6">
      {TEAMS.map((team) => {
        const members = agents.filter((a) => a.team === team.key);
        const done = members.filter((a) => ["done", "skipped"].includes(states[a.key]?.state)).length;
        const active = team.key === activeTeam;
        return (
          <li key={team.key} className="flex flex-col bg-panel" style={{ "--team": team.color }}>
            <div className="h-1 bg-(--team)" />
            <div className="flex items-baseline justify-between gap-2 px-3 pt-3 pb-2">
              <h3 className="text-[15px]">
                <span className="text-(--team) tabular mr-1.5">{team.number}</span>
                {team.name}
              </h3>
              <span className={`tabular text-[13px] ${active ? "text-(--team) motion-safe:animate-pulse" : "text-faint"}`}>
                {active ? "working" : `${done}/${members.length}`}
              </span>
            </div>
            <ul className="flex flex-col gap-1 px-2 pb-3">
              {members.map((agent) => {
                const { state, detail } = states[agent.key] || { state: "waiting" };
                const Icon = ICONS[state];
                return (
                  <li
                    key={agent.key}
                    title={detail ? `${agent.name}: ${detail}` : `${agent.name}: ${WORDS[state]}`}
                    className={[
                      "flex items-start gap-2 rounded px-2 py-1.5 text-[13px]",
                      state === "done" && "bg-(--team)/12 text-text",
                      state === "failed" && "bg-danger/12 text-danger",
                      state === "skipped" && "text-muted",
                      (state === "waiting" || state === "later") && "text-faint",
                    ].filter(Boolean).join(" ")}
                  >
                    <Icon aria-hidden className={`mt-0.5 size-3.5 shrink-0 ${state === "done" ? "text-(--team)" : ""}`} strokeWidth={2.5} />
                    <span className="min-w-0">
                      <span className="block">{agent.name}</span>
                      <span className="sr-only">{WORDS[state]}</span>
                      {detailed && detail && <span className="block truncate text-[12px] text-muted">{detail}</span>}
                    </span>
                  </li>
                );
              })}
            </ul>
          </li>
        );
      })}
    </ol>
    </div>
  );
}
