import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { clearSession, signOut, useSession } from "../auth";
import { StatusChip } from "../components/BriefView";
import { ButtonLink, Dialog, ErrorState, Link, Skeleton, useToast } from "../components/ui";
import { api, fmtDateTime, me, navigate, research, useLoad, useResearch } from "../lib";
import type { ResearchItem } from "../lib";
import type { SavedItem } from "../types";

interface Row {
  key: string;
  title: string;
  sub: string;
  status: string;
  updated: string;
  href: string;
  shared?: boolean;
  local?: ResearchItem;
  saved?: SavedItem;
}

const localRow = (i: ResearchItem): Row => ({
  key: `local-${i.id}`,
  title: i.title,
  sub: i.exampleId ? "Synthetic example" : (i.request?.feature || "").slice(0, 90) + ((i.request?.feature.length || 0) > 90 ? "…" : ""),
  status: i.status,
  updated: i.updated,
  href: i.exampleId ? `/examples/${i.exampleId}` : `/new/${i.id}`,
  local: i,
});

const savedRow = (i: SavedItem): Row => ({
  key: i.id,
  title: i.title,
  sub: i.example_id ? "Synthetic example" : "Draft",
  status: i.status,
  updated: i.updated_at,
  href: i.kind === "draft" ? `/new/${i.id}` : `/research/${i.id}`,
  shared: i.shared,
  saved: i,
});

export function MyResearchPage() {
  const session = useSession();
  const [config] = useLoad(() => api.config(), []);
  const local = useResearch();
  const [saved, savedError, reload] = useLoad(() => (session ? me.list() : Promise.resolve(null)), [session?.user.id]);
  const [confirm, setConfirm] = useState<Row | null>(null);
  const [moving, setMoving] = useState(false);
  const toast = useToast();

  useEffect(() => {
    document.title = "My Research · ProductLens AI";
  }, []);

  async function remove(row: Row) {
    setConfirm(null);
    try {
      if (row.local) research.remove(row.local.id);
      else if (row.saved) {
        await me.remove(row.saved.id);
        reload();
      }
      toast("Deleted.");
    } catch (e) {
      toast((e as Error).message);
    }
  }

  async function moveAll() {
    setMoving(true);
    let moved = 0;
    try {
      for (const i of local) {
        if (i.request && i.status === "draft") await me.saveDraft(i.request);
        else if (i.brief && i.brief.meta.status === "finalized") await me.saveBrief(i.brief);
        else continue;
        research.remove(i.id);
        moved++;
      }
      toast(`Moved ${moved} item${moved === 1 ? "" : "s"} to your account.`);
    } catch (e) {
      toast(`Moved ${moved}. ${(e as Error).message}`);
    } finally {
      setMoving(false);
      reload();
    }
  }

  const accounts = config?.accounts.enabled;
  const localRows = local.map(localRow);

  return (
    <div className="wrap page">
      <div className="stack-lg">
        <div className="row between" style={{ alignItems: "flex-end" }}>
          <div className="stack-sm">
            <h1 className="h1">My Research</h1>
            <p className="muted">
              {session
                ? <>Saved to your account ({session.user.email}). Only you can see it unless you share a finalized brief.</>
                : accounts
                  ? <>Saved in this browser only. <Link to="/signin">Sign in</Link> to keep research across devices and share finalized briefs.</>
                  : <>Saved in this browser only.</>}
            </p>
          </div>
          <ButtonLink to="/new">New research</ButtonLink>
        </div>

        {session ? (
          savedError ? <ErrorState message={savedError} retry={reload} />
            : !saved ? <Skeleton lines={4} />
              : <Table rows={saved.map(savedRow)} onDelete={setConfirm} empty={<Empty />} />
        ) : (
          <Table rows={localRows} onDelete={setConfirm} empty={<Empty />} />
        )}

        {session && localRows.length > 0 && (
          <section className="stack">
            <div className="section-title">
              <h2 className="h3">In this browser</h2>
              <button className="btn btn-secondary btn-sm" onClick={moveAll} disabled={moving}>
                {moving ? "Moving…" : "Move all to my account"}
              </button>
            </div>
            <p className="small muted">These were saved before you signed in. Moving them adds them to your account and removes them from this browser.</p>
            <Table rows={localRows} onDelete={setConfirm} empty={null} />
          </section>
        )}
        {session && <AccountSection email={session.user.email} />}
      </div>

      <Dialog
        open={!!confirm}
        onClose={() => setConfirm(null)}
        labelledBy="del-title"
        title="Delete this item?"
        footer={
          <>
            <button className="btn btn-ghost" onClick={() => setConfirm(null)}>Cancel</button>
            <button className="btn btn-danger" onClick={() => confirm && remove(confirm)}>Delete</button>
          </>
        }
      >
        <p>
          “{confirm?.title}” will be removed {confirm?.local ? "from this browser" : "from your account"}
          {confirm?.shared ? ", and its share links will stop working" : ""}. This can't be undone.
        </p>
      </Dialog>
    </div>
  );
}

function Empty() {
  return (
    <div className="card-flat stack" style={{ textAlign: "center", padding: "56px 24px" }}>
      <h2 className="h3">Nothing saved yet</h2>
      <p className="muted">Drafts you save and example briefs you finalize appear here.</p>
      <div className="row" style={{ justifyContent: "center" }}>
        <ButtonLink to="/new" variant="secondary">Draft your research</ButtonLink>
        <ButtonLink to="/examples/saved-cart-reminders" variant="ghost">Open the example</ButtonLink>
      </div>
    </div>
  );
}

function Table({ rows, onDelete, empty }: { rows: Row[]; onDelete: (r: Row) => void; empty: ReactNode }) {
  if (rows.length === 0) return <>{empty}</>;
  return (
    <div className="card" style={{ padding: 0, overflow: "hidden" }}>
      <table className="table table-stack">
        <thead>
          <tr><th>Title</th><th>Status</th><th>Updated</th><th><span className="sr-only">Actions</span></th></tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.key}>
              <td>
                <Link to={r.href} style={{ fontWeight: 600 }}>{r.title}</Link>
                <div className="small subtle">{r.sub}</div>
              </td>
              <td data-label="Status">
                <div className="row" style={{ gap: 6 }}>
                  <StatusChip status={r.status} />
                  {r.shared && <span className="chip">Shared</span>}
                </div>
                {r.status === "draft" && <div className="small subtle" style={{ marginTop: 4 }}>Live research off</div>}
              </td>
              <td data-label="Updated" className="small muted">{fmtDateTime(r.updated)}</td>
              <td style={{ textAlign: "right" }}>
                <div className="row" style={{ justifyContent: "flex-end", gap: 8 }}>
                  <ButtonLink to={r.href} variant="secondary" size="sm">{r.status === "draft" ? "Edit" : "Open"}</ButtonLink>
                  <button className="btn btn-ghost btn-sm" onClick={() => onDelete(r)}>Delete</button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function AccountSection({ email }: { email: string }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [typed, setTyped] = useState("");
  const toast = useToast();

  async function remove() {
    setBusy(true);
    try {
      await me.deleteAccount();
      clearSession();
      setOpen(false);
      navigate("/");
      toast("Your account and everything saved in it were deleted.");
    } catch (e) {
      toast((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card-flat stack-sm" aria-labelledby="account-title">
      <h2 id="account-title" className="h3">Your account</h2>
      <p className="small muted">Signed in as <strong>{email}</strong>. <Link to="/about#privacy">What is stored and why</Link></p>
      <div className="row">
        <button className="btn btn-secondary btn-sm" onClick={async () => { await signOut(); navigate("/"); }}>Sign out</button>
        <button className="btn btn-ghost btn-sm" onClick={() => { setTyped(""); setOpen(true); }}>Delete account…</button>
      </div>
      <Dialog
        open={open}
        onClose={() => setOpen(false)}
        labelledBy="delete-account-title"
        title="Delete your account?"
        footer={
          <>
            <button className="btn btn-ghost" onClick={() => setOpen(false)}>Cancel</button>
            <button className="btn btn-danger" disabled={busy || typed.trim().toLowerCase() !== "delete"} onClick={remove}>
              {busy ? "Deleting…" : "Delete account"}
            </button>
          </>
        }
      >
        <div className="stack-sm">
          <p>This deletes your sign-in, every draft and brief saved to your account, and every share link. People
            with a link will see that it no longer exists. This can't be undone.</p>
          <p className="small muted">Anything saved only in this browser stays here until you delete it.</p>
          <label className="stack-sm" htmlFor="confirm-delete">
            <span className="small">Type <strong>delete</strong> to confirm</span>
            <input id="confirm-delete" className="input" autoComplete="off" value={typed} onChange={(e) => setTyped(e.target.value)} />
          </label>
        </div>
      </Dialog>
    </section>
  );
}
