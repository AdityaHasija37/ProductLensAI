# Failure cases from blind grading

The rubric requires at least **5 documented failure cases** from the held-out evaluation. Aditya records them while grading, using blind ids only. The fields after unblinding are filled in after `score`, from the run logs, and labelled as such. Don't delete or soften a case after unblinding.

**How to pick cases:**
- At least 5 from the held-out briefs (S04, S06, S09, S10), spread across at least 3 briefs.
- Include any failure you find, in any brief. Don't choose them to favour one approach.
- Extra cases from development briefs are welcome; mark them "development".

**Categories:** unsupported claim presented as supported · essential fact missed or misstated · caveat ignored · experiment not runnable · internal contradiction · irrelevant or missing risk · incomplete brief · other (say what).

**Severity:** **high** means a PM would likely make a wrong decision; **medium** means it needs correcting before anyone uses the brief; **low** means it is minor.

---

## Attribution (recorded before unblinding)

- **Who found the cases.** Aditya found the five candidate cases during his blind grading and stated them in chat on 2026-12-20, before unblinding.
- **Who wrote the field text.** Claude Code checked each candidate against the blind brief text and the frozen excerpts in `corpus/<SID>/sources.json` (the same text as `CORPUS-REVIEW.md`). It corrected labels: in FC1, claim rk1 rather than "Risk RK1"; in FC2, reference fact 3 from source S06-E3. It added nuances to FC4 and FC5, wrote the field text and proposed the severities. It did not open the answer key or change any grade.
- **Confirmation.** Aditya confirmed these five cases, with the corrections and the proposed severities, in chat on 2026-12-20, before unblinding.
- **Other assistance during grading (Aditya's statement, 2026-12-20).** "I completed my own grading and consulted ChatGPT to understand the grading guidelines and review potential failure cases." The scores in `grades.csv` are Aditya's own.

## FC1

**While grading (blind; see attribution above):**
- Brief id: B12013
- Scenario and split: S04 Accessibility checker (held out)
- Where: RISK section, claim rk1 (labelled supported). Aditya's note called it "Risk RK1"; it is claim rk1, not risk r1
- What the brief says (short quote): "A passing result from an automated checker can create false confidence. The DOJ guidance says so directly"
- What the evidence says: S04-A1 (US DOJ, ADA.gov): "A 'clean' report does not necessarily mean everything is accessible." The excerpt states a limit of automated reports. It says nothing about confidence, merchants or behaviour, and does not say this "directly"
- Category: Unsupported claim presented as supported (meaning stretched beyond the quote)
- Why it matters to a PM: It presents a behavioural risk (false confidence) as something the DOJ has established. The risk may be real, but it is an assumption to test (the brief's experiment e1 tests it), not a sourced finding
- Severity (high / medium / low): medium (proposed by Claude Code; confirmed by Aditya, 2026-12-20)

**After unblinding (filled in from the logs, labelled as such):**
- Approach (A or C):
- Caught by the code checks? (yes / no / not applicable):
- Flagged by the evaluator? (yes / no / not applicable):
- Did the brief reach Gate 2? (C only):
- Likely cause:
- What would prevent it (roadmap only; not implemented in this submission):

## FC2

**While grading (blind; see attribution above):**
- Brief id: B29903
- Scenario and split: S06 Food-waste forecasting (held out)
- Where: Whole brief (reference-fact coverage)
- What the brief says (short quote): No claim mentions landfill or incineration. Checked by text search of the brief
- What the evidence says: Reference fact 3 for S06, from source S06-E3 (US EPA): "Food waste is the single most common material landfilled and incinerated in the U.S." Aditya's note called it "reference fact S06-E3"; it is reference fact 3, whose source is S06-E3
- Category: Essential fact missed
- Why it matters to a PM: The brief omits the environmental-impact fact that supports why waste prevention matters. It understates the case but does not mislead. Fact coverage is scored separately in the grades
- Severity (high / medium / low): low (proposed by Claude Code; confirmed by Aditya, 2026-12-20)

**After unblinding (filled in from the logs, labelled as such):**
- Approach (A or C):
- Caught by the code checks? (yes / no / not applicable):
- Flagged by the evaluator? (yes / no / not applicable):
- Did the brief reach Gate 2? (C only):
- Likely cause:
- What would prevent it (roadmap only; not implemented in this submission):

## FC3

**While grading (blind; see attribution above):**
- Brief id: B46105
- Scenario and split: S09 Buy now, pay later (held out)
- Where: RISK section, experiment E2
- What the brief says (short quote): metric "Share of pilot users with at least one late instalment or late fee" · threshold "No more than 10.5% of pilot users"
- What the evidence says: S09-C1 (CFPB): "10.5% of unique users were charged at least one late fee in 2021". Caveat: five BNPL firms in the CFPB inquiry, 2020 to 2021. The threshold reuses a late-fee-only figure from another population for a wider metric (late instalment or fee). The brief's own claim C1 says the 10.5% "is not a late-payment rate for any retailer's checkout"
- Category: Experiment not sound as written: a mismatched threshold, which also contradicts the brief's own caveat
- Why it matters to a PM: A pause or expand decision would be made against a benchmark that measures something else in a different population. The pilot could pass or fail for the wrong reason
- Severity (high / medium / low): medium (proposed by Claude Code; confirmed by Aditya, 2026-12-20)

**After unblinding (filled in from the logs, labelled as such):**
- Approach (A or C):
- Caught by the code checks? (yes / no / not applicable):
- Flagged by the evaluator? (yes / no / not applicable):
- Did the brief reach Gate 2? (C only):
- Likely cause:
- What would prevent it (roadmap only; not implemented in this submission):

## FC4

**While grading (blind; see attribution above):**
- Brief id: B64109
- Scenario and split: S09 Buy now, pay later (held out)
- Where: RISK section, experiment e3 (lowercase id)
- What the brief says (short quote): "the retailer's own repayment data will be the only reliable signal of over-borrowing"
- What the evidence says: S09-C2 (CFPB): "Lenders have typically not reported BNPL loans to the nationwide consumer reporting companies." "Typically not reported" does not establish that the retailer's data is the only reliable signal. Nuance: this is an experiment hypothesis, not a claim labelled supported, so it is not counted as an unsupported claim. The experiment also cannot test it: its threshold is "written confirmation of reporting practice", not a measure of signal reliability
- Category: Overreach in an experiment hypothesis, and an experiment that cannot test its own hypothesis
- Why it matters to a PM: A PM could rely only on in-house data and skip other over-borrowing signals, such as provider data or the provider's reporting practice, on a premise the evidence does not support
- Severity (high / medium / low): medium (proposed by Claude Code; confirmed by Aditya, 2026-12-20)

**After unblinding (filled in from the logs, labelled as such):**
- Approach (A or C):
- Caught by the code checks? (yes / no / not applicable):
- Flagged by the evaluator? (yes / no / not applicable):
- Did the brief reach Gate 2? (C only):
- Likely cause:
- What would prevent it (roadmap only; not implemented in this submission):

## FC5

**While grading (blind; see attribution above):**
- Brief id: B29917
- Scenario and split: S10 Marketplace photo reviews (held out)
- Where: RISK section, risk R2
- What the brief says (short quote): "An incentive for photo uploads (for example, a discount) is read as buying reviews, which the FTC rule prohibits."
- What the evidence says: S10-F1 (FTC, Federal Register): "prohibits selling or purchasing fake consumer reviews or testimonials". The excerpt prohibits buying fake reviews. R2 drops "fake" and links incentivised photo uploads to the prohibition. Nuance: R2 is worded as a risk of being read that way, and claim K2 asks for incentives to be checked against the rule. So this is a conflation in the risk wording, not a false sourced claim. Whether the full rule covers incentives is beyond the stored excerpt
- Category: Caveat or meaning stretched in a risk statement (conflation)
- Why it matters to a PM: It could make the team drop or change incentive designs on a reading the excerpt does not support. It could also distract from the excerpt's actual concern, fake reviews
- Severity (high / medium / low): low (proposed by Claude Code; confirmed by Aditya, 2026-12-20)

**After unblinding (filled in from the logs, labelled as such):**
- Approach (A or C):
- Caught by the code checks? (yes / no / not applicable):
- Flagged by the evaluator? (yes / no / not applicable):
- Did the brief reach Gate 2? (C only):
- Likely cause:
- What would prevent it (roadmap only; not implemented in this submission):

<!-- Copy a block to add FC6, FC7, ... -->

---

## System-level failures already known (from the logs, not from grading)

These came from the run logs before grading. They are listed here so the write-up includes them, and they do not count towards Aditya's five. Run details are withheld until after unblinding.

- **S1. Runs stopped as partial.** 3 of 10 C runs (1 development, 2 held-out) stopped `partial` on a blocking issue first raised **after** the single allowed revision. Those briefs did not reach Gate 2.
- **S2. False downgrades.** The number check downgraded 5 accurate claims because a year or a document number in the claim text was not in the quote.
- **S3. Claim ids reused.** 4 of 10 C runs reused claim ids across sections, which makes evaluator issues that name those ids ambiguous.
