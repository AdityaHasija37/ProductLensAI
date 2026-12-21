import { useEffect, useMemo } from "react";
import type { ReactNode } from "react";
import type { Brief, Excerpt, Finding, SectionKey, Source } from "../types";
import { flagText, fmtDate, fmtDateTime, safeUrl } from "../lib";
import { Disclosure, EvidenceLabel, Legend } from "./ui";

export const SECTION_TITLE: Record<SectionKey, string> = { market: "Market", customer: "Customers", risk: "Risks" };
const STRENGTH_STEPS = ["weak", "moderate", "strong"];

type EvidenceMap = Record<string, { excerpt: Excerpt; source: Source }>;

function evidenceMap(brief: Brief): EvidenceMap {
  const m: EvidenceMap = {};
  for (const s of brief.sources) for (const e of s.excerpts) m[e.id] = { excerpt: e, source: s };
  return m;
}

/** Open every drawer before printing, so the PDF has the evidence in it. */
function usePrintOpensDetails() {
  useEffect(() => {
    const open = () => document.querySelectorAll("details").forEach((d) => d.setAttribute("open", ""));
    window.addEventListener("beforeprint", open);
    return () => window.removeEventListener("beforeprint", open);
  }, []);
}

export function SyntheticBanner() {
  return (
    <div className="callout callout-warn synthetic-banner" role="note">
      <div>
        <strong>Synthetic example.</strong> The sources, quotes and numbers are invented to show how ProductLens works
        and how its checks catch problems. Nothing in it is real research. It was produced by the real engine running
        on recorded test data.
      </div>
    </div>
  );
}

export function StatusChip({ status }: { status: string }) {
  if (status === "finalized") return <span className="chip chip-final chip-dot">Finalized</span>;
  if (status === "partial") return <span className="chip chip-review chip-dot">Partial</span>;
  if (status === "draft") return <span className="chip chip-draft chip-dot">Draft</span>;
  return <span className="chip chip-review chip-dot">Needs review</span>;
}

function Quote({ id, ev }: { id: string; ev: EvidenceMap }) {
  const e = ev[id];
  if (!e) return null;
  return (
    <div>
      <blockquote className="quote">“{e.excerpt.quote}”</blockquote>
      <div className="quote-meta">
        <span className="ref">{id}</span> · <span className="ref">{e.source.id}</span>{" "}
        <a href={safeUrl(e.source.url)} target="_blank" rel="noopener noreferrer nofollow">{e.source.title}</a>
        {e.source.published ? ` · published ${fmtDate(e.source.published)}` : " · publication date unknown"}
      </div>
    </div>
  );
}

function FindingItem({ f, ev }: { f: Finding; ev: EvidenceMap }) {
  const refs = f.evidence.length ? f.evidence : f.builds_on;
  return (
    <li className="finding">
      <div className="finding-head">
        <EvidenceLabel label={f.label} />
        <span className="ref">{f.id}</span>
      </div>
      <p className="finding-text">{f.text}</p>
      {f.flags.length > 0 && (
        <div className="flags">
          {f.flags.map((fl) => (
            <div className="flag" key={fl}>{flagText(fl)}</div>
          ))}
        </div>
      )}
      {(refs.length > 0 || f.check_note) && (
        <Disclosure quiet summary={refs.length ? `Evidence (${refs.length})` : "Check note"}>
          <div className="stack-sm">
            {refs.map((id) => (
              <Quote key={id} id={id} ev={ev} />
            ))}
            {f.check_note && (
              <p className="small muted">
                <strong>Semantic check:</strong> {f.check_note}
              </p>
            )}
          </div>
        </Disclosure>
      )}
    </li>
  );
}

function SummaryCard({ brief }: { brief: Brief }) {
  const s = brief.summary;
  const level = s.evidence_strength.level;
  const lit = STRENGTH_STEPS.indexOf(level) + 1;
  return (
    <section className="card" aria-labelledby="summary-h" id="summary">
      <h2 id="summary-h" className="h3" style={{ marginBottom: 20 }}>Executive summary</h2>
      <div className="summary-grid">
        <div className="stack-lg">
          <div className="summary-block">
            <h3>Key findings</h3>
            {s.key_findings.length ? (
              <ul className="stack-sm" style={{ listStyle: "none", padding: 0 }}>
                {s.key_findings.map((k) => (
                  <li key={k.id} className="row" style={{ alignItems: "flex-start", flexWrap: "nowrap" }}>
                    <EvidenceLabel label="verified" />
                    <span>{k.text} <span className="ref">{k.id}</span></span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted">No finding could be verified against its sources.</p>
            )}
          </div>
          <div className="summary-block">
            <h3>Opportunities</h3>
            {s.opportunities.length ? <ul>{s.opportunities.map((o) => <li key={o}>{o}</li>)}</ul> : <p className="muted">None identified.</p>}
          </div>
        </div>
        <div className="stack-lg">
          <div className="summary-block">
            <h3>Evidence strength</h3>
            <div className="strength">
              <b>{level}</b>
              <span className="muted small">
                {s.evidence_strength.verified_findings} verified findings from {s.evidence_strength.distinct_sources} sources
              </span>
            </div>
            <div className="meter" aria-hidden="true">
              {STRENGTH_STEPS.map((x, i) => <span key={x} className={i < lit ? "on" : ""} />)}
            </div>
            <p className="small subtle" style={{ marginTop: 8 }}>Worked out by code. Rule: {s.evidence_strength.rule}.</p>
          </div>
          <div className="summary-block">
            <h3>Top risks</h3>
            {s.top_risks.length ? (
              <ul className="stack-sm" style={{ listStyle: "none", padding: 0 }}>
                {s.top_risks.map((r) => (
                  <li key={r.id} className="row" style={{ alignItems: "flex-start", flexWrap: "nowrap" }}>
                    <span className="risk-score" title="likelihood × impact">{r.score}</span>
                    <span>{r.scenario}</span>
                  </li>
                ))}
              </ul>
            ) : <p className="muted">None identified.</p>}
          </div>
          <div className="summary-block">
            <h3>Unknowns</h3>
            {s.unknowns.length ? <ul>{s.unknowns.map((u) => <li key={u}>{u}</li>)}</ul> : <p className="muted">None listed.</p>}
          </div>
        </div>
      </div>
    </section>
  );
}

export function BriefView({ brief, actions, notice }: { brief: Brief; actions?: ReactNode; notice?: ReactNode }) {
  usePrintOpensDetails();
  const ev = useMemo(() => evidenceMap(brief), [brief]);
  const synthetic = brief.meta.mode === "fixture";
  const total = (Object.keys(SECTION_TITLE) as SectionKey[]).reduce((n, k) => n + brief.sections[k].length, 0);
  const toc: [string, string][] = [
    ["summary", "Summary"],
    ...(Object.keys(SECTION_TITLE) as SectionKey[]).map((k) => [`sec-${k}`, SECTION_TITLE[k]] as [string, string]),
    ["risk-register", "Risk register"],
    ["experiments", "Experiments"],
    ["sources", "Sources"],
    ["issues", brief.review ? "Review" : "Open issues"],
    ["advanced", "Advanced"],
  ];

  return (
    <div className="brief-layout">
      <nav className="toc" aria-label="On this page">
        {toc.map(([id, t]) => <a key={id} href={`#${id}`}>{t}</a>)}
      </nav>
      <article className="stack-lg">
        {notice}
        {synthetic && <SyntheticBanner />}
        <header className="brief-head stack">
          <div className="row">
            <StatusChip status={brief.meta.status} />
            <span className="small muted">Research brief · {fmtDate(brief.meta.created_at)}</span>
          </div>
          <h1 className="h2">{brief.request.product}</h1>
          <dl className="dl">
            <dt>Feature</dt><dd>{brief.request.feature}</dd>
            <dt>Objective</dt><dd>{brief.request.objective}</dd>
            {brief.request.audience && <><dt>Audience</dt><dd>{brief.request.audience}</dd></>}
            {brief.request.constraints && <><dt>Constraints</dt><dd>{brief.request.constraints}</dd></>}
          </dl>
          {actions}
        </header>

        <SummaryCard brief={brief} />

        <div className="card-flat stack-sm">
          <h2 className="h4">How to read the labels</h2>
          <Legend />
          <p className="small muted">Labels are decided by code from the checks, never by the model's own say-so. {total} findings in total.</p>
        </div>

        {(Object.keys(SECTION_TITLE) as SectionKey[]).map((k) => (
          <section key={k} id={`sec-${k}`} className="brief-section">
            <h2>{SECTION_TITLE[k]} <span className="count">{brief.sections[k].length} findings</span></h2>
            {brief.sections[k].length ? (
              <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
                {brief.sections[k].map((f) => <FindingItem key={f.id} f={f} ev={ev} />)}
              </ul>
            ) : <p className="muted">No findings in this section.</p>}
          </section>
        ))}

        <section id="risk-register" className="brief-section">
          <h2>Risk register <span className="count">ranked by likelihood × impact</span></h2>
          <div className="card" style={{ padding: 0, overflow: "hidden" }}>
            <table className="table table-stack">
              <thead>
                <tr><th>Score</th><th>Scenario</th><th>Early signal</th><th>Mitigation</th></tr>
              </thead>
              <tbody>
                {brief.risks.map((r) => (
                  <tr key={r.id}>
                    <td data-label="Score"><span className="risk-score" title={`likelihood ${r.likelihood} × impact ${r.impact}`}>{r.score}</span></td>
                    <td data-label="Scenario">
                      {r.scenario}
                      <div className="small subtle">
                        Likelihood {r.likelihood}/5 · impact {r.impact}/5 · {r.evidence.length ? `evidence ${r.evidence.join(", ")}` : "no checked evidence"}
                      </div>
                    </td>
                    <td data-label="Early signal">{r.early_signal}</td>
                    <td data-label="Mitigation">{r.mitigation}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section id="experiments" className="brief-section">
          <h2>Experiments <span className="count">{brief.experiments.length} drafted</span></h2>
          <div className="stack">
            {brief.experiments.map((x) => (
              <div key={x.id} className="card stack">
                <div className="row between">
                  <span className="ref">{x.id}</span>
                  {x.problems.length ? <span className="chip chip-review">Needs work</span> : <span className="chip chip-final">Measurable</span>}
                </div>
                <h3 className="h4" style={{ fontSize: 17 }}>{x.hypothesis}</h3>
                <dl className="dl">
                  <dt>Audience</dt><dd>{x.audience}</dd>
                  <dt>Method</dt><dd>{x.method}</dd>
                  <dt>Primary metric</dt><dd>{x.primary_metric}</dd>
                  <dt>Baseline</dt><dd>{x.baseline}</dd>
                  <dt>Threshold</dt><dd>{x.threshold}</dd>
                  <dt>Duration</dt><dd>{x.duration_days} days</dd>
                  <dt>Guardrails</dt><dd>{x.guardrails.join("; ")}</dd>
                  <dt>Decision rule</dt><dd>{x.decision_rule}</dd>
                </dl>
                {x.problems.length > 0 && (
                  <div className="callout callout-warn small">
                    <strong>Not yet measurable:</strong> {x.problems.join("; ")}.
                  </div>
                )}
              </div>
            ))}
          </div>
        </section>

        <section id="sources" className="brief-section">
          <h2>Sources <span className="count">{brief.sources.length} with checked quotes</span></h2>
          <div className="stack">
            {brief.sources.map((s) => (
              <div key={s.id} className="card source-card">
                <div className="row between" style={{ alignItems: "flex-start" }}>
                  <div>
                    <span className="ref">{s.id}</span>{" "}
                    <a href={safeUrl(s.url)} target="_blank" rel="noopener noreferrer nofollow" style={{ fontWeight: 600 }}>{s.title}</a>
                    <div className="small muted">
                      {s.publisher} · {s.published ? `published ${fmtDate(s.published)}` : "publication date unknown"} · read {fmtDate(s.accessed)}
                    </div>
                  </div>
                  <span className="chip">{s.quality}</span>
                </div>
                {s.caveats.length > 0 && (
                  <div className="caveats">
                    {s.caveats.map((c) => <span key={c} className="chip chip-review">{c}</span>)}
                  </div>
                )}
                <Disclosure quiet summary={`Quotes used (${s.excerpts.length})`}>
                  <div className="stack-sm">
                    {s.excerpts.map((e) => (
                      <div key={e.id}>
                        <blockquote className="quote">“{e.quote}”</blockquote>
                        <div className="quote-meta"><span className="ref">{e.id}</span> · {e.relevance} relevance</div>
                      </div>
                    ))}
                  </div>
                </Disclosure>
              </div>
            ))}
          </div>
        </section>

        <section id="issues" className="brief-section">
          {brief.review ? (
            <>
              <h2>Review</h2>
              <div className="card stack">
                <p>
                  Finalized by <strong>{brief.review.reviewer}</strong> on {fmtDateTime(brief.review.finalized_at)}, after{" "}
                  {brief.review.review_seconds < 90 ? `${brief.review.review_seconds} seconds` : `${Math.round(brief.review.review_seconds / 60)} minutes`} of review.
                </p>
                {brief.review.acknowledgements.length > 0 && (
                  <ul className="stack-sm">
                    {brief.review.acknowledgements.map((a) => {
                      const issue = brief.issues.find((i) => i.id === a.issue);
                      return (
                        <li key={a.issue}>
                          <span className="ref">{a.issue}</span> {issue?.message}
                          <div className="small muted">Reviewer note: {a.note}</div>
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>
            </>
          ) : (
            <>
              <h2>Open issues <span className="count">{brief.issues.length} to acknowledge before finalizing</span></h2>
              <div className="card">
                {brief.issues.length ? brief.issues.map((i) => (
                  <div key={i.id} className="issue">
                    <span className="ref">{i.id}</span>
                    <div>
                      <div>{i.message}</div>
                      <div className="small subtle">{i.severity} · {i.type.replace(/_/g, " ")}</div>
                    </div>
                  </div>
                )) : <p className="muted">No open issues.</p>}
              </div>
            </>
          )}
        </section>

        <section id="advanced" className="brief-section">
          <Disclosure summary="Advanced: how this brief was made">
            <div className="stack-lg" style={{ paddingTop: 8 }}>
              <div className="stack-sm">
                <h3 className="h4">Research plan</h3>
                <p className="small muted">Approved by: {brief.meta.plan_approved_by || "not recorded"}</p>
                <ul className="small">
                  {(brief.plan?.questions || []).map((q) => (
                    <li key={q.question}><strong>{SECTION_TITLE[q.section]}:</strong> {q.question} <span className="subtle">Searches: {q.queries.join("; ")}</span></li>
                  ))}
                </ul>
              </div>
              <div className="stack-sm">
                <h3 className="h4">What was left out</h3>
                <ul className="small">
                  {brief.excluded.refused_urls.map((r) => <li key={r.url}><span className="mono">{r.url}</span>: not read ({r.reason})</li>)}
                  {brief.excluded.rejected_quotes.map((q) => <li key={q.id}><span className="ref">{q.id}</span> “{q.quote}” rejected: {q.flags.map(flagText).join(" ")}</li>)}
                  {brief.excluded.merged_duplicates.map((d) => <li key={d.text}>Duplicate merged: “{d.text}”</li>)}
                  {brief.excluded.pages_without_usable_quotes.map((p) => <li key={p.url}>Read with no usable quote: {p.title}</li>)}
                </ul>
              </div>
              <div className="stack-sm">
                <h3 className="h4">Usage</h3>
                <p className="small">
                  {brief.usage.searches} searches · {brief.usage.fetches} pages read · {brief.usage.model_calls} model calls ·{" "}
                  {synthetic ? "recorded test costs, not real spending" : `$${brief.usage.cost_usd.toFixed(2)}`}
                </p>
                <p className="small muted">Provider: {brief.meta.provider} · engine {brief.meta.engine_version}</p>
              </div>
              <div className="stack-sm">
                <h3 className="h4">Integrity</h3>
                <p className="small muted">SHA-256 of the whole brief as canonical JSON. Any change to a quote, caveat, label or note changes it.</p>
                <p className="hash">{brief.sha256}</p>
              </div>
            </div>
          </Disclosure>
        </section>
      </article>
    </div>
  );
}
