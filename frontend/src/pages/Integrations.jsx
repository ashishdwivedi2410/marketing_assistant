// Connect the accounts and tools the agents use.
import { useState } from "react";
import { useSearchParams } from "react-router";

import { Button, Loading, Notice, PageHeader, Panel, Section } from "../components/ui.jsx";
import { useAsync } from "../hooks/useAsync.js";
import { api } from "../services/api.js";

const GROUPS = [
  { prefix: "social.", title: "Where you post", note: "Log in with each account you want to post to." },
  { prefix: "commerce.", title: "Your store", note: "Lets agents make posts about your products." },
  { prefix: "google.", title: "Google", note: "Search data for the Keywords agent." },
  { prefix: "sources.", title: "Research sources", note: "Set up once in the backend for everyone." },
  { prefix: "media.", title: "Voice, footage and captions", note: "Set up once in the backend for everyone." },
  { prefix: "storage.", title: "File storage", note: "Needed so platforms can fetch finished videos." },
];

const FIELD_LABELS = { shop_domain: "Shop domain", access_token: "Admin API access token", site_url: "Site URL", consumer_key: "Consumer key", consumer_secret: "Consumer secret" };

export default function Integrations() {
  const [params] = useSearchParams();
  const { data, error, loading, reload } = useAsync(() => api.integrations());
  const connected = params.get("connected");
  const failed = params.get("error");

  if (loading) return <Loading />;
  if (error) return <Notice tone="error">{error.message}</Notice>;

  return (
    <>
      <PageHeader title="Integrations" description="Platform logins and keys are stored encrypted in the backend." />
      {connected && <Notice tone="success" className="mb-6">Connected {data.find((i) => i.name === connected)?.display_name || connected}.</Notice>}
      {failed && <Notice tone="error" className="mb-6">Couldn't connect {params.get("integration")}: {failed}</Notice>}

      {GROUPS.map((group) => {
        const items = data.filter((i) => i.name.startsWith(group.prefix));
        return (
          <Section key={group.prefix} title={group.title}>
            <p className="-mt-2 mb-3 text-[14px] text-muted">{group.note}</p>
            <Panel className="divide-y divide-line">
              {items.map((item) => <Row key={item.name} item={item} onChange={reload} />)}
            </Panel>
          </Section>
        );
      })}
    </>
  );
}

function Row({ item, onChange }) {
  const [editing, setEditing] = useState(false);
  const [fields, setFields] = useState({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  async function run(action) {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (err) {
      setError(err.message);
    }
    setBusy(false);
  }

  const connect = () => run(async () => { window.location.href = (await api.connectUrl(item.name)).auth_url; });
  const save = () => run(async () => { await api.saveCredentials(item.name, fields); setEditing(false); await onChange({ quiet: true }); });
  const disconnect = () => run(async () => { await api.disconnect(item.name); await onChange({ quiet: true }); });

  let status;
  if (!item.implemented) status = <span className="text-faint">Coming later</span>;
  else if (item.connected) status = <span className="text-t6">Connected{item.account_name ? ` as ${item.account_name}` : ""}</span>;
  else if (item.auth === "app") status = item.configured ? <span className="text-t6">Ready</span> : <span className="text-muted">Add its keys to backend/.env</span>;
  else if (item.auth === "oauth2" && !item.configured) status = <span className="text-muted">Add the app keys to backend/.env first</span>;
  else status = <span className="text-muted">Not connected</span>;

  return (
    <div className="px-4 py-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <p className="font-semibold">{item.display_name}</p>
          <p className="text-[13px]">{status}</p>
        </div>
        <div className="flex gap-2">
          {item.implemented && item.connected && <Button variant="quiet" busy={busy} onClick={disconnect}>Disconnect</Button>}
          {item.implemented && !item.connected && item.auth === "oauth2" && item.configured && <Button busy={busy} onClick={connect}>Connect</Button>}
          {item.implemented && item.auth === "credentials" && !editing && <Button onClick={() => setEditing(true)}>{item.connected ? "Change keys" : "Add keys"}</Button>}
        </div>
      </div>
      {editing && (
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {item.credential_fields.map((f) => (
            <label key={f} className="flex flex-col gap-1.5 text-[14px]">
              <span className="font-semibold">{FIELD_LABELS[f] || f}</span>
              <input type={/secret|token/.test(f) ? "password" : "text"} autoComplete="off"
                     onChange={(e) => setFields({ ...fields, [f]: e.target.value })} />
            </label>
          ))}
          <div className="flex gap-2 sm:col-span-2">
            <Button variant="primary" busy={busy} onClick={save}>Save keys</Button>
            <Button variant="quiet" onClick={() => setEditing(false)}>Cancel</Button>
          </div>
        </div>
      )}
      {error && <Notice tone="error" className="mt-3">{error}</Notice>}
    </div>
  );
}
