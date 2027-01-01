import { useEffect } from "react";
import { ButtonLink } from "../components/ui";
import { api, useLoad } from "../lib";

export function AboutPage() {
  const [config] = useLoad(() => api.config(), []);
  useEffect(() => {
    document.title = "About · ProductLens AI";
    if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
  }, []);
  const links = config?.links;

  return (
    <div className="wrap page">
      <div className="read stack-lg">
        <div className="stack">
          <div className="eyebrow">About ProductLens</div>
          <h1 className="h1">How it works, and where its limits are</h1>
          <p className="lead">
            ProductLens is a research assistant for product decisions. It looks for evidence on the open web, keeps the
            exact words a source used, and lets code decide what counts as verified.
          </p>
        </div>

        <section className="stack">
          <h2 className="h3">The research pipeline</h2>
          <ol className="stack-sm">
            <li><strong>Plan.</strong> A model drafts 3–8 research questions with search queries. You approve or edit them before anything is searched.</li>
            <li><strong>Discover.</strong> Searches return candidate pages. Blocked domains, local addresses and duplicates are removed first.</li>
            <li><strong>Read.</strong> Each page must allow it in robots.txt. A model copies short quotes, and code checks each one appears word for word on the page.</li>
            <li><strong>Synthesize.</strong> A model proposes findings, each marked as evidence, interpretation, hypothesis or unknown and citing quote ids. Code merges duplicates and assigns ids.</li>
            <li><strong>Check.</strong> Code confirms every number in a finding appears in its quotes. A strict semantic check asks whether the quotes support the claim. Code then decides the final label.</li>
            <li><strong>Experiments.</strong> A model drafts tests. Code checks each has a measurable threshold, a decision rule that uses it, and guardrails that differ from the main metric.</li>
            <li><strong>Review.</strong> You acknowledge every open issue before the brief is finalized. The brief carries a digital fingerprint (a SHA-256 hash), so any change after review shows up, and the Markdown, HTML and printed versions all come from the same data.</li>
          </ol>
        </section>

        <section className="stack">
          <h2 className="h3">Sources and permissions</h2>
          <ul className="stack-sm">
            <li>Only public web pages, and only where robots.txt allows. If robots.txt can't be read, the page is skipped.</li>
            <li>Some domains are never read automatically, whatever the search returns.</li>
            <li>Only short quotes (300 characters at most) are kept, with a link to the source. Full page text is not stored.</li>
            <li>Each source shows when it was published and read, what kind of publisher it is, and any caveats.</li>
          </ul>
        </section>

        <section className="stack">
          <h2 className="h3">Limitations</h2>
          <ul className="stack-sm">
            <li>The checks confirm a quote exists and its numbers match. They do not confirm the source is correct or representative.</li>
            <li>The semantic check is a model and can be wrong in either direction.</li>
            <li>Source types are only classified for government, academic and forum sites. Others show as “not classified” rather than being guessed.</li>
            <li>No paywalled, private or company-internal data, and no market sizing from paid databases.</li>
            <li>Live research is switched off in this public version because it needs a paid AI service. The example uses synthetic data.</li>
          </ul>
        </section>

        <section className="stack" id="privacy" aria-labelledby="privacy-title">
          <h2 id="privacy-title" className="h3">Privacy</h2>
          <ul className="stack-sm">
            <li><strong>Without an account,</strong> what you save stays in this browser. The server checks a form when
              you save it and builds the finalized copy when you finish a review, but it doesn't keep either.</li>
            <li><strong>With an account,</strong> your email address and sign-in are handled by Supabase, which also stores
              your saved drafts, finalized briefs and share links. Only this site's server reads that data, and only for
              you. A share link makes that one brief readable to anyone who has the link, without your email.</li>
            <li><strong>Sign-in emails</strong> are sent by Supabase. Your email is used for nothing else.</li>
            <li><strong>No tracking:</strong> no analytics, no advertising and no cookies. The server's logs record which
              pages were requested, without the form contents or the codes in sign-in links. The hosting service keeps its
              own standard request logs.</li>
            <li><strong>Deleting:</strong> delete any item from My Research. To delete your account and everything in it,
              go to My Research, then "Your account".</li>
          </ul>
        </section>

        <section className="card-flat stack">
          <h2 className="h3">The academic version</h2>
          <p>
            ProductLens began as Aditya Hasija's final project for INFO 7375 (Prompt Engineering for Generative AI) at
            Northeastern University, Fall 2026. That version was evaluated as submitted and is kept unchanged: you can use
            it at <a href="/academic/">/academic/</a>, and the exact code is preserved in a tagged release.
          </p>
          <p className="muted">
            This site, ProductLens 2.0, is continued development after the course. It is not part of the evaluated
            submission, and nothing here changes the academic results.
          </p>
          <div className="row">
            <a className="btn btn-secondary btn-sm" href="/academic/">Open the academic version</a>
            {links && <a className="btn btn-ghost btn-sm" href={links.academic_release} target="_blank" rel="noopener noreferrer">Tagged release on GitHub</a>}
          </div>
        </section>

        <section className="stack">
          <h2 className="h3">Built by</h2>
          <p>
            Designed and built by Aditya Hasija.{" "}
            {links && <>Source code on <a href={links.github} target="_blank" rel="noopener noreferrer">GitHub</a>; more work on <a href={links.portfolio} target="_blank" rel="noopener noreferrer">his portfolio</a>.</>}
          </p>
          <div><ButtonLink to="/examples/saved-cart-reminders" variant="secondary">See the example brief</ButtonLink></div>
        </section>
      </div>
    </div>
  );
}
