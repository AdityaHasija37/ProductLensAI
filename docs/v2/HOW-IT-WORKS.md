# ProductLens AI, in plain language

## The problem

Before building a feature, a product team wants to know what's already known. Is it likely to help, what could go
wrong, and how would we test it? AI tools can write that kind of research summary in seconds. But they can also
write sentences that sound sourced and aren't: a quote the website never said, or a number that changed on the
way. It's hard to tell which sentences to trust.

## What ProductLens does

You tell it three things:
- the product, for example an online shoe store;
- the feature you're considering, for example a one-page checkout;
- what it should achieve, for example more completed purchases.

It then works in steps, and stops for a person at the points that matter:

1. **Plans the research** and shows you the plan before doing anything.
2. **Finds and reads sources.** It checks each website's rules for automated visitors first, and skips sites that
   don't allow it. It keeps only short quotes, never whole pages.
3. **Writes findings,** each pointing to the quotes it relies on.
4. **Checks every finding.** This is the core of it, and most of it is done by ordinary code, not by the AI:
   - Is the quote really on that page, word for word?
   - Does every number in the finding appear in the quote?
   - Does the quote actually mean what the finding says? A second AI check answers this one.
5. **Labels each finding** from the results:
   - **Verified:** it passed every check.
   - **Interpretation:** a reasonable reading of checked evidence, or a claim the quote only partly supports.
   - **Hypothesis:** plausible but not backed up. Anything that failed a check lands here, and the reason is shown.
   - **Unknown:** a question the research couldn't answer.
6. **Adds a risk list and experiments** you could run to test the idea, each with a clear pass or fail rule.
7. **Waits for a person to review it.** You have to go through every open issue before the brief can be marked
   final. The final brief gets a digital fingerprint of its whole content, so any later edit shows.

It never tells you whether to build the feature. That decision stays with you.

## Why this design

- **Code decides the labels,** not the AI's own text, so the AI can't simply declare its own claims verified.
- **Problems are shown, not hidden.** A finding that fails a check isn't deleted. It's relabelled, and the reason
  is shown for the reviewer.
- **A person signs off,** because checks catch literal errors (a wrong quote, a wrong number) better than subtle
  ones (a quote taken out of context).

## What it can and can't do today

- **You can try it without an account:** the full workflow runs on a made-up example, marked as synthetic
  everywhere.
- **With a free account** you can save briefs, share a read-only link, and delete everything at any time.
- **Researching your own topic is switched off** in the public version. That part uses a paid AI service, and
  this project is run at no cost. It's built, but has never been run with real money, so its real cost and
  quality aren't measured yet.
- **The checks have limits.** In a test with 39 made-up cases:
  - accepting the AI's own word would have wrongly marked 25 out of 25 unsupported or overstated claims as
    verified. ProductLens wrongly marked 7.
  - All 7 were cases where the meaning check was fooled too.
  - ProductLens was also too strict in places: 8 of 14 true claims were marked as hypotheses instead of
    verified, mostly when a number was written differently ("0.24" against "24%") or a quote was slightly
    reworded.

## Where it came from

ProductLens started as Aditya Hasija's final project for a prompt engineering course at Northeastern University,
in Fall 2026. That version is preserved exactly as submitted. This version is its continuation as a portfolio
product, built with Claude Code.
