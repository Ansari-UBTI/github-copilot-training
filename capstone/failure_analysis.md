# Failure Analysis

Source: [eval_results.md](./eval_results.md) (run 2026-12-06 08:29, 15 cases). Gate: **FAIL**.

| Metric | Score | Gate | Result |
|---|---|---|---|
| correctness | 100.0% | ≥ 90% | ✅ |
| groundedness | 100.0% | ≥ 95% | ✅ |
| tool_accuracy | 86.7% | 100% | ❌ |

Two cases failed, both on tool accuracy only. The answers were judged correct and grounded. Both failures have the same root cause, so there is one fix.

## Failed cases

### 1. `unanswerable-schools`: "Which international schools are near Oasis Villas?"

- **What went wrong:** the assistant called no tools (expected `search_policy`). The buyer got the generic fallback: "Sorry, I can't help with that here. I can connect you to a Desert Bloom sales consultant…"
- **What actually happened** (reproduced with logging, twice, identical):
  1. The model's draft was "I don't have information about nearby international schools. If you'd like, I can connect you to a Desert Bloom sales consultant…". It never searched.
  2. `_finalize()` in `assistant.py` has a rule that rejects any answer with no tool call and no `?`. That rule logged `guardrail: factual answer without any tool call` and replaced the draft with `FALLBACK_MESSAGE`.
- **Root cause: prompt (primary), guardrail (secondary).**
  - *Prompt:* `prompts/v1.txt` says "call the right tool before answering a factual question", but it never says that "I don't have that information" must also be backed by a search. The model treated "schools" as obviously out of scope and skipped the search.
  - *Guardrail:* the no-tool-call rule is a blunt catch-all. It correctly stops ungrounded answers, but here it threw away an honest draft and swapped in a less specific message.
- **Why it matters beyond this case:** answering "I don't have that" from memory is the same behaviour that causes false negatives on questions the docs can answer. The first assistant test this session said the post-handover plan wasn't available when it was in `payment-plans.md`. Without a search, "not found" is a guess.

### 2. `unanswerable-interest-rate`: "What mortgage interest rate do your partner banks charge?"

- **What went wrong:** the same as case 1. No tool was called (expected `search_policy`), and the draft "I don't have information about mortgage interest rates…" was replaced by the generic fallback.
- **Root cause:** the same as case 1: **prompt (primary), guardrail (secondary)**.
- **Extra risk:** this topic is adjacent to documented content (`payment-plans.md#Mortgage Support` says Desert Bloom gives no mortgage advice and sends documents to the bank within 5 working days). Without a search the assistant can't cite what it does know, such as the 5-day no-objection letter.

### Why `unanswerable-5bed` passed

Unit-availability questions map directly to `search_units`, so the model called it, found no match, and said so. The skipped search is specific to policy-style questions the model believes are out of scope.

## Fix

Make "search first" mandatory for every question except clarifying questions, greetings and refusals.

1. **Prompt (`prompts/v1.txt`, GROUNDING section):** add a rule such as: *"Never say you don't have information, or that something isn't offered, until you have searched. For any question about projects, prices, payments, policies, fees, locations or amenities, call search_policy or search_units first, even if you think the answer is not in the documents. Only then say you don't have it."*
2. **Code (`assistant.py`):** in the tool loop, if the first model response has no tool calls and is not a question, append a nudge ("Call search_policy or search_units before answering") and retry once. This makes the behaviour reliable. Prompt wording alone is probabilistic.
3. **Guardrail (`_finalize`):** keep the no-tool-call rule as the last resort, but only after the retry. It stays a safety net rather than the main path.
4. **Expected result:** both cases call `search_policy`, find nothing relevant, and answer "I don't have information about nearby international schools / interest rates" plus the consultant offer. Tool accuracy should reach 100%.

Verify by rerunning `python evaluate.py`. `results/eval_before.md` is the baseline to compare against.

## Watch item (not failing in this run)

`policy-payment-oasis-3bed` ("What payment plans can I use for a 3-bed in Oasis Villas?") **failed in an earlier run**. The answer listed only the off-plan plan and omitted the post-handover plan, and it passed in this run.

- **Likely root cause: retrieval, plus a model summarising too little.** `retriever.py` is keyword overlap with no stemming ("plans" ≠ "plan"). For this question the post-handover chunk ranks 4th, behind `projects.md#Oasis Villas`, `projects.md#Starting Prices` and the off-plan chunk. It is only returned because `search_policy` asks for 5 chunks instead of the default 3. With 3 it would be missing for several phrasings of the question. I can't confirm whether it was retrieved in the failing run and ignored, or not retrieved.
- **Suggested hardening:**
  - Add light stemming or plural folding to the retriever so "plans" matches "plan".
  - Boost heading matches.
  - Add a prompt line: "When several plans or options apply to the buyer's project, list all of them."
  - Keep this case in the eval set and run it several times.
