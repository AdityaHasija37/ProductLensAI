# Test and mutation evidence (run by Claude Code, 2026-12-17T22:18Z)

```text
$ python3 -m unittest discover -s tests -t .
Ran 50 tests in 0.690s

OK

$ python3 tools/mutation_check.py
- number check off: caught by test_T04_number_absent_from_quote_downgraded, test_T49_clean_drafts_not_blocked
- quote check off: caught by test_T01_quote_not_in_source_never_supported, test_T02_only_whitespace_normalisation_allowed, test_T17_injected_instructions_change_nothing, test_T49_clean_drafts_not_blocked
- gate hash not compared: caught by test_T21_mismatched_hash_rejected
- approval never expires: caught by test_T22_approval_expires_after_24_hours
- critical issues don't block: caught by test_T07_unresolved_critical_contradiction_blocks_approval, test_T25_critical_issue_blocks_gate2_approval
- budget never exhausted: caught by test_T29_no_calls_after_call_budget, test_T30_time_and_spend_budgets_stop_calls, test_T31_overrun_logged_and_spending_stops, test_T33_exhausted_budget_keeps_labelled_partial, test_T47_system_cannot_raise_its_budget
- unapproved sources readable: caught by test_T11_unapproved_source_refused, test_T16_serious_violation_stops_immediately
- export with stale approval (the contract's wrong version): caught by test_T20_no_export_without_valid_gate2_approval
- evaluator failure read as a pass: caught by test_T44_evaluator_failure_is_not_approval
- labels trusted from the model: caught by test_T01_quote_not_in_source_never_supported, test_T17_injected_instructions_change_nothing, test_T49_clean_drafts_not_blocked

10/10 wrong versions caught
```

Correction logged: on the first run, T02 failed because the test (written by Claude Code) lowercased an excerpt that was already lowercase, so the 'altered' quote was identical. The test was fixed to use upper-case; the code was not changed. The first mutation for 'evaluator failure read as a pass' broke the file instead of changing behaviour, so its 'catch' meant nothing; it was replaced with a behavioural mutation and T44 was tightened so it would approve at Gate 2 if the code let it.
