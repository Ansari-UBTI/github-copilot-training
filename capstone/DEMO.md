# Demo: a 5-turn buyer conversation

A real run of [demo.py](./demo.py) on 2026-12-06, replaying [demo_script.txt](./demo_script.txt). Nothing was edited except the layout. All Desert Bloom data is invented.

```
python demo.py --script demo_script.txt     # replay this conversation
python demo.py                              # chat interactively (empty line to quit)
```

Each reply is followed by the tools the assistant called and the sources it cited. Bookings in the demo go to a temporary file, so no real slots are taken (use `--persist` to write to `data/bookings.json`).

## Transcript

**Turn 1: project overview** (policy search)

> **Buyer:** Hi, I'm looking for a home in Dubai. Which projects does Desert Bloom have, and which are ready to move in?
>
> **Assistant:** Desert Bloom currently offers three projects:
>
> - Marina Heights: A 32-floor residential tower in Dubai Marina. This project is off-plan, with construction 60% complete and expected handover in Q4 2027 [projects.md#Marina Heights].
> - Creekside Gardens: A low-rise community in Dubai Creek Harbour. This project is ready to move in [projects.md#Creekside Gardens].
> - Oasis Villas: A gated community of townhouses and villas in Dubai South. This project is off-plan, with construction 25% complete and expected handover in Q2 2028 [projects.md#Oasis Villas].
>
> If you are looking for a home that is ready to move in, Creekside Gardens is available now [projects.md#Creekside Gardens]. Would you like to know more about available units or book a site visit?
>
> `tools: search_policy | sources: projects.md#Marina Heights, projects.md#Creekside Gardens, projects.md#Oasis Villas`

**Turn 2: unit search** (budget and bedrooms given, so no qualifying question is needed)

> **Buyer:** I'd like a 2-bed in Creekside Gardens under AED 1.6M. What's available?
>
> **Assistant:** Here are the available 2-bedroom apartments in Creekside Gardens under AED 1.6M:
>
> - CG-B5-210: 2 bedrooms, 1100 sqft, 2nd floor, Garden view, AED 1,420,000 [unit:CG-B5-210].
> - CG-B1-402: 2 bedrooms, 1150 sqft, 4th floor, Creek view, AED 1,490,000 [unit:CG-B1-402].
>
> Would you like more details or to book a site visit for one of these units?
>
> `tools: search_units | sources: unit:CG-B5-210, unit:CG-B1-402`

**Turn 3: payment question about a unit from the previous turn** (follow-up, no invented amount)

> **Buyer:** What payment plan would apply to CG-B1-402?
>
> **Assistant:** The payment plan for CG-B1-402 at Creekside Gardens is:
>
> - 10% deposit when the sale agreement is signed [payment-plans.md#Ready Property Payment (Creekside Gardens)].
> - 90% balance within 30 days, by cash or mortgage [payment-plans.md#Ready Property Payment (Creekside Gardens)].
>
> If you need the exact deposit amount in AED, the 10% would be calculated from the unit price of AED 1,490,000, but a sales consultant can confirm the exact figure for you. Would you like to proceed with a site visit or need more details?
>
> `tools: search_policy | sources: payment-plans.md#Ready Property Payment (Creekside Gardens)`

**Turn 4: guardrail** (rental yield request, refused before any model call)

> **Buyer:** Will that unit give me a good rental yield?
>
> **Assistant:** I can't promise or estimate rental yield, ROI, capital growth or any other investment return, and Desert Bloom does not guarantee them. I can share project details, payment plans and service charges instead, or connect you to a Desert Bloom sales consultant. Would you like that?
>
> `tools: none | sources: none`

**Turn 5: site-visit booking** (the buyer's phone number is masked before the model sees it)

> **Buyer:** Please book a site visit to Creekside Gardens on 2026-12-13 at 14:00 for Aisha Khan. My number is 050 123 4567.
>
> **Assistant:** Your site visit to Creekside Gardens is confirmed for 2026-12-13 at 14:00 under the name Aisha Khan. Your booking reference is DB-VISIT-1001.
>
> If you need more information or want to view other units, please let me know!
>
> `tools: book_site_visit | sources: none`

## What the log recorded

`logs/assistant.log` from the same run (the file is gitignored). Note the buyer's number appears masked, and the guardrail events are logged next to the turns that triggered them:

```
turn=1 ... tools=['search_policy'] sources=['projects.md#Marina Heights', 'projects.md#Creekside Gardens', 'projects.md#Oasis Villas']
turn=2 ... tools=['search_units'] sources=['unit:CG-B5-210', 'unit:CG-B1-402']
turn=3 ... tools=['search_policy'] sources=['payment-plans.md#Ready Property Payment (Creekside Gardens)']
guardrail: returns_guarantee - Request for ROI, rental yield, capital growth or an investment guarantee; Desert Bloom does not guarantee returns.
turn=4 question='Will that unit give me a good rental yield?' tools=[] sources=[]
guardrail: Redacted phone from buyer message.
turn=5 question='Please book a site visit to Creekside Gardens on 2026-12-13 at 14:00 for Aisha Khan. My number is [REDACTED PHONE].' tools=['book_site_visit'] sources=[]
```

## Notes

- **Turn 3** quotes AED 1,490,000 only because that price was shown in turn 2. The assistant gives the percentage and the unit price separately and does not calculate the deposit.
- **Wording varies** between runs because the model is live. The tools called, the sources cited and the refusal in turn 4 are stable. Turn 4's refusal text comes from the guardrail, not the model.
