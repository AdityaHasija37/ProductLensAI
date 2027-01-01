"""One renderer for every export (audit S3). The brief is turned into a small document tree once; Markdown and
HTML are two serialisations of that same tree, so a field cannot appear in one export and not the other.

All text is escaped. Labels come only from the structured `label` field, never from model text, and bracketed
text in a finding is shown as text (audit R1).
"""

import html
import re

from .text import CONTROL


def norm_ws(s):
    """Collapse control characters and whitespace runs to one space, keeping edge spaces between spans."""
    return re.sub(r"\s+", " ", CONTROL.sub(" ", s))

LABEL_TEXT = {"verified": "Verified", "interpretation": "Interpretation", "hypothesis": "Hypothesis",
              "unknown": "Unknown"}
SECTION_TITLE = {"market": "Market", "customer": "Customer", "risk": "Risk"}
STATUS_TEXT = {
    "needs_review": "Review draft. Not yet finalized: open issues must be acknowledged by a reviewer.",
    "partial": "Partial brief. Research stopped before it finished; this brief cannot be finalized.",
    "finalized": "Finalized.",
}


# ---- document tree: blocks of spans; a span is str | ("b", s) | ("code", s) | ("a", text, url) | ("label", k)

def _t(v):
    return "none" if v is None or v == "" else str(v)


def _kv(rows):
    return ("table", ["Field", "Value"], [[[k], v if isinstance(v, list) else [_t(v)]] for k, v in rows])


def build(brief):
    m, req, s = brief["meta"], brief["request"], brief["summary"]
    doc = [("h", 1, f"Research brief: {req['product']}"), ("p", [("b", "Feature: "), req["feature"]]),
           ("p", [("b", "Objective: "), req["objective"]])]
    for k in ("audience", "constraints"):
        if req.get(k):
            doc.append(("p", [("b", f"{k.capitalize()}: "), req[k]]))
    doc.append(("p", [("b", "Status: "), STATUS_TEXT[m["status"]]]))
    if m["note"]:
        doc.append(("p", [("b", "Note: "), m["note"]]))

    doc += [("h", 2, "Summary"), ("h", 3, "Key findings")]
    doc.append(("ul", [[("label", "verified"), " ", f["text"], " ", ("code", f["id"])] for f in s["key_findings"]]
                or [["No verified findings."]]))
    es = s["evidence_strength"]
    doc += [("h", 3, "Evidence strength"),
            ("p", [("b", es["level"].capitalize()), f": {es['verified_findings']} verified findings from "
                   f"{es['distinct_sources']} distinct sources. Rule: {es['rule']}."]),
            ("h", 3, "Opportunities"), ("ul", [[o] for o in s["opportunities"]] or [["None identified."]]),
            ("h", 3, "Top risks"),
            ("ul", [[("code", r["id"]), " ", r["scenario"], f" (likelihood × impact = {r['score']})"]
                    for r in s["top_risks"]] or [["None identified."]]),
            ("h", 3, "Unknowns"), ("ul", [[u] for u in s["unknowns"]] or [["None listed."]])]

    for sec, title in SECTION_TITLE.items():
        doc.append(("h", 2, f"{title} findings"))
        items = []
        for f in brief["sections"][sec]:
            sp = [("label", f["label"]), " ", ("code", f["id"]), " ", f["text"]]
            refs = f["evidence"] or f["builds_on"]
            if refs:
                sp += [" Evidence: ", ", ".join(refs)]
            if f["sources"]:
                sp += [" Sources: ", ", ".join(f["sources"])]
            if f["flags"]:
                sp += [" Checks: ", "; ".join(f["flags"])]
            if f.get("check_note"):
                sp += [" Semantic check: ", f["check_note"]]
            items.append(sp)
        doc.append(("ul", items or [["No findings in this section."]]))

    doc += [("h", 2, "Risks"),
            ("table", ["ID", "Scenario", "Likelihood", "Impact", "Score", "Early signal", "Mitigation", "Evidence"],
             [[[r["id"]], [r["scenario"]], [str(r["likelihood"])], [str(r["impact"])], [str(r["score"])],
               [r["early_signal"]], [r["mitigation"]], [", ".join(r["evidence"]) or "none"]]
              for r in brief["risks"]])]

    doc.append(("h", 2, "Experiments"))
    for x in brief["experiments"]:
        doc += [("h", 3, f"{x['id']}: {x['hypothesis']}"),
                _kv([("Hypothesis", x["hypothesis"]), ("Audience", x["audience"]), ("Method", x["method"]),
                     ("Primary metric", x["primary_metric"]), ("Baseline", x["baseline"]),
                     ("Threshold", x["threshold"]), ("Duration", f"{x['duration_days']} days"),
                     ("Guardrails", "; ".join(x["guardrails"])), ("Decision rule", x["decision_rule"]),
                     ("Needs work", "; ".join(x["problems"]) or "none")])]

    doc.append(("h", 2, "Sources"))
    for src in brief["sources"]:
        doc += [("h", 3, f"{src['id']}: {src['title']}"),
                _kv([("Publisher", src["publisher"]), ("Link", [("a", src["url"], src["url"])]),
                     ("Accessed", src["accessed"]), ("Published", src["published"]),
                     ("Age in days", src["age_days"]), ("Source type", src["quality"]),
                     ("Caveats", "; ".join(src["caveats"]) or "none")]),
                ("ul", [[("code", e["id"]), f" ({e['relevance']} relevance) “{e['quote']}”"]
                        for e in src["excerpts"]])]
    if not brief["sources"]:
        doc.append(("p", ["No source gave a quote that passed the checks."]))

    doc += [("h", 2, "Open issues"),
            ("table", ["ID", "Severity", "Type", "Refers to", "Message"],
             [[[i["id"]], [i["severity"]], [i["type"]], [", ".join(i["refs"]) or "none"], [i["message"]]]
              for i in brief["issues"]])]
    if not brief["issues"]:
        doc.append(("p", ["No open issues."]))

    rv = brief["review"]
    doc.append(("h", 2, "Review"))
    if rv:
        doc += [_kv([("Reviewer", rv["reviewer"]), ("Review time", f"{rv['review_seconds']} seconds"),
                     ("Finalized at", rv["finalized_at"])]),
                ("ul", [[("code", a["issue"]), " acknowledged: ", a["note"]] for a in rv["acknowledgements"]]
                 or [["There were no issues to acknowledge."]])]
    else:
        doc.append(("p", ["Not reviewed yet."]))

    ex = brief["excluded"]
    doc += [("h", 2, "What was left out"),
            ("h", 3, "URLs not read"),
            ("ul", [[("code", r["stage"]), " ", r["url"], f": {r['reason']}"] for r in ex["refused_urls"]]
             or [["None."]]),
            ("h", 3, "Quotes rejected by the checks"),
            ("ul", [[("code", q["id"]), f" “{q['quote']}” ({q['url']}): ", "; ".join(q["flags"])]
                    for q in ex["rejected_quotes"]] or [["None."]]),
            ("h", 3, "Pages read without a usable quote"),
            ("ul", [[p["title"], " ", p["url"]] for p in ex["pages_without_usable_quotes"]] or [["None."]]),
            ("h", 3, "Duplicate findings merged"),
            ("ul", [[d["text"], " merged into: ", d["kept_as"]] for d in ex["merged_duplicates"]] or [["None."]])]

    u = brief["usage"]
    doc += [("h", 2, "Method and usage"),
            ("h", 3, "Research plan"),
            ("ul", [[("code", q["section"]), f" {q['question']} Searches: ", "; ".join(q["queries"])]
                    for q in (brief["plan"] or {"questions": []})["questions"]]),
            _kv([("Run", m["run_id"]), ("Mode", m["mode"]), ("Engine version", m["engine_version"]),
                 ("Created", m["created_at"]), ("Assembled", m["assembled_at"]),
                 ("Plan approved by", m["plan_approved_by"]), ("Provider", m["provider"]),
                 ("Models", "; ".join(f"{k}: {v}" for k, v in sorted(m["models"].items()))),
                 ("Searches", u["searches"]), ("Pages fetched", u["fetches"]), ("Model calls", u["model_calls"]),
                 ("Cost (USD)", f"{u['cost_usd']:.4f}"),
                 ("Cost by step (USD)", "; ".join(f"{k}: {v:.4f}" for k, v in sorted(u["by_step"].items())))]),
            ("h", 3, "Prompt versions"),
            ("ul", [[("code", k), " sha256 ", v] for k, v in sorted(m["prompt_pins"].items())]),
            ("p", [("b", "Integrity: "), "sha256 of the canonical JSON brief ", ("code", brief["sha256"])])]
    return doc


# ---- Markdown

_MD_SPECIAL = re.compile(r"([\\`*_\[\]{}<>#|!~])")


def md_escape(s):
    return _MD_SPECIAL.sub(r"\\\1", norm_ws(str(s)))


def _md_span(sp):
    if isinstance(sp, str):
        return md_escape(sp)
    kind = sp[0]
    if kind == "b":
        return f"**{md_escape(sp[1])}**"
    if kind == "code":
        return f"`{norm_ws(sp[1]).replace('`', '')}`"
    if kind == "label":
        return f"**{LABEL_TEXT[sp[1]]}**"
    if kind == "a":
        url = norm_ws(sp[2])
        if re.match(r"^https?://[^\s<>]+$", url):
            return f"<{url}>"
        return md_escape(sp[1])
    raise AssertionError(sp)


def _md_cell(spans):
    return "".join(_md_span(x) for x in spans).replace("\n", " ")


def to_markdown(brief):
    out = []
    for b in build(brief):
        if b[0] == "h":
            out.append("#" * b[1] + " " + md_escape(b[2]))
        elif b[0] == "p":
            out.append(_md_cell(b[1]))
        elif b[0] == "ul":
            out.append("\n".join("- " + _md_cell(it) for it in b[1]))
        elif b[0] == "table":
            if not b[2]:
                continue
            out.append("\n".join(["| " + " | ".join(md_escape(h) for h in b[1]) + " |",
                                  "|" + "---|" * len(b[1])]
                                 + ["| " + " | ".join(_md_cell(c) for c in row) + " |" for row in b[2]]))
    return "\n\n".join(out) + "\n"


# ---- HTML

CSS = """
:root{--ink:#16181d;--muted:#5b6170;--line:#e3e5ea;--bg:#fff;--accent:#2f5bea}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif}
main{max-width:860px;margin:0 auto;padding:40px 24px 80px}
h1{font-size:28px;line-height:1.25;margin:0 0 16px}h2{font-size:20px;margin:40px 0 12px;padding-top:16px;
border-top:1px solid var(--line)}h3{font-size:16px;margin:24px 0 8px}
p{margin:8px 0}ul{padding-left:20px}li{margin:6px 0}
code{font:12px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;background:#f3f4f7;border-radius:4px;padding:1px 5px}
table{border-collapse:collapse;width:100%;margin:8px 0;font-size:14px}
th,td{text-align:left;vertical-align:top;border-bottom:1px solid var(--line);padding:6px 8px}
th{color:var(--muted);font-weight:600}a{color:var(--accent);word-break:break-all}
.label{display:inline-block;font-size:12px;font-weight:600;border-radius:999px;padding:1px 8px;border:1px solid}
.label-verified{color:#0b6b3a;border-color:#9fd8b8;background:#effaf3}
.label-interpretation{color:#1f4fbf;border-color:#b5c8f3;background:#f1f5fe}
.label-hypothesis{color:#8a5a00;border-color:#ecd08e;background:#fdf7e8}
.label-unknown{color:#5b6170;border-color:#d5d8df;background:#f6f7f9}
@media print{main{max-width:none;padding:0}h2{break-after:avoid}table,li{break-inside:avoid}
a{color:var(--ink)}a::after{content:""}}
"""


def _h(s):
    return html.escape(norm_ws(str(s)), quote=True)


def _html_span(sp):
    if isinstance(sp, str):
        return _h(sp)
    kind = sp[0]
    if kind == "b":
        return f"<strong>{_h(sp[1])}</strong>"
    if kind == "code":
        return f"<code>{_h(sp[1])}</code>"
    if kind == "label":
        return f'<span class="label label-{_h(sp[1])}">{_h(LABEL_TEXT[sp[1]])}</span>'
    if kind == "a":
        url = norm_ws(sp[2])
        if re.match(r"^https?://[^\s<>\"]+$", url):
            return f'<a href="{_h(url)}" rel="noopener noreferrer nofollow">{_h(sp[1])}</a>'
        return _h(sp[1])
    raise AssertionError(sp)


def _html_cell(spans):
    return "".join(_html_span(x) for x in spans)


def to_html(brief):
    body = []
    for b in build(brief):
        if b[0] == "h":
            body.append(f"<h{b[1]}>{_h(b[2])}</h{b[1]}>")
        elif b[0] == "p":
            body.append(f"<p>{_html_cell(b[1])}</p>")
        elif b[0] == "ul":
            body.append("<ul>" + "".join(f"<li>{_html_cell(it)}</li>" for it in b[1]) + "</ul>")
        elif b[0] == "table":
            if not b[2]:
                continue
            head = "".join(f"<th>{_h(x)}</th>" for x in b[1])
            rows = "".join("<tr>" + "".join(f"<td>{_html_cell(c)}</td>" for c in row) + "</tr>" for row in b[2])
            body.append(f"<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>")
    title = _h(f"Research brief: {brief['request']['product']}")
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'\">"
            f"<title>{title}</title><style>{CSS}</style></head><body><main>\n"
            + "\n".join(body) + "\n</main></body></html>\n")
