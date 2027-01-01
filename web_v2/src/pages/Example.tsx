import { useEffect, useRef, useState } from "react";
import { BriefView } from "../components/BriefView";
import { Dialog, ErrorState, Field, Skeleton, StepList, useToast } from "../components/ui";
import type { Step } from "../components/ui";
import { useSession } from "../auth";
import { api, downloadBlob, me, navigate, research, useLoad } from "../lib";
import type { Brief } from "../types";

function journey(brief: Brief): Step[] {
  const rejected = brief.excluded.rejected_quotes.length;
  const quotes = brief.sources.reduce((n, s) => n + s.excerpts.length, 0) + rejected;
  const final = brief.meta.status === "finalized";
  return [
    { title: "Describe", detail: "Product, feature and objective", state: "done" },
    { title: "Approve plan", detail: `${brief.plan?.questions.length ?? 0} research questions`, state: "done" },
    { title: "Research", detail: `${brief.usage.searches} searches · ${brief.usage.fetches} pages · ${quotes} quotes, ${rejected} rejected`, state: "done" },
    { title: "Review", detail: final ? "Every issue acknowledged" : `${brief.issues.length} open issues`, state: final ? "done" : "current" },
    { title: "Finalize & export", detail: final ? "Markdown, HTML, PDF" : "After review", state: final ? "done" : "todo" },
  ];
}

export function ExamplePage({ id }: { id: string }) {
  const [example, error, reload] = useLoad(() => api.example(id), [id]);
  const saved = research.get(`example-${id}`);
  const [brief, setBrief] = useState<Brief | null>(null);
  const [open, setOpen] = useState(false);
  const [accountId, setAccountId] = useState<string | null>(null);
  const session = useSession();
  const toast = useToast();

  useEffect(() => {
    if (example) setBrief(saved?.brief && saved.brief.meta.status === "finalized" ? saved.brief : example);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [example]);

  useEffect(() => {
    if (brief) document.title = `${brief.request.product} · ProductLens AI`;
  }, [brief]);

  if (error) return <div className="wrap page"><ErrorState message={error} retry={reload} /></div>;
  if (!brief) return <div className="wrap page read"><Skeleton lines={8} /></div>;

  const final = brief.meta.status === "finalized";
  const stem = `productlens-${brief.meta.run_id}${final ? "-finalized" : "-draft"}`;

  async function download(name: "brief.md" | "brief.html" | "brief.json") {
    try {
      downloadBlob(await api.render(brief!, name), `${stem}.${name.split(".")[1]}`);
    } catch (e) {
      toast((e as Error).message);
    }
  }

  function startOver() {
    setBrief(example);
    if (accountId) {
      setAccountId(null);
      toast("Back to the review draft. Your saved copy stays in your account until you delete it.");
    } else {
      research.remove(`example-${id}`);
      toast("Back to the review draft. Your finalized copy was removed from My Research.");
    }
  }

  const actions = (
    <div className="no-print stack">
      <StepList steps={journey(brief)} label="Research journey" />
      <div className="row">
        {!final && <button className="btn btn-primary" onClick={() => setOpen(true)}>Review and finalize</button>}
        <button className="btn btn-secondary" onClick={() => download("brief.md")}>Markdown</button>
        <button className="btn btn-secondary" onClick={() => download("brief.html")}>HTML</button>
        <button className="btn btn-secondary" onClick={() => window.print()}>Print or save as PDF</button>
        {final && accountId && <button className="btn btn-secondary" onClick={() => navigate(`/research/${accountId}`)}>Open in your account to share</button>}
        {final && <button className="btn btn-ghost" onClick={startOver}>Start the review again</button>}
      </div>
      {!final && <p className="small muted">This is the review draft. Finalizing asks you to acknowledge each open issue, as a real reviewer would.</p>}
    </div>
  );

  return (
    <div className="wrap page">
      <BriefView brief={brief} actions={actions} />
      {!final && (
        <FinalizeDialog
          brief={brief}
          open={open}
          onClose={() => setOpen(false)}
          onDone={async (b) => {
            setBrief(b);
            setOpen(false);
            window.scrollTo({ top: 0, behavior: "smooth" });
            if (session) {
              try {
                const item = await me.saveBrief(b);
                setAccountId(item.id);
                toast("Brief finalized and saved to your account.");
                return;
              } catch (e) {
                toast(`Finalized, but not saved to your account: ${(e as Error).message} Kept in this browser instead.`);
              }
            } else {
              toast("Brief finalized and saved to My Research in this browser.");
            }
            research.save({ id: `example-${id}`, title: b.request.product, status: "finalized", updated: new Date().toISOString(), exampleId: id, brief: b });
          }}
          exampleId={id}
        />
      )}
    </div>
  );
}

function FinalizeDialog({ brief, open, onClose, onDone, exampleId }: {
  brief: Brief; open: boolean; onClose: () => void; onDone: (b: Brief) => void; exampleId: string;
}) {
  const [checked, setChecked] = useState<Record<string, boolean>>({});
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [reviewer, setReviewer] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const openedAt = useRef<number>(Date.now());

  useEffect(() => {
    if (open) openedAt.current = Date.now();
  }, [open]);

  const allChecked = brief.issues.every((i) => checked[i.id]);
  const ready = allChecked && reviewer.trim().length > 0;

  async function submit() {
    setBusy(true);
    setErr(null);
    const acknowledgements: Record<string, string> = {};
    for (const i of brief.issues) acknowledgements[i.id] = (notes[i.id] || "").trim() || "Acknowledged after review.";
    try {
      const b = await api.finalize(exampleId, {
        reviewer: reviewer.trim(),
        review_seconds: Math.max(0, Math.round((Date.now() - openedAt.current) / 1000)),
        acknowledgements,
      });
      onDone(b);
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog
      open={open}
      onClose={onClose}
      labelledBy="finalize-title"
      title="Review and finalize"
      footer={
        <>
          <button className="btn btn-ghost" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" disabled={!ready || busy} onClick={submit}>
            {busy ? "Finalizing…" : "Finalize brief"}
          </button>
        </>
      }
    >
      <div className="stack">
        <p className="muted">
          Acknowledge each open issue to confirm you've read it. You can add a note; it's saved with the brief and
          appears in every export.
        </p>
        <div>
          {brief.issues.map((i) => (
            <div key={i.id} className="ack">
              <label className="ack-check">
                <input
                  type="checkbox"
                  checked={!!checked[i.id]}
                  onChange={(e) => setChecked((c) => ({ ...c, [i.id]: e.target.checked }))}
                />
                <span><span className="ref">{i.id}</span> {i.message}</span>
              </label>
              <input
                className="input"
                style={{ marginTop: 10, fontSize: 14 }}
                placeholder="Note (optional)"
                maxLength={300}
                aria-label={`Note for ${i.id}`}
                value={notes[i.id] || ""}
                onChange={(e) => setNotes((n) => ({ ...n, [i.id]: e.target.value.replace(/[\r\n]+/g, " ") }))}
              />
            </div>
          ))}
        </div>
        <Field id="reviewer" label="Your name" hint="Recorded as the reviewer in the finalized brief.">
          <input id="reviewer" className="input" maxLength={80} value={reviewer} onChange={(e) => setReviewer(e.target.value.replace(/[\r\n]+/g, " "))} />
        </Field>
        {!allChecked && <p className="small subtle">{brief.issues.filter((i) => !checked[i.id]).length} issues left to acknowledge.</p>}
        {err && <div className="callout callout-danger small" role="alert">{err}</div>}
      </div>
    </Dialog>
  );
}
