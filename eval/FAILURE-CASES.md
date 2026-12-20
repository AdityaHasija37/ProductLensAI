# Failure cases from blind grading

The rubric requires at least **5 documented failure cases** from the held-out evaluation. Aditya records them while grading, using blind ids only. The fields after unblinding are filled in after `score`, from the run logs, and labelled as such. Don't delete or soften a case after unblinding.

**How to pick cases:**
- At least 5 from the held-out briefs (S04, S06, S09, S10), spread across at least 3 briefs.
- Include any failure you find, in any brief. Don't choose them to favour one approach.
- Extra cases from development briefs are welcome; mark them "development".

**Categories:** unsupported claim presented as supported · essential fact missed or misstated · caveat ignored · experiment not runnable · internal contradiction · irrelevant or missing risk · incomplete brief · other (say what).

**Severity:** **high** means a PM would likely make a wrong decision; **medium** means it needs correcting before anyone uses the brief; **low** means it is minor.

---

## FC1

**While grading (Aditya, blind):**
- Brief id:
- Scenario and split:
- Where (section and claim, risk or experiment id):
- What the brief says (short quote, 25 words at most):
- What the evidence says (source id; short quote or paraphrase):
- Category:
- Why it matters to a PM:
- Severity (high / medium / low):

**After unblinding (filled in from the logs, labelled as such):**
- Approach (A or C):
- Caught by the code checks? (yes / no / not applicable):
- Flagged by the evaluator? (yes / no / not applicable):
- Did the brief reach Gate 2? (C only):
- Likely cause:
- What would prevent it (roadmap only; not implemented in this submission):

## FC2

**While grading (Aditya, blind):**
- Brief id:
- Scenario and split:
- Where:
- What the brief says:
- What the evidence says:
- Category:
- Why it matters to a PM:
- Severity:

**After unblinding:**
- Approach:
- Caught by the code checks?:
- Flagged by the evaluator?:
- Did the brief reach Gate 2?:
- Likely cause:
- What would prevent it:

## FC3

**While grading (Aditya, blind):**
- Brief id:
- Scenario and split:
- Where:
- What the brief says:
- What the evidence says:
- Category:
- Why it matters to a PM:
- Severity:

**After unblinding:**
- Approach:
- Caught by the code checks?:
- Flagged by the evaluator?:
- Did the brief reach Gate 2?:
- Likely cause:
- What would prevent it:

## FC4

**While grading (Aditya, blind):**
- Brief id:
- Scenario and split:
- Where:
- What the brief says:
- What the evidence says:
- Category:
- Why it matters to a PM:
- Severity:

**After unblinding:**
- Approach:
- Caught by the code checks?:
- Flagged by the evaluator?:
- Did the brief reach Gate 2?:
- Likely cause:
- What would prevent it:

## FC5

**While grading (Aditya, blind):**
- Brief id:
- Scenario and split:
- Where:
- What the brief says:
- What the evidence says:
- Category:
- Why it matters to a PM:
- Severity:

**After unblinding:**
- Approach:
- Caught by the code checks?:
- Flagged by the evaluator?:
- Did the brief reach Gate 2?:
- Likely cause:
- What would prevent it:

<!-- Copy a block to add FC6, FC7, ... -->

---

## System-level failures already known (from the logs, not from grading)

These came from the run logs before grading. They are listed here so the write-up includes them, and they do not count towards Aditya's five. Run details are withheld until after unblinding.

- **S1. Runs stopped as partial.** 3 of 10 C runs (1 development, 2 held-out) stopped `partial` on a blocking issue first raised **after** the single allowed revision. Those briefs did not reach Gate 2.
- **S2. False downgrades.** The number check downgraded 5 accurate claims because a year or a document number in the claim text was not in the quote.
- **S3. Claim ids reused.** 4 of 10 C runs reused claim ids across sections, which makes evaluator issues that name those ids ambiguous.
