DRAFT by Claude Code (corpus subagent), 2026-12-17 — Aditya to approve or edit before evaluation.

# Essential reference facts per scenario (draft)

Each fact is something a good brief should cover. Bracketed ids point to `corpus/<SID>/sources.json`. Facts paraphrase
the stored excerpts. A few add context taken from the same verified page (marked "page context"). Held-out scenarios (S04, S06, S09, S10) are listed for completeness. Per
`eval/split.json`, they must not be used to tune prompts.

## S01 One-page checkout (online shoe store)
1. Cart abandonment averages about 70% (70.22%, averaged across studies) [S01-B1].
2. 17% of users have abandoned because of checkout complexity. The average checkout has 5.1 steps and 11.3 form fields [S01-B2].
3. Baymard estimates a 35.26% conversion-rate gain is possible through better checkout design. This is an estimate, not a measured result for one-page checkout [S01-B3].
4. Collapsing to one page is not automatically better. Users had few problems moving between multiple steps, and the number of form fields matters more [S01-B4, S01-B2].

## S02 Passwordless login (passkeys, B2B SaaS)
1. NIST SP 800-63B requires verifiers to offer a phishing-resistant option at AAL2 [S02-N1].
2. CISA names FIDO/WebAuthn as the only widely available phishing-resistant authentication [S02-C1].
3. Passkeys resist phishing better than SMS one-time codes [S02-G1].
4. Adoption: 53% of people in a FIDO-commissioned 2024 survey had enabled passkeys on at least one account. The survey was commissioned by a vendor body [S02-F1].
5. Password attacks have grown 3,378%, to more than 4,000 per second (Microsoft's own telemetry) [S02-M1].

## S03 AI lecture-note summaries (campus learning platform)
1. Student use of generative AI is high and rising: 88% of UK students used it for assessments, up from 53% [S03-H1]. Among US teens, 26% use ChatGPT for schoolwork [S03-P1].
2. AI output can be fabricated ("hallucination"). One cited study found 58–82% hallucination on legal queries with 2023-era models [S03-M1].
3. FERPA rights transfer to the student at a postsecondary institution, so summaries built from course records raise student-privacy obligations [S03-E1].

## S04 Accessibility checker (e-commerce store builder)
1. 95.9% of the top million home pages had detected WCAG 2 failures [S04-W1].
2. Automated checkers miss barriers. In GDS's test, 29% of the planted barriers were missed by all 10 tools [S04-G1].
3. Automated scans either produce excessive false positives or test only a small part of the requirements [S04-S1]. A "clean" report does not mean a site is accessible [S04-A1].
4. About 1.3 billion people (16%, or 1 in 6) experience significant disability [S04-H1].

## S05 International student budgeting (banking app)
1. 1,146,163 international students studied in the US in 2025/26 [S05-I1].
2. International students contributed $39.9 billion and supported 309,409 US jobs [S05-N1].
3. Before an international money transfer, senders generally see the total cost, fees and exchange rate. Transfers are a core budgeting need [S05-C1].
4. 63% of US adults would cover a $400 emergency expense with cash or its equivalent. This covers all US adults, not international students specifically [S05-F1].

## S06 Food-waste forecasting (restaurant POS)
1. EPA estimates about 66 million tons of wasted food from retail, food service and residential sectors in 2019 [S06-E1].
2. In a business-case review, the average restaurant saved $7 for every $1 invested in reducing kitchen food waste [S06-C1].
3. Prevention is the most environmentally beneficial option on EPA's Wasted Food Scale, which favours forecasting over disposal [S06-E2].
4. Food waste is the single most common material landfilled and incinerated in the US [S06-E3].

## S07 Offline field inspections
1. 2.6 billion people, one-third of the world, are still offline. Connectivity cannot be assumed [S07-I1].
2. An offline-first app performs all, or a critical subset, of its core functions without internet [S07-A1].
3. Background sync: actions taken offline are completed when the network returns [S07-M1].
4. Offline readiness must be communicated to users when the app first loads [S07-W1].

## S08 Free-shipping threshold banner (grocery delivery)
1. Extra costs, mainly shipping, are the top abandonment reason: 40% of non-browsing abandoners [S08-B3]. Another Baymard article reports 55% of users [S08-B1]. The two figures come from different survey bases, so they need owner review.
2. 64% of users look for shipping costs as early as the product page [S08-B2].
3. Significant delivery charges should be acknowledged and estimated on the product page [S08-N1].
4. US e-commerce in Q3 2026 was up 10.4% on Q3 2025 (the year is page context). This is general retail context, not grocery-specific [S08-U1].

## S09 Buy now, pay later (mid-size retailer)
1. 14% of US adults used BNPL in the prior 12 months [S09-F1]. About 64% of NY Fed survey respondents had been offered it [S09-N1].
2. Late fees are increasing: 10.5% of users were charged at least one in 2021, up from 7.8% [S09-C1].
3. BNPL loans have typically not been reported to the nationwide credit bureaus. This creates a visibility and loan-stacking risk [S09-C2].

## S10 Marketplace photo reviews
1. A product with five reviews has a 270% higher purchase likelihood than a product with none [S10-S1].
2. 34% of e-commerce sites don't let users upload images with reviews [S10-B1].
3. The US FTC final rule prohibits buying or selling fake reviews and testimonials [S10-F1].
4. An EU sweep could not confirm review authenticity measures on 144 of 223 websites [S10-E1].
