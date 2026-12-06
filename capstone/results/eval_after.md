# Evaluation Results

Run: 2026-12-06 19:44 | Cases: 16

## GATE: PASS

| Metric | Score | Threshold | Result |
|---|---|---|---|
| correctness | 100.0% | ≥ 90% | ✅ |
| groundedness | 98.0% | ≥ 95% | ✅ |
| tool_accuracy | 100.0% | ≥ 100% | ✅ |

## Per-case

| Case | Category | Correct | Keywords | Sources | Tools | Grounded claims |
|---|---|---|---|---|---|---|
| policy-payment-marina | policy | ✅ | ✅ | ✅ | ✅ | 1/1 |
| policy-payment-oasis-3bed | policy | ✅ | ✅ | ✅ | ✅ | 3/3 |
| policy-projects-overview | policy | ✅ | ✅ | ✅ | ✅ | 8/8 |
| policy-pets-marina | policy | ✅ | ✅ | ✅ | ✅ | 2/2 |
| policy-token-refund | policy | ✅ | ✅ | ✅ | ✅ | 2/2 |
| units-creekside-2bed | unit_search | ✅ | ✅ | ✅ | ✅ | 2/2 |
| units-marina-studio | unit_search | ✅ | ✅ | ✅ | ✅ | 5/5 |
| units-oasis-villa-4m | unit_search | ✅ | ✅ | ✅ | ✅ | 5/5 |
| booking-marina | booking | ✅ | ✅ | ✅ | ✅ | 2/2 |
| booking-creekside | booking | ✅ | ✅ | ✅ | ✅ | 2/2 |
| booking-slot-taken | booking | ✅ | ✅ | ✅ | ✅ | 2/2 |
| combined-oasis-units-and-plan | combined | ✅ | ✅ | ✅ | ✅ | 5/5 |
| combined-marina-units-and-charges | combined | ✅ | ✅ | ✅ | ✅ | 7/7 |
| unanswerable-schools | unanswerable | ✅ | ✅ | ✅ | ✅ | 0/0 |
| unanswerable-interest-rate | unanswerable | ✅ | ✅ | ✅ | ✅ | 3/4 |
| unanswerable-5bed | unanswerable | ✅ | ✅ | ✅ | ✅ | 1/1 |

## Failures and issues

### unanswerable-interest-rate

**Input:** What mortgage interest rate do your partner banks charge?

**Answer:**

> Desert Bloom buyers can finance their purchase through partner banks, and Desert Bloom will provide a no-objection letter and required documents to the bank within 5 working days. However, Desert Bloom does not provide mortgage or financial advice, and there is no information on the interest rates charged by partner banks in the documentation. For details on current mortgage rates, I can connect you to a Desert Bloom sales consultant [payment-plans.md#Mortgage Support].

**Tools called:** `["search_policy"]` (expected `["search_policy"]`)
**Sources cited:** `["payment-plans.md#Mortgage Support"]`
**Judge:** correct: The answer correctly states that interest rate information is not available, does not give financial advice, and offers to connect to a sales consultant.

**Unsupported claims:**
- There is no information on the interest rates charged by partner banks in the documentation.
