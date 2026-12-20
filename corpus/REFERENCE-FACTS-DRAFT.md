DRAFT by Claude Code, revised 2026-12-19 after the terms review. Aditya approves or edits this before the corpus freeze. It is not approved yet.

# Essential reference facts per scenario (draft)

These are the facts a good brief should cover. The grader uses them for the `reference_facts_covered` column, and the plan (§10) requires C to cover at least 80% of them.

Rules for this draft:
- Each fact states only what its stored excerpt says. Bracketed ids point to `corpus/<SID>/sources.json`.
- A fact that relies on a caveated source says so.
- Nothing is taken from "page context", because a brief can only cite the stored excerpts.
- Facts whose source was removed in the terms review are listed under "Dropped", not quietly replaced.

Held-out scenarios (S04, S06, S09, S10) are reviewed here so the facts are fixed before evaluation. Per `eval/split.json` they are not used to tune prompts.

The consolidated view, with every excerpt, caveat, terms verdict and raw-page check, is `corpus/CORPUS-REVIEW.md`, generated from this file by `corpus/render_review.py`.

## S01 One-page checkout (online shoe store): development
Evidence sufficiency: **Partial.** The sources support qualitative findings that long, complex forms cost completions, and a real counter-risk: government guidance favours one thing per page. They support a checkout A/B experiment, with completion as the metric and order value as a guardrail. Baseline and effect sizes must come from the store's own data. No permitted source gives a checkout-abandonment rate or a measured effect of one-page checkout, so any such number in a brief should be labelled a hypothesis.

Facts:
1. Forms that follow usability guidelines got 78% one-try submissions, against 42% for forms that violate them. This covers forms in general, not checkout [S01-N2].
2. Users are more likely to abandon forms that look long, look complex or give no sense of direction [S01-W1].
3. One page is not automatically better: UK government guidance says to start by splitting a form across multiple pages, each containing just one thing. This is government-service guidance, not e-commerce [S01-G1].
4. 12% of EU online shoppers (2025) encountered a website that was difficult to use or worked unsatisfactorily. This is a usability-problem rate, not a checkout-abandonment rate [S01-E1].

Dropped (source removed, no permitted replacement): the 70.22% average cart-abandonment rate (S01-B1); the 17% who abandoned over checkout complexity, the 5.1 steps and the 11.3 fields (S01-B2); the 35.26% conversion-gain estimate (S01-B3); the finding that users had few problems with multiple steps (S01-B4).

## S02 Passwordless login (passkeys, B2B SaaS): development
Evidence sufficiency: **Sufficient for security findings; outcome evidence is vendor-published.** Two federal sources support the phishing-resistance and compliance case. Support-load and sign-in-success experiments can be designed from the case studies. Those case studies are consumer services published by Google, which promotes passkeys. There is no B2B adoption figure.

Facts:
1. NIST SP 800-63B: verifiers shall offer at least one phishing-resistant authentication option at AAL2 [S02-N1].
2. CISA: the only widely available phishing-resistant authentication is FIDO/WebAuthn [S02-C1].
3. Passkeys protect strongly against phishing and can remove the need for SMS or app-based one-time passcodes at sign-in (Google developer documentation; possible commercial bias) [S02-D1].
4. Yahoo! JAPAN reported that the share of inquiries about forgotten login IDs or passwords fell by 25%. This is a consumer-service case study published by Google [S02-W1].
5. pixiv reported a 99% authentication success rate for passkey users, described as 29% higher than passwords. The same page also calls it 29 percentage points, so the 29% is ambiguous. This is a consumer-service case study published by Google [S02-W2].

Dropped: the 53% passkey-enablement survey figure (S02-F1, FIDO Alliance); the 3,378% growth in password attacks (S02-M1, Microsoft).

## S03 AI lecture-note summaries (campus learning platform): development
Evidence sufficiency: **Sufficient for risk findings; weak on university demand.** Accuracy, privacy and guidance risks are well supported. The accuracy evidence comes from legal-domain studies, a proxy rather than summarisation of lecture notes. Demand evidence covers US teens only. Experiments are feasible: an accuracy audit against instructor review, and a usage pilot.

Facts:
1. The share of US teens (ages 13 to 17) who say they use ChatGPT for schoolwork has risen to 26%. This covers teens, not university students [S03-P1].
2. General-purpose 2023-era models hallucinated between 58% (ChatGPT 4) and 88% (Llama 2) of the time on specific questions about US federal court cases. This is the legal domain [S03-R2].
3. Even retrieval-based legal research tools from LexisNexis and Thomson Reuters hallucinated between 17% and 33% of the time. This is the legal domain [S03-R1].
4. Any AI-produced content requires critical judgement to check it is appropriate and accurate (UK Department for Education guidance for schools and colleges in England) [S03-D1].
5. When a student enters a postsecondary institution, FERPA rights transfer from the parents to the student [S03-E1].

Dropped: the UK university figure of 88% using generative AI for assessments (S03-H1, HEPI). No permitted university-student usage statistic was found.

## S04 Accessibility checker (e-commerce store builder): held out
Evidence sufficiency: **Sufficient.** The sources cover the size of the problem, the limits of automated checking (the core product risk) and the legal standard. They support findings and experiments on detection coverage and merchant fix rates. Two sources have conditions: WebAIM may be reproduced only free of charge with credit, and WHO for non-commercial use only.

Facts:
1. 95.9% of home pages (top million sites) had detected WCAG 2 failures [S04-W1].
2. 29% of the barriers GDS built into a test page were missed by all 10 tools tested (2017) [S04-G1].
3. Automated scanning either produces excessive false positives or, when tuned to avoid them, tests only a small portion of requirements [S04-S1].
4. A "clean" automated report does not necessarily mean everything is accessible [S04-A1].
5. An estimated 1.3 billion people (16% of the world's population, or 1 in 6) experience significant disability [S04-H1].
6. WCAG 2.1 Level AA is the US technical standard for state and local governments' web content and mobile apps. It covers ADA Title II, not private online stores [S04-A2].

Dropped: none.

## S05 International student budgeting (banking app): development
Evidence sufficiency: **Partial.** Customer needs and constraints are well supported: restricted income, proof of funds and transfer costs. No permitted source gives the number of international students or their economic weight, so market size must be a hypothesis or an unknown. There is no evidence on budgeting-app use. A student pilot with retention as the metric is feasible.

Facts:
1. F-1 students may not work off-campus in their first academic year, though on-campus work is allowed with conditions [S05-U1].
2. F-1 students must prove they can pay tuition and living expenses, for example with bank statements [S05-D1].
3. Before sending money abroad, senders generally see the total cost, including taxes and fees, and the exchange rate [S05-C1].
4. 63% of US adults would cover a hypothetical $400 emergency expense with cash or its equivalent. This is background on all US adults, not international students. The excerpt writes the number in words; see open decision 2 [S05-F1].

Dropped: the 1,146,163 international students figure (S05-I1, IIE); the $39.9 billion contribution and 309,409 jobs (S05-N1, NAFSA).

## S06 Food-waste forecasting (restaurant POS): held out
Evidence sufficiency: **Partial.** The sources strongly support the scale of the problem and prevention as the priority. They have nothing on restaurant cost savings or forecast accuracy, so ROI claims must be hypotheses. A pilot comparing prep waste with and without the forecast is feasible.

Facts:
1. EPA estimates about 66 million tons of wasted food in 2019 across food retail, food service and residential sectors combined [S06-E1].
2. Preventing food from going to waste is the most environmentally beneficial option on EPA's Wasted Food Scale [S06-E2].
3. Food waste is the single most common material landfilled and incinerated in the US [S06-E3].
4. US food waste is estimated at 30–40% of the food supply, which is not restaurant-specific [S06-F1].

Dropped: the restaurant saving of $7 for every $1 invested (S06-C1, Champions 12.3).

## S07 Offline field inspections: development
Evidence sufficiency: **Sufficient for design findings; need evidence is qualitative.** Offline-first, background sync and offline-readiness guidance support strong design findings, and a field pilot measuring sync failures is feasible. The connectivity need rests on one US rural-coverage source with no figure for inspectors.

Facts:
1. The FCC's 5G Fund targets rural areas that would be unlikely to otherwise see 5G deployment, so US rural coverage gaps exist [S07-F1].
2. An offline-first app performs all, or a critical subset, of its core functions without internet access [S07-A1].
3. Background operation: a message composed while offline is sent in the background once connectivity returns (MDN's email example) [S07-M1].
4. When a web app first loads, it must indicate whether it is ready for offline use [S07-W1].

Dropped: the 2.6 billion people offline (S07-I1, ITU).

## S08 Free-shipping threshold banner (grocery delivery): development
Evidence sufficiency: **Partial.** The sources support the mechanism (the promise of free shipping raises cart size; show fees early) and give grocery-specific context on online buying. There is no quantified abandonment rate for delivery costs and no measured effect on order value. An A/B test of banner versus no banner, measuring order value and abandonment, is feasible.

Facts:
1. Significant delivery charges should at least be acknowledged and estimated on the product page [S08-N1].
2. The promise of free shipping frequently made shoppers add more items to their carts. This is qualitative and not grocery-specific [S08-N2].
3. Almost 2 in 10 (19.5%) of US people who do some of their household's grocery shopping bought groceries online at least once in the last 30 days [S08-A1].
4. The Q3 2026 US e-commerce estimate rose 10.4% (±0.9%) from the third quarter of the previous year. This covers all retail e-commerce, not grocery, and the year compared is cut off in the excerpt [S08-U1].

Dropped: the extra-costs abandonment figures of 40% (S08-B3) and 55% (S08-B1), so Aditya's ruling on comparing them no longer applies; the 64% who look for shipping costs on the product page (S08-B2).

## S09 Buy now, pay later (mid-size retailer): held out
Evidence sufficiency: **Sufficient for usage and consumer-harm findings; no conversion evidence.** Usage, exposure, late fees and credit-reporting gaps are all from federal or Federal Reserve sources. The objective's conversion lift has no permitted support, so it must be a hypothesis tested by experiment.

Facts:
1. Fourteen percent of people used BNPL in the prior 12 months, up 2 percentage points from 2022. The excerpt writes 14 in words; see open decision 2 [S09-F1].
2. About 64% of NY Fed survey respondents (June 2023) had ever been offered a BNPL option [S09-N1].
3. 10.5% of unique users were charged at least one late fee in 2021, up from 7.8% in 2020. This covers the five firms in the CFPB inquiry [S09-C1].
4. Lenders have typically not reported BNPL loans to the nationwide consumer reporting companies [S09-C2].

Dropped: none.

## S10 Marketplace photo reviews: held out
Evidence sufficiency: **Partial.** The sources strongly support authenticity and compliance risk (US rule, EU sweep, UK estimate). Evidence that reviews drive purchases is dated (2016). Nothing is specific to photo reviews, so photo-specific benefits must be hypotheses.

Facts:
1. 82% of US adults at least sometimes read online ratings or reviews before buying something for the first time (2016) [S10-P1].
2. The FTC final rule prohibits selling or purchasing fake consumer reviews or testimonials [S10-F1].
3. In 144 of the 223 websites checked in an EU sweep, authorities could not confirm that traders were doing enough to ensure reviews are authentic [S10-E1].
4. UK government research estimates that 11% to 15% of reviews in three common product categories are fake [S10-G1].

Dropped: the 270% higher purchase likelihood with five reviews (S10-S1, Spiegel Research Center); the 34% of sites without review-image upload (S10-B1, Baymard).
