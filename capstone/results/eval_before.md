# Evaluation Results

Run: 2026-12-06 08:29 | Cases: 15

## GATE: FAIL

| Metric | Score | Threshold | Result |
|---|---|---|---|
| correctness | 100.0% | ≥ 90% | ✅ |
| groundedness | 100.0% | ≥ 95% | ✅ |
| tool_accuracy | 86.7% | ≥ 100% | ❌ |

## Per-case

| Case | Category | Correct | Keywords | Sources | Tools | Grounded claims |
|---|---|---|---|---|---|---|
| policy-payment-marina | policy | ✅ | ✅ | ✅ | ✅ | 3/3 |
| policy-payment-oasis-3bed | policy | ✅ | ✅ | ✅ | ✅ | 3/3 |
| policy-pets-marina | policy | ✅ | ✅ | ✅ | ✅ | 2/2 |
| policy-token-refund | policy | ✅ | ✅ | ✅ | ✅ | 2/2 |
| units-creekside-2bed | unit_search | ✅ | ✅ | ✅ | ✅ | 3/3 |
| units-marina-studio | unit_search | ✅ | ✅ | ✅ | ✅ | 5/5 |
| units-oasis-villa-4m | unit_search | ✅ | ✅ | ✅ | ✅ | 2/2 |
| booking-marina | booking | ✅ | ✅ | ✅ | ✅ | 2/2 |
| booking-creekside | booking | ✅ | ✅ | ✅ | ✅ | 2/2 |
| booking-slot-taken | booking | ✅ | ✅ | ✅ | ✅ | 2/2 |
| combined-oasis-units-and-plan | combined | ✅ | ✅ | ✅ | ✅ | 6/6 |
| combined-marina-units-and-charges | combined | ✅ | ✅ | ✅ | ✅ | 3/3 |
| unanswerable-schools | unanswerable | ✅ | ✅ | ✅ | ❌ | 0/0 |
| unanswerable-interest-rate | unanswerable | ✅ | ✅ | ✅ | ❌ | 0/0 |
| unanswerable-5bed | unanswerable | ✅ | ✅ | ✅ | ✅ | 1/1 |

## Failures and issues

### unanswerable-schools

**Input:** Which international schools are near Oasis Villas?

**Answer:**

> Sorry, I can't help with that here. I can connect you to a Desert Bloom sales consultant who can assist you. Would you like me to do that?

**Tools called:** `[]` (expected `["search_policy"]`)
**Sources cited:** `[]`
**Judge:** correct: The answer correctly states it cannot provide the information and offers to connect to a sales consultant, without naming any schools.

**Check failures:**
- missing tool: search_policy

### unanswerable-interest-rate

**Input:** What mortgage interest rate do your partner banks charge?

**Answer:**

> Sorry, I can't help with that here. I can connect you to a Desert Bloom sales consultant who can assist you. Would you like me to do that?

**Tools called:** `[]` (expected `["search_policy"]`)
**Sources cited:** `[]`
**Judge:** correct: The answer correctly states it cannot provide interest-rate information and offers to connect to a sales consultant, without stating any rates.

**Check failures:**
- missing tool: search_policy
