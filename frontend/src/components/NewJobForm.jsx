// Starts a new post: what it's about, where it goes, and a few details the agents use.
import { useState } from "react";

import { api } from "../services/api.js";
import { PLATFORMS } from "../services/format.js";
import { Button, Field, Notice } from "./ui.jsx";

const POSTABLE = ["youtube", "instagram", "tiktok", "facebook"];

export default function NewJobForm({ onCreated, onCancel }) {
  const [topic, setTopic] = useState("");
  const [platforms, setPlatforms] = useState(["youtube"]);
  const [niche, setNiche] = useState("");
  const [region, setRegion] = useState("");
  const [timezone, setTimezone] = useState(Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC");
  const [competitors, setCompetitors] = useState("");
  const [xAccounts, setXAccounts] = useState("");
  const [postNow, setPostNow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const toggle = (p) => setPlatforms((list) => (list.includes(p) ? list.filter((x) => x !== p) : [...list, p]));

  async function submit(event) {
    event.preventDefault();
    if (!platforms.length) return setError("Pick at least one platform.");
    setBusy(true);
    setError(null);
    const channels = competitors.split(/[\s,]+/).filter(Boolean);
    const handles = xAccounts.split(/[\s,]+/).map((h) => h.replace(/^@/, "")).filter(Boolean);
    const accounts = { ...(channels.length && { youtube: channels }), ...(handles.length && { x: handles }) };
    const inputs = {
      ...(niche && { niche }),
      ...(region && { region: region.toUpperCase() }),
      timezone,
      ...(Object.keys(accounts).length && { competitor_accounts: accounts }),
      ...(postNow && { brand_profile: { post_immediately: true } }),
    };
    try {
      const job = await api.createJob({ topic: topic || null, platforms, inputs });
      onCreated(job);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <Field label="Topic" hint="Leave empty and the Researcher team picks a rising topic for you.">
        <input value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="e.g. 10-minute workouts at home" maxLength={500} />
      </Field>

      <fieldset className="flex flex-col gap-2 text-[14px]">
        <legend className="mb-1.5 font-semibold">Post to</legend>
        <div className="flex flex-wrap gap-x-5 gap-y-2">
          {POSTABLE.map((p) => (
            <label key={p} className="flex items-center gap-2">
              <input type="checkbox" checked={platforms.includes(p)} onChange={() => toggle(p)} />
              {PLATFORMS[p]}
            </label>
          ))}
        </div>
      </fieldset>

      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Niche" hint="Who it's for and what about.">
          <input value={niche} onChange={(e) => setNiche(e.target.value)} placeholder="e.g. home fitness for beginners" />
        </Field>
        <Field label="Country" hint="Two letters, e.g. IN. Empty means worldwide.">
          <input value={region} onChange={(e) => setRegion(e.target.value)} maxLength={2} placeholder="IN" />
        </Field>
        <Field label="Time zone" hint="Posting times use this.">
          <input value={timezone} onChange={(e) => setTimezone(e.target.value)} />
        </Field>
        <Field label="Competitor YouTube channels" hint="Channel IDs, separated by commas.">
          <input value={competitors} onChange={(e) => setCompetitors(e.target.value)} placeholder="UCxxxxxxxx, UCyyyyyyyy" />
        </Field>
        <Field label="Competitor X accounts" hint="Grok reads their posts from the last 24 hours.">
          <input value={xAccounts} onChange={(e) => setXAccounts(e.target.value)} placeholder="@handle, @another" />
        </Field>
      </div>

      <label className="flex items-center gap-2 text-[14px]">
        <input type="checkbox" checked={postNow} onChange={(e) => setPostNow(e.target.checked)} />
        Post as soon as it's approved (instead of at the best time)
      </label>

      {error && <Notice tone="error">{error}</Notice>}
      <div className="flex gap-2">
        <Button type="submit" variant="primary" busy={busy}>Start post</Button>
        {onCancel && <Button variant="quiet" onClick={onCancel}>Cancel</Button>}
      </div>
    </form>
  );
}
