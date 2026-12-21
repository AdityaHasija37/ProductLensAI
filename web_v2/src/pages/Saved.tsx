import { useEffect, useState } from "react";
import { useSession } from "../auth";
import { BriefView } from "../components/BriefView";
import { ButtonLink, Dialog, ErrorState, Skeleton, useToast } from "../components/ui";
import { api, downloadBlob, fmtDateTime, me, navigate, useLoad } from "../lib";
import type { ShareLink } from "../types";

/** A finalized brief saved to the signed-in visitor's account: /research/<id>. */
export function SavedItemPage({ id }: { id: string }) {
  const session = useSession();
  const [item, error, reload] = useLoad(() => (session ? me.get(id) : Promise.reject(new Error("Sign in to see your saved research."))), [id, !!session]);
  const [confirm, setConfirm] = useState(false);
  const toast = useToast();

  useEffect(() => {
    if (item?.kind === "draft") navigate(`/new/${item.id}`, { replace: true });
    document.title = item ? `${item.title} · ProductLens AI` : "Saved research · ProductLens AI";
  }, [item]);

  if (!session)
    return (
      <div className="wrap page read stack">
        <h1 className="h1">Sign in to see this</h1>
        <p className="muted">Saved research is visible only to the account that saved it.</p>
        <div><ButtonLink to="/signin">Sign in</ButtonLink></div>
      </div>
    );
  if (error) return <div className="wrap page"><ErrorState message={error} retry={reload} /></div>;
  if (!item || !item.brief) return <div className="wrap page read"><Skeleton lines={8} /></div>;

  const brief = item.brief;
  async function download(name: "brief.md" | "brief.html") {
    try {
      downloadBlob(await api.render(brief, name), `productlens-${brief.meta.run_id}-finalized.${name.split(".")[1]}`);
    } catch (e) {
      toast((e as Error).message);
    }
  }
  async function remove() {
    try {
      await me.remove(id);
      toast("Deleted. Any share links for it stopped working.");
      navigate("/research");
    } catch (e) {
      toast((e as Error).message);
    }
    setConfirm(false);
  }

  const actions = (
    <div className="no-print stack">
      <div className="row">
        <button className="btn btn-secondary" onClick={() => download("brief.md")}>Markdown</button>
        <button className="btn btn-secondary" onClick={() => download("brief.html")}>HTML</button>
        <button className="btn btn-secondary" onClick={() => window.print()}>Print or save as PDF</button>
        <button className="btn btn-ghost" onClick={() => setConfirm(true)}>Delete</button>
      </div>
      {brief.meta.status === "finalized" && <SharePanel id={id} />}
    </div>
  );

  return (
    <div className="wrap page">
      <BriefView brief={brief} actions={actions} />
      <Dialog open={confirm} onClose={() => setConfirm(false)} labelledBy="del-saved" title="Delete this brief?"
        footer={<><button className="btn btn-ghost" onClick={() => setConfirm(false)}>Cancel</button>
          <button className="btn btn-danger" onClick={remove}>Delete</button></>}>
        <p>“{item.title}” will be removed from your account, and any share links for it will stop working. This can't be undone.</p>
      </Dialog>
    </div>
  );
}

function SharePanel({ id }: { id: string }) {
  const [links, error, reload] = useLoad(() => me.shares(id), [id]);
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const full = (token: string) => `${location.origin}/s/${token}`;

  async function create() {
    setBusy(true);
    try {
      const link = await me.share(id);
      await copy(link.token, "Link created and copied.");
      reload();
    } catch (e) {
      toast((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function copy(token: string, msg = "Link copied.") {
    try {
      await navigator.clipboard.writeText(full(token));
      toast(msg);
    } catch {
      toast("Couldn't copy automatically. Select the link and copy it.");
    }
  }
  async function revoke(link: ShareLink) {
    try {
      await me.revoke(link.token);
      toast("Link revoked. It no longer works.");
      reload();
    } catch (e) {
      toast((e as Error).message);
    }
  }

  return (
    <section className="card-flat stack-sm" aria-labelledby="share-title">
      <div className="row between">
        <h2 id="share-title" className="h4">Share a read-only link</h2>
        <button className="btn btn-primary btn-sm" onClick={create} disabled={busy}>{busy ? "Creating…" : "Create link"}</button>
      </div>
      <p className="small muted">Anyone with the link can read this brief without signing in. They don't see your email. Revoke a link to stop it working.</p>
      {error && <p className="small" role="alert">{error}</p>}
      {links && links.length > 0 && (
        <ul className="share-list">
          {links.map((l) => (
            <li key={l.token}>
              <input className="input" readOnly value={full(l.token)} aria-label="Share link" onFocus={(e) => e.currentTarget.select()} />
              <span className="small subtle">Created {fmtDateTime(l.created_at)}</span>
              <span className="row" style={{ gap: 8 }}>
                <button className="btn btn-secondary btn-sm" onClick={() => copy(l.token)}>Copy</button>
                <button className="btn btn-ghost btn-sm" onClick={() => revoke(l)}>Revoke</button>
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
