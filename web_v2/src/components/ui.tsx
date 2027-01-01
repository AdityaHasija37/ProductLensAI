import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import type { AnchorHTMLAttributes, ReactNode } from "react";
import { navigate } from "../lib";
import type { Label } from "../types";

// ---------------------------------------------------------------- Link (client-side navigation)

export function Link({ to, children, ...rest }: { to: string; children: ReactNode } & AnchorHTMLAttributes<HTMLAnchorElement>) {
  const external = /^(https?:|mailto:)/.test(to) || to.startsWith("/academic") || to.startsWith("/v2/api");
  return (
    <a
      href={to}
      {...(external && /^https?:/.test(to) ? { target: "_blank", rel: "noopener noreferrer" } : {})}
      {...rest}
      onClick={(e) => {
        rest.onClick?.(e);
        if (external || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;
        e.preventDefault();
        navigate(to);
      }}
    >
      {children}
    </a>
  );
}

export function ButtonLink({ to, variant = "primary", size, children }: { to: string; variant?: "primary" | "secondary" | "ghost"; size?: "sm" | "lg"; children: ReactNode }) {
  return (
    <Link to={to} className={`btn btn-${variant}${size ? ` btn-${size}` : ""}`}>
      {children}
    </Link>
  );
}

// ---------------------------------------------------------------- evidence label

const LABEL_TEXT: Record<Label, string> = {
  verified: "Verified",
  interpretation: "Interpretation",
  hypothesis: "Hypothesis",
  unknown: "Unknown",
};
export const LABEL_HELP: Record<Label, string> = {
  verified: "Every cited quote was found word for word in its source, its numbers match, and the semantic check agrees.",
  interpretation: "A reasoned reading that builds on verified evidence, or a claim the evidence only partly supports.",
  hypothesis: "Not supported by checked evidence. Treat it as an idea to test.",
  unknown: "Something the sources could not answer.",
};

export function EvidenceLabel({ label }: { label: Label }) {
  return (
    <span className={`label label-${label}`} title={LABEL_HELP[label]}>
      {LABEL_TEXT[label]}
    </span>
  );
}

export function Legend() {
  return (
    <div className="legend" aria-label="What the labels mean">
      {(Object.keys(LABEL_TEXT) as Label[]).map((l) => (
        <span key={l}>
          <EvidenceLabel label={l} /> {LABEL_HELP[l].split(".")[0]}.
        </span>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------- disclosure

export function Disclosure({ summary, children, quiet, open }: { summary: ReactNode; children: ReactNode; quiet?: boolean; open?: boolean }) {
  return (
    <details className={`disclosure${quiet ? " disclosure-quiet" : ""}`} open={open}>
      <summary>{summary}</summary>
      <div className="disclosure-body">{children}</div>
    </details>
  );
}

// ---------------------------------------------------------------- dialog (native <dialog>: focus trap and Esc built in)

export function Dialog({ open, onClose, title, children, footer, labelledBy }: {
  open: boolean; onClose: () => void; title: ReactNode; children: ReactNode; footer: ReactNode; labelledBy: string;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  return (
    <dialog ref={ref} className="dialog" aria-labelledby={labelledBy} onClose={onClose} onCancel={onClose}>
      <div className="dialog-head">
        <h2 id={labelledBy} className="h3">{title}</h2>
      </div>
      <div className="dialog-body">{children}</div>
      <div className="dialog-foot">{footer}</div>
    </dialog>
  );
}

// ---------------------------------------------------------------- toasts

const ToastCtx = createContext<(msg: string) => void>(() => {});
export const useToast = () => useContext(ToastCtx);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<{ id: number; msg: string }[]>([]);
  const push = useCallback((msg: string) => {
    const id = Date.now() + Math.random();
    setItems((xs) => [...xs, { id, msg }]);
    setTimeout(() => setItems((xs) => xs.filter((x) => x.id !== id)), 4200);
  }, []);
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {items.map((t) => (
          <div key={t.id} className="toast">{t.msg}</div>
        ))}
      </div>
    </ToastCtx.Provider>
  );
}

// ---------------------------------------------------------------- step list

export interface Step { title: string; detail?: string; state: "done" | "current" | "todo" }

export function StepList({ steps, label }: { steps: Step[]; label: string }) {
  return (
    <ol className="steps" aria-label={label}>
      {steps.map((s, i) => (
        <li key={s.title} className={`step step-${s.state}`} aria-current={s.state === "current" ? "step" : undefined}>
          <div className="step-title">
            <span className="step-num" aria-hidden="true">{s.state === "done" ? "✓" : i + 1}</span>
            {s.title}
          </div>
          {s.detail && <div className="step-detail">{s.detail}</div>}
        </li>
      ))}
    </ol>
  );
}

// ---------------------------------------------------------------- states

export function Skeleton({ lines = 4 }: { lines?: number }) {
  return (
    <div className="stack" aria-busy="true" aria-label="Loading">
      <div className="skel" style={{ height: 36, width: "60%" }} />
      {Array.from({ length: lines }, (_, i) => (
        <div key={i} className="skel" style={{ height: 16, width: `${90 - i * 9}%` }} />
      ))}
    </div>
  );
}

export function ErrorState({ message, retry }: { message: string; retry?: () => void }) {
  return (
    <div className="callout callout-danger" role="alert">
      <strong>Something went wrong.</strong> {message}
      {retry && (
        <div style={{ marginTop: 10 }}>
          <button className="btn btn-secondary btn-sm" onClick={retry}>Try again</button>
        </div>
      )}
    </div>
  );
}

export function Field({ id, label, hint, error, optional, children }: {
  id: string; label: string; hint?: ReactNode; error?: string; optional?: boolean; children: ReactNode;
}) {
  return (
    <div className="field">
      <label className="field-label" htmlFor={id}>
        {label} {optional && <span className="opt">(optional)</span>}
      </label>
      {children}
      {hint && !error && <div className="field-hint" id={`${id}-hint`}>{hint}</div>}
      {error && <div className="field-error" id={`${id}-error`}>{error}</div>}
    </div>
  );
}

export function Logo({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="8" fill="#3730a3" />
      <circle cx="14" cy="14" r="6.5" fill="none" stroke="#fff" strokeWidth="3" />
      <path d="M19 19l5.5 5.5" stroke="#fff" strokeWidth="3" strokeLinecap="round" />
    </svg>
  );
}
