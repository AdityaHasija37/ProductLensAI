import { EvidenceLabel, ButtonLink, Link } from "../components/ui";
import { api, useLoad } from "../lib";
import type { Brief } from "../types";

const EXAMPLE = "/examples/saved-cart-reminders";

function BriefPreview({ brief }: { brief: Brief | null }) {
  const findings = brief ? [...brief.sections.market, ...brief.sections.customer, ...brief.sections.risk] : [];
  const show = ["verified", "hypothesis", "interpretation"]
    .map((l) => findings.find((f) => f.label === l))
    .filter(Boolean) as Brief["sections"]["market"];
  return (
    <div className="frame" aria-label="Preview of a research brief">
      <div className="frame-bar" aria-hidden="true"><span /><span /><span /></div>
      <div className="frame-inner stack">
        <div className="row between">
          <span className="chip chip-review chip-dot">Needs review</span>
          <span className="chip chip-synthetic">Synthetic example</span>
        </div>
        <div>
          <div style={{ fontWeight: 650, fontSize: 16 }}>{brief?.request.product ?? "Research brief"}</div>
          <div className="muted small" style={{ marginTop: 2 }}>{brief?.request.feature ?? ""}</div>
        </div>
        <hr className="divider" />
        {brief ? show.map((f) => (
          <div key={f.id} className="stack-sm">
            <div className="row"><EvidenceLabel label={f.label} /><span className="ref">{f.id}</span></div>
            <div>{f.text}</div>
            {f.flags[0]?.startsWith("number_not_in_quote") && (
              <div className="flag small">The number {f.flags[0].split(":")[1]} does not appear in the cited quote.</div>
            )}
          </div>
        )) : <div className="skel" style={{ height: 120 }} />}
        <hr className="divider" />
        <div className="row between small muted">
          <span>{brief ? `${brief.sources.length} sources · ${brief.issues.length} open issues` : ""}</span>
          <Link to={EXAMPLE}>Open the full brief →</Link>
        </div>
      </div>
    </div>
  );
}

export function HomePage() {
  const [brief] = useLoad(() => api.example("saved-cart-reminders"), []);
  return (
    <>
      <section className="hero">
        <div className="wrap hero-grid">
          <div>
            <div className="eyebrow">Product research, checked</div>
            <h1 className="h1" style={{ marginTop: 14 }}>Validate product ideas with evidence, not assumptions.</h1>
            <p className="lead">
              Describe a feature idea. ProductLens researches it on the open web and shows exactly which source says
              what. It flags the risks and drafts experiments you can run. You approve the research plan and finalize the brief.
            </p>
            <div className="hero-cta">
              <ButtonLink to={EXAMPLE} size="lg">Try an example</ButtonLink>
              <ButtonLink to="/new" variant="secondary" size="lg">Start your research</ButtonLink>
            </div>
          </div>
          <BriefPreview brief={brief} />
        </div>
      </section>

      <section className="section section-alt" aria-labelledby="how-h">
        <div className="wrap">
          <div className="section-head">
            <div className="eyebrow">How it works</div>
            <h2 id="how-h" className="h2">From an idea to a brief you can defend</h2>
          </div>
          <div className="grid-3">
            {[
              ["Describe the idea", "Give the product, the feature and what success looks like. Templates help you start."],
              ["Approve the research plan", "Review the questions ProductLens will research and edit them before any searching starts."],
              ["Review the checked brief", "Read the findings with their evidence, acknowledge the open issues, then export or share."],
            ].map(([t, d], i) => (
              <div key={t} className="feature">
                <div className="num">{i + 1}</div>
                <h3>{t}</h3>
                <p>{d}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="section" aria-labelledby="diff-h">
        <div className="wrap grid-2" style={{ gap: 56, alignItems: "start" }}>
          <div className="section-head" style={{ marginBottom: 0 }}>
            <div className="eyebrow">Not another chatbot</div>
            <h2 id="diff-h" className="h2">Every claim shows its work</h2>
            <p className="muted">
              A chat answer sounds equally sure whether it is right or not. ProductLens separates what the sources say
              from what is inferred or guessed, and lets code check the difference.
            </p>
          </div>
          <div>
            {[
              ["Every finding links to an exact quote,", "and code checks the quote is really on the source page and that its numbers match."],
              ["Evidence, interpretation, hypothesis and unknown are labelled separately,", "by code rather than by the model's say-so."],
              ["You approve the research plan before any searching,", "and finalize the brief yourself before sharing it."],
              ["Experiments come with metrics, thresholds, guardrails and a decision rule,", "not general advice."],
            ].map(([a, b]) => (
              <div key={a} className="diff">
                <span className="check" aria-hidden="true">✓</span>
                <p><strong>{a}</strong> <span className="muted">{b}</span></p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="section section-alt" aria-labelledby="uses-h">
        <div className="wrap">
          <div className="section-head">
            <div className="eyebrow">Use cases</div>
            <h2 id="uses-h" className="h2">For product managers and founders deciding what to build</h2>
          </div>
          <div className="grid-4">
            {[
              ["Feature validation", "Check whether a feature solves a real problem before it takes roadmap time."],
              ["Pricing or packaging change", "Find what is known about the change, and the risks to watch."],
              ["Onboarding change", "Gather evidence on drop-off and draft a test with clear guardrails."],
              ["New customer segment", "See what the open web says about a segment's needs and objections."],
            ].map(([t, d]) => (
              <div key={t} className="card feature">
                <h3 style={{ marginTop: 0 }}>{t}</h3>
                <p>{d}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="section" aria-labelledby="modes-h">
        <div className="wrap">
          <div className="section-head">
            <div className="eyebrow">Modes</div>
            <h2 id="modes-h" className="h2">What you can do here today</h2>
          </div>
          <div className="grid-2">
            <div className="mode stack-sm">
              <div className="row between"><h3 className="h3">Example research</h3><span className="chip chip-final chip-dot">Available</span></div>
              <p className="muted">
                A complete brief produced by the real engine from synthetic test data. Explore the evidence, see what the
                checks caught, and try the review and finalize step.
              </p>
              <div style={{ paddingTop: 8 }}><ButtonLink to={EXAMPLE} variant="secondary">Open the example</ButtonLink></div>
            </div>
            <div className="mode mode-off stack-sm">
              <div className="row between"><h3 className="h3">Live research</h3><span className="chip chip-draft chip-dot">Switched off</span></div>
              <p className="muted">
                Researching your own idea needs a paid AI service, and this portfolio version runs at no cost, so live
                research is off. You can still describe your idea and save it as a draft in this browser.
              </p>
              <div style={{ paddingTop: 8 }}><ButtonLink to="/new" variant="secondary">Draft your research</ButtonLink></div>
            </div>
          </div>
        </div>
      </section>

      <section className="section section-alt" aria-labelledby="limits-h">
        <div className="wrap read stack">
          <div className="eyebrow">Limitations</div>
          <h2 id="limits-h" className="h2">What ProductLens does not do</h2>
          <p className="muted">
            It reads public web pages only: no paywalled, private or company-internal data, and no market sizing from paid
            databases. Code checks that each quote is really on its page and that the numbers match, but not that the
            source is right. The semantic check is itself a model and can be wrong. A brief is a starting point for a
            decision, so it needs a human review. <Link to="/about">More on how it works →</Link>
          </p>
        </div>
      </section>
    </>
  );
}
