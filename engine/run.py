"""The research run: a persisted state machine whose steps can be resumed (audit R4).

Statuses: draft -> planning -> awaiting_plan_approval -> researching -> needs_review -> finalized,
plus interrupted (worker stopped: heartbeat went stale), failed (a step raised: resumable),
partial (a budget limit was reached: a labelled partial brief, never finalizable) and cancelled.

Each research step saves its output once; a resumed run skips steps that already have output, so a crash
costs at most the step that was running. Nothing here talks to the network: the provider does.
"""

import uuid
from datetime import datetime, timezone

from . import prompts
from .brief import assemble
from .budget import Budget, BudgetExceeded, RunLimits, RunUsage
from .checks import check_evidence
from .labels import assign_ids, dedupe, label_findings
from .policy import PolicyRefusal, admit, normalize_url, url_problem
from .providers import ProviderError
from .schema import (EXPERIMENTS, EXTRACTION, PLAN, REQUEST, SEMANTIC_CHECK, SYNTHESIS, SchemaError,
                     validate)
from .text import norm_quote, sha256_text

STATUSES = ("draft", "planning", "awaiting_plan_approval", "researching", "needs_review", "finalized",
            "interrupted", "failed", "partial", "cancelled")
STEPS = ("discover", "read", "synthesize", "semantic_check", "experiments", "assemble")
RESUMABLE = ("failed", "interrupted")
HEARTBEAT_STALE_SECONDS = 120


class RunStateError(RuntimeError):
    pass


class InjectedCrash(RuntimeError):
    """Raised by tests (crash_after=...) to simulate the worker dying between steps."""


def _utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0)


class Engine:
    def __init__(self, store, provider, *, limits=RunLimits(), ledger=None, clock=_utc_now,
                 prompt_dir=prompts.DIR):
        self.store, self.provider, self.limits, self.ledger = store, provider, limits, ledger
        self.clock, self.prompt_dir = clock, prompt_dir

    # ---- helpers

    def _now(self):
        return self.clock().isoformat()

    def _state(self, run_id):
        return self.store.load_state(run_id)

    def _save(self, run_id, state, **changes):
        state.update(changes)
        state["updated_at"] = state["heartbeat"] = self._now()
        self.store.save_state(run_id, state)
        return state

    def _budget(self, state):
        usage = RunUsage.from_dict(state.get("usage"))
        return Budget(usage, self.limits, self.ledger, self.clock().date().isoformat())

    def _prompt(self, name):
        text, _ = prompts.load(name, self.prompt_dir)  # raises PromptIntegrityError before any call (R5)
        return text

    def _paid(self, run_id, state, budget, kind, step, call):
        """Reserve, call, charge, persist usage. Every paid action goes through here (R6)."""
        budget.reserve(kind, self.provider.estimate(kind))
        data, cost = call()
        budget.charge(kind, step, cost)
        self._save(run_id, state, usage=budget.usage.to_dict())
        return data

    # ---- lifecycle

    def create(self, request, *, user_id="local", mode="live", run_id=None):
        req = validate(request, REQUEST, "$.request")
        run_id = run_id or uuid.uuid4().hex[:12]
        now = self._now()
        state = {"run_id": run_id, "status": "draft", "mode": mode, "user_id": user_id, "request": req,
                 "provider": self.provider.name, "models": dict(self.provider.models),
                 "prompt_pins": prompts.pins(self.prompt_dir), "created_at": now, "updated_at": now,
                 "heartbeat": now, "usage": RunUsage().to_dict(), "error": None, "plan": None,
                 "plan_approved_by": None}
        self.store.create(run_id, state)
        return run_id

    def plan(self, run_id):
        state = self._state(run_id)
        if state["status"] != "draft":
            raise RunStateError(f"cannot plan a run that is {state['status']}")
        if state["mode"] == "live" and self.ledger is not None:
            self.ledger.start_live_run(state["user_id"], self.clock().date().isoformat())
        prompt = self._prompt("plan")
        self._save(run_id, state, status="planning")
        budget = self._budget(state)
        try:
            raw = self._paid(run_id, state, budget, "model", "plan",
                             lambda: self.provider.plan(state["request"], prompt))
            plan = validate(raw, PLAN, "$.plan")
        except SchemaError as e:
            self._save(run_id, state, status="failed", error={"step": "plan", "type": "schema", "message": str(e)})
            raise
        self._save(run_id, state, status="awaiting_plan_approval", plan=plan)
        return plan

    def approve_plan(self, run_id, *, approved_by, questions=None):
        """The PM approves the plan, optionally after editing the questions (validated again)."""
        state = self._state(run_id)
        if state["status"] != "awaiting_plan_approval":
            raise RunStateError(f"cannot approve a plan for a run that is {state['status']}")
        plan = validate({"questions": questions}, PLAN, "$.plan") if questions is not None else state["plan"]
        self._save(run_id, state, status="researching", plan=plan, plan_approved_by=approved_by)

    def cancel(self, run_id):
        state = self._state(run_id)
        if state["status"] in ("finalized", "cancelled"):
            raise RunStateError(f"run is already {state['status']}")
        self._save(run_id, state, status="cancelled")

    def mark_stale(self, run_id, *, now=None, max_age=HEARTBEAT_STALE_SECONDS):
        """Called by the worker on start-up: a run left 'researching' with an old heartbeat was interrupted."""
        state = self._state(run_id)
        now = now or self.clock()
        if state["status"] in ("researching", "planning"):
            age = (now - datetime.fromisoformat(state["heartbeat"])).total_seconds()
            if age > max_age:
                state["status"] = "interrupted"
                state["error"] = {"step": None, "type": "interrupted",
                                  "message": f"no heartbeat for {int(age)} seconds"}
                self.store.save_state(run_id, state)
        return state["status"]

    def resume(self, run_id, **kw):
        state = self._state(run_id)
        if state["status"] not in RESUMABLE:
            raise RunStateError(f"cannot resume a run that is {state['status']}")
        self._save(run_id, state, status="researching", error=None)
        return self.research(run_id, **kw)

    # ---- research

    def research(self, run_id, *, crash_after=None):
        state = self._state(run_id)
        if state["status"] != "researching":
            raise RunStateError(f"cannot research a run that is {state['status']}")
        # every prompt is checked before the first call of the run, not only when its step comes up (R5)
        texts = {n: self._prompt(n) for n in ("extract", "synthesize", "check", "experiments")}
        budget = self._budget(state)
        handlers = {"discover": self._discover, "read": self._read, "synthesize": self._synthesize,
                    "semantic_check": self._semantic_check, "experiments": self._experiments}
        current = None
        try:
            for step in STEPS[:-1]:
                current = step
                if not self.store.has_step(run_id, step):
                    out = handlers[step](run_id, state, budget, texts)
                    self.store.save_step(run_id, step, out)
                    self._save(run_id, state)
                if crash_after == step:
                    raise InjectedCrash(step)
            current = "assemble"
            brief = self._assemble(run_id, state)
            self._save(run_id, state, status="needs_review")
            return brief
        except BudgetExceeded as e:
            state = self._state(run_id)
            self._save(run_id, state, status="partial",
                       error={"step": current, "type": "budget", "message": str(e), "scope": e.scope})
            return self._assemble(run_id, state, partial={"step": current, "message": str(e)})
        except SchemaError as e:
            state = self._state(run_id)
            self._save(run_id, state, status="failed", error={"step": current, "type": "schema", "message": str(e)})
            raise
        except Exception as e:
            state = self._state(run_id)
            self._save(run_id, state, status="failed",
                       error={"step": current, "type": type(e).__name__, "message": str(e)})
            raise

    def _discover(self, run_id, state, budget, texts):
        seen, candidates, refused, queries = {}, [], [], []
        for qi, q in enumerate(state["plan"]["questions"]):
            for query in q["queries"]:
                queries.append(query)
                results = self._paid(run_id, state, budget, "search", "discover",
                                     lambda query=query: self.provider.search(query))
                for r in results:
                    url = r.get("url", "")
                    problem = url_problem(url)
                    if problem:
                        refused.append({"url": url, "reason": problem, "stage": "discover"})
                        continue
                    key = normalize_url(url)
                    if key in seen:
                        if qi not in seen[key]["questions"]:
                            seen[key]["questions"].append(qi)
                        continue
                    if len(candidates) >= self.limits.max_fetches:
                        continue
                    seen[key] = {"url": key, "title": str(r.get("title", ""))[:200],
                                 "publisher": str(r.get("publisher", ""))[:120], "questions": [qi]}
                    candidates.append(seen[key])
        return {"queries": queries, "candidates": candidates, "refused": refused}

    def _read(self, run_id, state, budget, texts):
        """Fetch each admitted page, extract quotes, and check every quote against the page text.
        Only the quotes, the page hash and the check results are stored; full page text is not kept."""
        cands = self.store.load_step(run_id, "discover")["candidates"]
        nq = len(state["plan"]["questions"])
        pages, evidence, refused, problems = [], [], [], []
        accessed = self.clock().date().isoformat()
        for c in cands:
            try:
                url = admit(c["url"], self.provider.robots_allowed)
            except PolicyRefusal as e:
                refused.append({"url": c["url"], "reason": str(e).split(": ", 1)[-1], "stage": "read"})
                continue
            try:
                page = self._paid(run_id, state, budget, "fetch", "read", lambda: self.provider.fetch(url))
            except ProviderError as e:
                problems.append({"type": "fetch_failed", "url": url, "message": str(e)})
                continue
            raw = self._paid(run_id, state, budget, "model", "read",
                             lambda: self.provider.extract(state["plan"]["questions"], page, texts["extract"]))
            try:
                items = validate(raw, EXTRACTION, "$.extraction")["items"]
            except SchemaError as e:
                # fail closed for this page: nothing from a malformed extraction becomes evidence
                problems.append({"type": "extraction_invalid", "url": url, "message": str(e)})
                items = []
            text = page.get("text", "")
            pages.append({"url": url, "title": page.get("title") or c["title"],
                          "publisher": page.get("publisher") or c["publisher"],
                          "accessed": accessed, "page_sha256": sha256_text(norm_quote(text)),
                          "questions": c["questions"]})
            for it in items:
                flags = check_evidence(it["quote"], text)
                if it["question_index"] >= nq:
                    flags.append("question_out_of_range")
                if it["published"] and it["published"] > accessed:
                    flags.append("date_in_future")
                evidence.append(dict(it, id=f"EV{len(evidence) + 1}", url=url, flags=flags))
        return {"pages": pages, "evidence": evidence, "refused": refused, "problems": problems}

    def _evidence_map(self, run_id):
        return {e["id"]: e for e in self.store.load_step(run_id, "read")["evidence"]}

    def _synthesize(self, run_id, state, budget, texts):
        ev = self._evidence_map(run_id)
        passed = [{"id": e["id"], "quote": e["quote"], "question_index": e["question_index"],
                   "published": e["published"]} for e in ev.values() if not e["flags"]]
        raw = self._paid(run_id, state, budget, "model", "synthesize",
                         lambda: self.provider.synthesize(state["request"], state["plan"]["questions"],
                                                          passed, texts["synthesize"]))
        syn = validate(raw, SYNTHESIS, "$.synthesis")
        kept, merged = dedupe(syn["findings"])
        findings = assign_ids(kept)
        return dict(syn, findings=findings,
                    merged=[{"text": f["text"], "kept_as": k["text"]} for f, k in merged])

    def _semantic_check(self, run_id, state, budget, texts):
        syn = self.store.load_step(run_id, "synthesize")
        ev = self._evidence_map(run_id)
        items = []
        for f in syn["findings"]:
            ids = f["evidence"] if f["kind"] == "evidence" else f["builds_on"]
            if f["kind"] in ("evidence", "interpretation"):
                items.append({"ref": f["id"], "text": f["text"],
                              "quotes": [ev[i]["quote"] for i in ids if i in ev]})
        verdicts = {}
        if items:
            raw = self._paid(run_id, state, budget, "model", "semantic_check",
                             lambda: self.provider.check(items, texts["check"]))
            res = validate(raw, SEMANTIC_CHECK, "$.check")["results"]   # malformed -> run fails (R2)
            refs = {i["ref"] for i in items}
            for r in res:
                if r["finding_ref"] not in refs:
                    raise SchemaError(f"$.check: unknown finding_ref {r['finding_ref']!r}")
                if r["finding_ref"] in verdicts:
                    raise SchemaError(f"$.check: duplicate finding_ref {r['finding_ref']!r}")
                verdicts[r["finding_ref"]] = {"verdict": r["verdict"], "note": r["note"]}
        labelled, issues = label_findings(syn["findings"], ev, verdicts)
        for f in labelled:
            if f["id"] in verdicts:
                f["check_note"] = verdicts[f["id"]]["note"]
        return {"findings": labelled, "issues": issues, "checked": len(verdicts)}

    def _experiments(self, run_id, state, budget, texts):
        labelled = self.store.load_step(run_id, "semantic_check")["findings"]
        syn = self.store.load_step(run_id, "synthesize")
        usable = [{"id": f["id"], "label": f["label"], "text": f["text"]} for f in labelled]
        raw = self._paid(run_id, state, budget, "model", "experiments",
                         lambda: self.provider.experiments(state["request"], usable, syn["risks"],
                                                           texts["experiments"]))
        return validate(raw, EXPERIMENTS, "$.experiments")

    def _assemble(self, run_id, state, partial=None):
        steps = {s: self.store.load_step(run_id, s) for s in STEPS[:-1]}
        brief = assemble(state, steps, partial=partial)
        self.store.save_step(run_id, "assemble", brief)
        return brief
