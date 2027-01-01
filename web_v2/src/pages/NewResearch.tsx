import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { useSession } from "../auth";
import { ButtonLink, ErrorState, Field, Link, Skeleton, useToast } from "../components/ui";
import { api, me, navigate, research, useLoad } from "../lib";
import type { ResearchRequest } from "../types";

const LIMITS = { product: 120, feature: 400, objective: 300, audience: 200, constraints: 300 };

const TEMPLATES: Record<string, { label: string; req: ResearchRequest }> = {
  feature: {
    label: "Feature validation",
    req: { product: "", feature: "Describe the feature in one or two sentences", objective: "Decide whether this feature is worth building, and how to test it before committing" },
  },
  pricing: {
    label: "Pricing change",
    req: { product: "", feature: "Describe the pricing or packaging change", objective: "Understand how customers may react and what could go wrong, and design a safe test" },
  },
  onboarding: {
    label: "Onboarding change",
    req: { product: "", feature: "Describe the change to onboarding or activation", objective: "Find what drives drop-off today and design a test with clear guardrails" },
  },
  market: {
    label: "New customer segment",
    req: { product: "", feature: "Describe the segment and what you would offer them", objective: "Learn the segment's needs and objections and decide whether to pursue it" },
  },
};

const EMPTY: ResearchRequest = { product: "", feature: "", objective: "", audience: "", constraints: "" };

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

export function NewResearchPage({ draftId }: { draftId?: string }) {
  const session = useSession();
  // Drafts saved to an account have UUID ids; drafts kept in this browser have short local ids.
  const inAccount = !!draftId && UUID_RE.test(draftId);
  const [remote, remoteError, reload] = useLoad(
    () => (inAccount ? (session ? me.get(draftId!) : Promise.reject(new Error("Sign in to open this draft."))) : Promise.resolve(null)),
    [draftId, !!session],
  );
  if (inAccount) {
    if (remoteError) return <div className="wrap page"><ErrorState message={remoteError} retry={session ? reload : undefined} /></div>;
    if (!remote) return <div className="wrap page read"><Skeleton lines={6} /></div>;
    return <Form key={remote.id} initial={remote.request || EMPTY} savedId={remote.id} where="account" />;
  }
  const existing = draftId ? research.get(draftId) : undefined;
  return <Form initial={existing?.request || EMPTY} savedId={existing?.id || null} where={session ? "account" : "browser"} />;
}

function Form({ initial, savedId, where }: { initial: ResearchRequest; savedId: string | null; where: "account" | "browser" }) {
  const [req, setReq] = useState<ResearchRequest>({ ...EMPTY, ...initial });
  const [errors, setErrors] = useState<Partial<Record<keyof ResearchRequest, string>>>({});
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState<string | null>(savedId);
  const [config] = useLoad(() => api.config(), []);
  const toast = useToast();
  // A browser draft stays in the browser; "Move to my account" on My Research moves it.
  const toAccount = where === "account" && (!saved || UUID_RE.test(saved));

  useEffect(() => {
    document.title = "New research · ProductLens AI";
  }, []);

  function set<K extends keyof ResearchRequest>(k: K, v: string) {
    setReq((r) => ({ ...r, [k]: v.replace(/[\r\n]+/g, " ") }));
    setErrors((e) => ({ ...e, [k]: undefined }));
  }

  function applyTemplate(key: string) {
    const t = TEMPLATES[key];
    if (!t) return;
    setReq((r) => ({ ...r, feature: r.feature || "", objective: r.objective || t.req.objective }));
    setPlaceholderFeature(t.req.feature);
  }
  const [placeholderFeature, setPlaceholderFeature] = useState("e.g. One push notification reminding shoppers about a cart they saved but did not check out");

  async function submit(e: FormEvent) {
    e.preventDefault();
    const missing: typeof errors = {};
    (["product", "feature", "objective"] as const).forEach((k) => {
      if (!req[k].trim()) missing[k] = "Required.";
    });
    if (Object.keys(missing).length) {
      setErrors(missing);
      document.getElementById(Object.keys(missing)[0])?.focus();
      return;
    }
    setBusy(true);
    try {
      const res = await api.validate(req);
      if (!res.valid) {
        const field = (res.error || "").match(/^request\.(\w+)/)?.[1] as keyof ResearchRequest | undefined;
        setErrors(field ? { [field]: res.error!.replace(/^request\.\w+:\s*/, "") } : { product: res.error });
        return;
      }
      if (toAccount) {
        const item = saved ? await me.updateDraft(saved, res.request!) : await me.saveDraft(res.request!);
        if (!saved) navigate(`/new/${item.id}`, { replace: true });
        setSaved(item.id);
        toast("Draft saved to your account.");
      } else {
        const id = saved || `draft-${research.newId()}`;
        research.save({ id, title: req.product.trim(), status: "draft", updated: new Date().toISOString(), request: res.request });
        setSaved(id);
        toast("Draft saved in this browser.");
      }
    } catch (err) {
      toast((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const live = config?.live;

  return (
    <div className="wrap page">
      <div className="read stack-lg">
        <div className="stack">
          <div className="eyebrow">New research</div>
          <h1 className="h1">What do you want to validate?</h1>
          <p className="lead">Three fields are enough. ProductLens turns them into a research plan you approve before anything is searched.</p>
        </div>

        <div className="callout callout-info" role="note">
          <strong>Live research is switched off in this public version.</strong>{" "}
          {live?.reason ? live.reason.replace(/^Live research is switched off in this public version\.\s*/, "") : ""}{" "}
          You can still describe your idea and save it as a draft. <Link to="/examples/saved-cart-reminders">See a finished example →</Link>
        </div>

        <form className="card stack-lg" onSubmit={submit} noValidate>
          <div className="row between">
            <h2 className="h3">Your idea</h2>
            <label className="row small muted" style={{ gap: 8 }}>
              <span>Start from a template</span>
              <select className="select" style={{ width: "auto", padding: "6px 10px", fontSize: 14 }} defaultValue="" onChange={(e) => applyTemplate(e.target.value)}>
                <option value="" disabled>Choose…</option>
                {Object.entries(TEMPLATES).map(([k, t]) => <option key={k} value={k}>{t.label}</option>)}
              </select>
            </label>
          </div>
          <Field id="product" label="Product" hint="The product or company the feature belongs to." error={errors.product}>
            <input id="product" className="input" maxLength={LIMITS.product} value={req.product} placeholder="e.g. A grocery delivery app"
              aria-invalid={!!errors.product} aria-describedby={errors.product ? "product-error" : "product-hint"} onChange={(e) => set("product", e.target.value)} />
          </Field>
          <Field id="feature" label="Feature or change" hint="What you are thinking of building or changing." error={errors.feature}>
            <textarea id="feature" className="textarea" maxLength={LIMITS.feature} value={req.feature} placeholder={placeholderFeature}
              aria-invalid={!!errors.feature} aria-describedby={errors.feature ? "feature-error" : "feature-hint"} onChange={(e) => set("feature", e.target.value)} />
            <div className="counter">{req.feature.length}/{LIMITS.feature}</div>
          </Field>
          <Field id="objective" label="What success looks like" hint="The decision this research should help you make." error={errors.objective}>
            <textarea id="objective" className="textarea" maxLength={LIMITS.objective} value={req.objective} placeholder="e.g. Decide whether reminders are worth testing, and how to test them safely"
              aria-invalid={!!errors.objective} aria-describedby={errors.objective ? "objective-error" : "objective-hint"} onChange={(e) => set("objective", e.target.value)} />
            <div className="counter">{req.objective.length}/{LIMITS.objective}</div>
          </Field>
          <div className="grid-2">
            <Field id="audience" label="Audience" optional error={errors.audience}>
              <input id="audience" className="input" maxLength={LIMITS.audience} value={req.audience || ""} placeholder="e.g. Weekly shoppers in the US"
                onChange={(e) => set("audience", e.target.value)} />
            </Field>
            <Field id="constraints" label="Constraints" optional error={errors.constraints}>
              <input id="constraints" className="input" maxLength={LIMITS.constraints} value={req.constraints || ""} placeholder="e.g. No more than one notification a week"
                onChange={(e) => set("constraints", e.target.value)} />
            </Field>
          </div>
          <div className="row">
            <button className="btn btn-primary" type="submit" disabled={busy}>{busy ? "Saving…" : saved ? "Save changes" : "Save draft"}</button>
            <button className="btn btn-secondary" type="button" disabled title="Live research is switched off in this public version">Draft research plan</button>
          </div>
          {saved && (
            <div className="callout callout-info small">
              {toAccount
                ? <>Saved to your account in <Link to="/research">My Research</Link>. Only you can see it.{" "}</>
                : <>Saved in <Link to="/research">My Research</Link>. It stays in this browser only; nothing is sent anywhere or stored on the server.{" "}</>}
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => navigate("/research")}>Go to My Research</button>
            </div>
          )}
        </form>

        <div className="card-flat stack">
          <h2 className="h4">Want to see the whole journey?</h2>
          <p className="muted small">The example shows the approved plan, the evidence, what the checks caught, and the review and finalize step.</p>
          <div><ButtonLink to="/examples/saved-cart-reminders" variant="secondary" size="sm">Open the example brief</ButtonLink></div>
        </div>
      </div>
    </div>
  );
}
