// The six teams, in pipeline order, with the colour each keeps across the app.
export const TEAMS = [
  { key: "team_01_researcher", number: "01", name: "Researcher", color: "var(--color-t1)" },
  { key: "team_02_competitor", number: "02", name: "Competitor", color: "var(--color-t2)" },
  { key: "team_03_script_hook", number: "03", name: "Script & Hook", color: "var(--color-t3)" },
  { key: "team_04_video_gen", number: "04", name: "Video Gen", color: "var(--color-t4)" },
  { key: "team_05_editor", number: "05", name: "Editor", color: "var(--color-t5)" },
  { key: "team_06_approval", number: "06", name: "Approval", color: "var(--color-t6)" },
];

export const TEAM_BY_KEY = Object.fromEntries(TEAMS.map((t) => [t.key, t]));

// Agents that only run after review (fix) or approval (publish).
export const LATER_AGENTS = new Set(["fixes_agent", "uploader_agent", "analytics_agent"]);

// Latest log entry per agent -> "done" | "skipped" | "failed" | "waiting" | "later"
export function agentStates(agents, log = []) {
  const latest = {};
  for (const entry of log) latest[entry.agent] = entry;
  const states = {};
  for (const agent of agents) {
    const entry = latest[agent.key];
    if (!entry) states[agent.key] = { state: LATER_AGENTS.has(agent.key) ? "later" : "waiting" };
    else if (!entry.ok) states[agent.key] = { state: "failed", detail: entry.error };
    else if ((entry.note || "").startsWith("skipped")) states[agent.key] = { state: "skipped", detail: entry.note };
    else states[agent.key] = { state: "done", detail: entry.note, seconds: entry.seconds };
  }
  return states;
}
