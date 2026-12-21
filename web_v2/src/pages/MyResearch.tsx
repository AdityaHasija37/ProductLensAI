import { useEffect, useState } from "react";
import { StatusChip } from "../components/BriefView";
import { ButtonLink, Dialog, Link, useToast } from "../components/ui";
import { fmtDateTime, research, useResearch } from "../lib";
import type { ResearchItem } from "../lib";

export function MyResearchPage() {
  const items = useResearch();
  const [confirm, setConfirm] = useState<ResearchItem | null>(null);
  const toast = useToast();

  useEffect(() => {
    document.title = "My Research · ProductLens AI";
  }, []);

  const href = (i: ResearchItem) => (i.exampleId ? `/examples/${i.exampleId}` : `/new/${i.id}`);

  return (
    <div className="wrap page">
      <div className="stack-lg">
        <div className="row between" style={{ alignItems: "flex-end" }}>
          <div className="stack-sm">
            <h1 className="h1">My Research</h1>
            <p className="muted">Saved in this browser only. Accounts and saved history across devices come later.</p>
          </div>
          <ButtonLink to="/new">New research</ButtonLink>
        </div>

        {items.length === 0 ? (
          <div className="card-flat stack" style={{ textAlign: "center", padding: "56px 24px" }}>
            <h2 className="h3">Nothing saved yet</h2>
            <p className="muted">Drafts you save and example briefs you finalize appear here.</p>
            <div className="row" style={{ justifyContent: "center" }}>
              <ButtonLink to="/new" variant="secondary">Draft your research</ButtonLink>
              <ButtonLink to="/examples/saved-cart-reminders" variant="ghost">Open the example</ButtonLink>
            </div>
          </div>
        ) : (
          <div className="card" style={{ padding: 0, overflow: "hidden" }}>
            <table className="table table-stack">
              <thead>
                <tr><th>Title</th><th>Status</th><th>Updated</th><th><span className="sr-only">Actions</span></th></tr>
              </thead>
              <tbody>
                {items.map((i) => (
                  <tr key={i.id}>
                    <td>
                      <Link to={href(i)} style={{ fontWeight: 600 }}>{i.title}</Link>
                      <div className="small subtle">
                        {i.exampleId ? "Synthetic example" : i.request?.feature.slice(0, 90)}
                        {i.request && i.request.feature.length > 90 ? "…" : ""}
                      </div>
                    </td>
                    <td data-label="Status">
                      <StatusChip status={i.status} />
                      {i.status === "draft" && <div className="small subtle" style={{ marginTop: 4 }}>Live research off</div>}
                    </td>
                    <td data-label="Updated" className="small muted">{fmtDateTime(i.updated)}</td>
                    <td style={{ textAlign: "right" }}>
                      <div className="row" style={{ justifyContent: "flex-end", gap: 8 }}>
                        <ButtonLink to={href(i)} variant="secondary" size="sm">{i.status === "draft" ? "Edit" : "Open"}</ButtonLink>
                        <button className="btn btn-ghost btn-sm" onClick={() => setConfirm(i)}>Delete</button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Dialog
        open={!!confirm}
        onClose={() => setConfirm(null)}
        labelledBy="del-title"
        title="Delete this item?"
        footer={
          <>
            <button className="btn btn-ghost" onClick={() => setConfirm(null)}>Cancel</button>
            <button
              className="btn btn-danger"
              onClick={() => {
                if (confirm) research.remove(confirm.id);
                setConfirm(null);
                toast("Deleted.");
              }}
            >
              Delete
            </button>
          </>
        }
      >
        <p>“{confirm?.title}” will be removed from this browser. This can't be undone.</p>
      </Dialog>
    </div>
  );
}
