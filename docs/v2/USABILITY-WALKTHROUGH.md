# ProductLens AI 2.0: usability walkthrough (to be run by Aditya)

The Phase 5 acceptance criterion is that three or more new users each finish the demo and correctly explain the
four labels. **No walkthrough has been run yet. Every result field below is blank on purpose.** Claude wrote this
guide; only the participants' own words and what Aditya observes should go in the results.

Live research is switched off, so the original criterion's "and a live run" can't be tested yet. It moves to
Phase 6.

## Who

- 3 people who haven't seen ProductLens or the course project. Not classmates from INFO 7375.
- Ideally someone who makes product decisions (a PM, designer, founder or analyst), but anyone is fine.
- Ask each person's consent to take notes. Record only what's needed below, with no names unless they agree.

## Setup

- Run the app locally (`.venv/bin/python -m app_v2 --port 8780`) or use the preview deployment once it exists.
- Use a private browser window, so nothing is saved from earlier sessions.
- Start them on the home page. **Don't explain anything first.** If they ask, say "do what you'd do if I weren't
  here".
- About 15 minutes per person.

## Tasks (read each one aloud)

1. "This is a tool for checking product ideas. Take a minute to work out what it does, then tell me in your own
   words."
2. "Find an example of what it produces and look through it."
3. "In the example, find one finding you'd trust and one you wouldn't. Why?"
4. "Finish the review of the example brief so it's ready to share."
5. "Download it in a format you'd send to a colleague."
6. "Start your own research on an idea you care about, and save it."

## Questions afterwards

1. "What do these four labels mean: Verified, Interpretation, Hypothesis, Unknown?" Ask without pointing at the
   legend. Note whether each answer is right.
2. "Was anything confusing or surprising?"
3. "Live research is switched off in this version. Was that clear? When did you notice?"
4. "Would you use this for a real decision? What would have to change?"

## What counts as a pass

- Tasks 2, 4 and 5 completed without help.
- At least 3 of the 4 labels explained correctly in their own words.
- Note every point where they hesitated longer than about 10 seconds, or asked for help.

## Results sheet (copy once per participant)

```
Participant:            (P1 / P2 / P3; role only)
Date:
Device / browser:

Task 1, own words:
Task 2  finished?  help needed?  notes:
Task 3  trusted:              not trusted:              reasons (their words):
Task 4  finished?  help needed?  notes:
Task 5  finished?  format:  notes:
Task 6  finished?  notes:

Labels  Verified:          Interpretation:          Hypothesis:          Unknown:
        (their words; mark right / partly / wrong)

Confusing or surprising (their words):
Noticed live research was off? when:
Would use it? what would need to change (their words):

Hesitations or help requests (where, what):
```

## After the walkthrough

Summarise the three sheets in `docs/v2/USABILITY-RESULTS.md`:
- what passed and what didn't;
- each problem seen with 2 or more people;
- what you plan to change.

Quote participants only with their agreement.
