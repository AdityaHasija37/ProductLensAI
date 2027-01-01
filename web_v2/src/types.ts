// Shapes of the engine's brief JSON (engine/brief.py, format productlens-brief/2).

export type Label = "verified" | "interpretation" | "hypothesis" | "unknown";
export type SectionKey = "market" | "customer" | "risk";

export interface Finding {
  id: string;
  section: SectionKey;
  kind: string;
  label: Label;
  text: string;
  evidence: string[];
  builds_on: string[];
  sources: string[];
  flags: string[];
  check_note?: string;
}

export interface Risk {
  id: string;
  scenario: string;
  likelihood: number;
  impact: number;
  score: number;
  early_signal: string;
  mitigation: string;
  evidence: string[];
}

export interface Experiment {
  id: string;
  hypothesis: string;
  audience: string;
  method: string;
  primary_metric: string;
  baseline: string;
  threshold: string;
  duration_days: number;
  guardrails: string[];
  decision_rule: string;
  problems: string[];
}

export interface Excerpt {
  id: string;
  quote: string;
  relevance: string;
}

export interface Source {
  id: string;
  title: string;
  publisher: string;
  url: string;
  accessed: string;
  published: string | null;
  age_days: number | null;
  quality: string;
  caveats: string[];
  excerpts: Excerpt[];
}

export interface Issue {
  id: string;
  type: string;
  severity: "blocking" | "warning";
  refs: string[];
  message: string;
}

export interface Review {
  reviewer: string;
  review_seconds: number;
  finalized_at: string;
  acknowledgements: { issue: string; note: string }[];
}

export interface ResearchRequest {
  product: string;
  feature: string;
  objective: string;
  audience?: string;
  constraints?: string;
}

export interface Brief {
  format: string;
  meta: {
    run_id: string;
    status: "needs_review" | "partial" | "finalized";
    mode: string;
    engine_version: string;
    created_at: string;
    assembled_at: string;
    provider: string;
    models: Record<string, string>;
    prompt_pins: Record<string, string>;
    plan_approved_by: string | null;
    note: string | null;
  };
  request: ResearchRequest;
  plan: { questions: { section: SectionKey; question: string; queries: string[] }[] } | null;
  summary: {
    key_findings: { id: string; text: string }[];
    evidence_strength: { level: string; verified_findings: number; distinct_sources: number; rule: string };
    opportunities: string[];
    top_risks: { id: string; scenario: string; score: number }[];
    unknowns: string[];
  };
  sections: Record<SectionKey, Finding[]>;
  risks: Risk[];
  experiments: Experiment[];
  sources: Source[];
  excluded: {
    refused_urls: { url: string; reason: string; stage: string }[];
    rejected_quotes: { id: string; url: string; quote: string; flags: string[] }[];
    pages_without_usable_quotes: { url: string; title: string }[];
    merged_duplicates: { text: string; kept_as: string }[];
  };
  issues: Issue[];
  review: Review | null;
  usage: { searches: number; fetches: number; model_calls: number; cost_usd: number; by_step: Record<string, number> };
  sha256: string;
}

export interface ExampleSummary {
  id: string;
  product: string;
  feature: string;
  objective: string;
  status: string;
  synthetic: boolean;
  labels: Partial<Record<Label, number>>;
  sources: number;
  issues: number;
  created_at: string;
}

export interface Config {
  version: string;
  live: { enabled: boolean; reason: string };
  links: { github: string; portfolio: string; academic: string; academic_release: string };
  creator: { name: string; url: string };
  accounts: { enabled: false } | { enabled: true; url: string; publishable_key: string };
}

/** An item saved to a signed-in visitor's account (server copy). */
export interface SavedItem {
  id: string;
  kind: "draft" | "brief";
  title: string;
  status: "draft" | "needs_review" | "finalized";
  example_id: string | null;
  created_at: string;
  updated_at: string;
  shared?: boolean;
  request?: ResearchRequest | null;
  brief?: Brief | null;
}

export interface ShareLink {
  token: string;
  research_id?: string;
  created_at: string;
  path?: string;
}
