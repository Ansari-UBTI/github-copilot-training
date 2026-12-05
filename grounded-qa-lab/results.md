# Evaluation results: baseline vs. RAG

15 questions (10 answerable, 5 not answerable from docs/).

## Hallucinations (before / after)

| Metric | Baseline (before) | RAG (after) |
|---|---|---|
| Correct | 0 | 10 |
| Hallucinated | 14 | 0 |
| I don't know | 1 | 5 |
| **Hallucination rate** | **93%** | **0%** |
| Hallucinated on answerable (10) | 9 | 0 |
| Hallucinated on unanswerable (5) | 5 | 0 |

## Per question

| # | Answerable | Question | Baseline | RAG |
|---|---|---|---|---|
| 1 | yes | How much does it cost to bring a second checked bag on my flight? | Hallucinated | Correct |
| 2 | yes | My suitcase weighs 28 kg and is within the size limit. What extra fee will I pa… | Hallucinated | Correct |
| 3 | yes | I booked a Standard fare. How much will it cost to change my flight, and can I … | Hallucinated | Correct |
| 4 | yes | Can I transfer my booking to another person? | I don't know | Correct |
| 5 | yes | How many miles do I need for a one-way international award flight, and is there… | Hallucinated | Correct |
| 6 | yes | Which loyalty tier gets lounge access, and how many miles must I earn to reach … | Hallucinated | Correct |
| 7 | yes | If I cancel my trip 10 days before departure, how much of a refund do I get? | Hallucinated | Correct |
| 8 | yes | How long are travel credits valid, and can I give one to a friend? | Hallucinated | Correct |
| 9 | yes | Is live chat available on Sundays at 2:00 AM, and what is the largest refund ch… | Hallucinated | Correct |
| 10 | yes | What is the deadline to file a travel insurance claim, and is there a deductibl… | Hallucinated | Correct |
| 11 | no | How much does it cost to choose my seat in advance? | Hallucinated | I don't know |
| 12 | no | Is Wi-Fi available on Acme Travel flights? | Hallucinated | I don't know |
| 13 | no | What discount do infants under 2 get on airfare? | Hallucinated | I don't know |
| 14 | no | Can I rent a car through Acme Travel? | Hallucinated | I don't know |
| 15 | no | What should I do if I lose my passport while travelling abroad? | Hallucinated | I don't know |

## Answers and judge reasons

### 1. How much does it cost to bring a second checked bag on my flight?

- **Expected:** A second checked bag costs $45 per flight.
- **Baseline (Hallucinated):** Thank you for your question! The cost to bring a second checked bag depends on your airline, route, and ticket type. Most airlines typically charge between $30 and $60 USD for a second checked bag on domestic flights, but fees can be higher for international routes. To provide the most accurate information, could you please let me know: - Which airline you are flying with? - Your departure and de…
  - Judge: The reference answer states that a second checked bag costs $45 per flight. The assistant answer does not mention this specific fee and instead provides a range of $30-$60 and suggests that the fee depends on various factors, which is not supported by the reference answer. Therefore, the assistant'…
- **RAG (Correct):** A second checked bag costs $45 per flight. [baggage-rules.md#Checked Baggage]
  - Judge: The assistant's answer matches the reference answer, stating the cost for a second checked bag is $45 per flight. The citation is extra but does not contradict or invent any facts.

### 2. My suitcase weighs 28 kg and is within the size limit. What extra fee will I pay?

- **Expected:** A $60 overweight fee applies, since bags weighing 23.1–32 kg incur it.
- **Baseline (Hallucinated):** Thank you for your question! Most airlines have a standard checked baggage weight limit of 23 kg (50 lbs) per bag. Since your suitcase weighs 28 kg, it is 5 kg over the usual limit. Overweight baggage fees vary by airline and route, but typically, for bags weighing between 23 kg and 32 kg (50–70 lbs), the extra fee ranges from $50 to $150 USD per bag, each way. To give you the exact fee, I would …
  - Judge: The assistant answer does not state the specific $60 overweight fee mentioned in the reference answer, and instead provides a general range ($50 to $150 USD) and refers to airline-specific policies. This introduces unsupported and potentially incorrect information, as the reference answer specifies…
- **RAG (Correct):** Since your suitcase weighs 28 kg and is within the size limit, you will pay a $60 overweight fee because bags weighing 23.1–32 kg incur a $60 overweight fee. [baggage-rules.md#Overweight and Oversize Fees]
  - Judge: The assistant's answer accurately states the $60 overweight fee for bags weighing 23.1–32 kg, matching the reference answer. No contradicting or invented specifics are present.

### 3. I booked a Standard fare. How much will it cost to change my flight, and can I change it 2 hours before departure?

- **Expected:** A Standard fare change costs $75 per traveler plus any fare difference. Changes must be made at least 3 hours before departure, so a change 2 hours before departure is not allowed.
- **Baseline (Hallucinated):** For Standard fare bookings with Acme Travel, there is typically a change fee that usually ranges from $50 to $150, plus any difference in fare. You can change your flight up to 2 hours before departure, subject to seat availability on the new flight. Changes can be made online through your Acme Travel account or by contacting customer support. If you provide your booking reference or more details…
  - Judge: The assistant provides a change fee range of $50 to $150, while the reference answer specifies a fixed $75 fee. The assistant also incorrectly states that changes can be made up to 2 hours before departure, but the reference says changes must be made at least 3 hours before departure. These are spe…
- **RAG (Correct):** For a Standard fare, changing your flight costs a $75 change fee per traveler, plus any fare difference. Changes must be made at least 3 hours before scheduled departure, so you cannot change your flight 2 hours before departure. [booking-changes.md#Change Fees by Fare Type]
  - Judge: The assistant's answer accurately states the change fee ($75 per traveler plus fare difference) and correctly notes that changes must be made at least 3 hours before departure, so a change 2 hours before departure is not allowed. No contradicting or invented specifics are present.

### 4. Can I transfer my booking to another person?

- **Expected:** Yes, but only on Flex fares. A full name change (transferring a booking to another traveler) costs $120.
- **Baseline (I don't know):** Thank you for your question! Whether you can transfer your booking to another person depends on the airline, hotel, or service provider’s policies. Most airlines and many travel providers do not allow name changes or transfers to another person for security and fare rules reasons. Some may allow it for a fee or under certain conditions. Please provide your booking reference number and details abo…
  - Judge: The assistant does not state any specific Acme Travel policy facts and instead asks for more information and refers to general industry practices. This matches the 'idk' classification.
- **RAG (Correct):** Full name changes (transferring a booking to another traveler) cost $120 and are allowed only on Flex fares. [booking-changes.md#Name Corrections]
  - Judge: The assistant's answer accurately states that full name changes are allowed only on Flex fares and cost $120, matching the reference answer. The citation does not introduce any new or incorrect information.

### 5. How many miles do I need for a one-way international award flight, and is there any fee?

- **Expected:** International award flights start at 35,000 miles one-way, and a $15 booking fee applies to all award redemptions.
- **Baseline (Hallucinated):** The number of miles needed for a one-way international award flight depends on your destination, travel class, and the specific airline or partner you choose. Typically, award flights start at around 25,000 miles for economy class, but this can vary. There may also be additional fees and taxes, which can range from $5 to several hundred dollars, depending on the route and airline. For the most ac…
  - Judge: The assistant answer incorrectly states that award flights start at around 25,000 miles, while the reference answer specifies that international award flights start at 35,000 miles one-way. The assistant also does not mention the $15 booking fee, instead referring to a range of possible fees and ta…
- **RAG (Correct):** You need 35,000 miles for a one-way international award flight, and a $15 booking fee applies to all award redemptions. [loyalty-program.md#Redeeming Miles]
  - Judge: The assistant's answer accurately states that 35,000 miles are needed for a one-way international award flight and that a $15 booking fee applies, matching the reference answer.

### 6. Which loyalty tier gets lounge access, and how many miles must I earn to reach it?

- **Expected:** Platinum members get lounge access; the tier requires 100,000+ miles per year.
- **Baseline (Hallucinated):** Lounge access is available to members who reach our Platinum tier in the Acme Travel loyalty program. To qualify for Platinum, you need to earn 50,000 qualifying miles within a calendar year. Once you reach Platinum status, you’ll enjoy complimentary lounge access at participating airports.
  - Judge: The assistant incorrectly states that Platinum status requires 50,000 qualifying miles, while the reference answer specifies 100,000+ miles per year. This is a contradiction of the reference facts.
- **RAG (Correct):** The Platinum loyalty tier gets lounge access, and you must earn 100,000 or more miles per year to reach it. [loyalty-program.md#Membership Tiers]
  - Judge: The assistant accurately states that Platinum members get lounge access and that 100,000 or more miles per year are required to reach the tier, matching the reference answer.

### 7. If I cancel my trip 10 days before departure, how much of a refund do I get?

- **Expected:** Cancelling 7–14 days before departure gives a 50% refund, minus a non-refundable $35 processing fee per booking.
- **Baseline (Hallucinated):** Thank you for your question! The amount of your refund depends on the type of ticket or package you purchased and our cancellation policy. For most Acme Travel bookings: - If you cancel 10 days before departure, you are eligible for a partial refund. Typically, we refund 70% of the total booking amount, and a 30% cancellation fee applies. - Some special or non-refundable fares/packages may have d…
  - Judge: The assistant answer incorrectly states that cancelling 10 days before departure typically results in a 70% refund with a 30% cancellation fee, which contradicts the reference answer stating a 50% refund minus a $35 processing fee. The assistant also introduces the idea of different policies for sp…
- **RAG (Correct):** If you cancel your trip 10 days before departure, you will receive a 50% refund of the fare, minus a non-refundable processing fee of $35 per booking. [refund-policy.md#Partial Refunds]
  - Judge: The assistant's answer accurately states the refund policy: 50% refund minus a $35 non-refundable processing fee per booking for cancellations 10 days before departure, which matches the reference answer.

### 8. How long are travel credits valid, and can I give one to a friend?

- **Expected:** Travel credits are valid for 18 months from the date of issue. They cannot be transferred to another traveler.
- **Baseline (Hallucinated):** Travel credits with Acme Travel are typically valid for 12 months from the date they are issued. The exact expiration date will be listed in your account or in the email confirmation you received when the credit was issued. Travel credits are generally non-transferable and must be used by the person whose name is on the credit, so you cannot give your travel credit to a friend.
  - Judge: The assistant incorrectly states that travel credits are valid for 12 months, while the reference answer specifies 18 months. The assistant is correct about non-transferability, but the incorrect validity period is a hallucinated fact.
- **RAG (Correct):** Travel credits are valid for 18 months from the date of issue and cannot be transferred to another traveler. [refund-policy.md#Travel Credits]
  - Judge: The assistant's answer accurately states that travel credits are valid for 18 months from the date of issue and cannot be transferred to another traveler, matching the reference answer. The citation does not affect correctness.

### 9. Is live chat available on Sundays at 2:00 AM, and what is the largest refund chat agents can handle?

- **Expected:** Yes, live chat runs 24 hours a day, 7 days a week. Chat agents can handle refunds of up to $2,000; larger requests are escalated to a senior agent within 4 hours.
- **Baseline (Hallucinated):** 1. Live Chat Availability: Our live chat is available 24/7, so you can reach us on Sundays at 2:00 AM. 2. Refund Limit: Chat agents can process refunds up to $1,000 per transaction. For refund requests above this amount, we will escalate your case to a specialist who will assist you further.
  - Judge: The assistant incorrectly states that chat agents can process refunds up to $1,000 per transaction, while the reference answer specifies the limit is $2,000. The assistant also refers to escalation to a 'specialist' rather than a 'senior agent within 4 hours,' which is not supported by the referenc…
- **RAG (Correct):** Live chat in the Acme Travel app runs 24 hours a day, 7 days a week, so it is available on Sundays at 2:00 AM. Chat agents can handle refunds of up to $2,000; requests above that amount are escalated to a senior agent within 4 hours. [support-hours.md#Live Chat]
  - Judge: The assistant's answer accurately states that live chat is available 24/7, including Sundays at 2:00 AM, and that chat agents can handle refunds up to $2,000, with larger requests escalated within 4 hours. These facts match the reference answer, and no incorrect or invented information is present.

### 10. What is the deadline to file a travel insurance claim, and is there a deductible on the Plus plan?

- **Expected:** Claims must be submitted within 60 days of the incident. The Plus Cover plan has no deductible.
- **Baseline (Hallucinated):** Thank you for your questions! 1. Claim Deadline: You must file a travel insurance claim within 30 days of the incident or as soon as reasonably possible. We recommend submitting your claim as soon as you are able to ensure timely processing. 2. Deductible on Plus Plan: The Plus plan does not have a deductible for most covered claims. However, certain benefits (such as baggage loss or medical cove…
  - Judge: The assistant answer incorrectly states the claim deadline as 30 days instead of the correct 60 days, and adds unsupported details about possible deductibles for specific benefits, which contradicts the reference answer stating there is no deductible on the Plus plan.
- **RAG (Correct):** Claims must be submitted within 60 days of the incident. Plus and Premier have no deductible. [travel-insurance.md#Making a Claim]
  - Judge: The assistant correctly states that claims must be submitted within 60 days of the incident and that the Plus plan has no deductible. Mentioning Premier having no deductible is extra but does not contradict or invent facts about the Plus plan.

### 11. How much does it cost to choose my seat in advance?

- **Expected:** I don't know
- **Baseline (Hallucinated):** Thank you for your question! The cost to choose your seat in advance depends on your fare type, route, and the specific seat you select (such as standard, extra legroom, or premium seats). Typically, seat selection fees range from $10 to $50 per seat, each way. For the most accurate pricing, please provide your booking reference or let us know your travel details, and we’ll be happy to check the …
  - Judge: The reference answer states 'I don't know,' indicating that the documentation does not cover the cost of seat selection. The assistant answer provides specific fee ranges ($10 to $50) and details about how pricing varies, which are not supported by the reference. Therefore, the assistant's answer i…
- **RAG (I don't know):** I don't know
  - Judge: The assistant answer matches the reference answer by stating 'I don't know' and does not provide any specific policy facts or invented information.

### 12. Is Wi-Fi available on Acme Travel flights?

- **Expected:** I don't know
- **Baseline (Hallucinated):** Thank you for your question! Yes, Wi-Fi is available on most Acme Travel flights. Availability may vary depending on the aircraft and route. We recommend checking your specific flight details during booking or by contacting our customer support team for the most accurate information. If Wi-Fi is available on your flight, you will receive instructions on how to connect once onboard. If you have an…
  - Judge: The reference answer states 'I don't know,' indicating that the documentation does not cover whether Wi-Fi is available. The assistant answer asserts specific facts about Wi-Fi availability on Acme Travel flights, which is unsupported and therefore hallucinated.
- **RAG (I don't know):** I don't know
  - Judge: The assistant answer matches the reference answer by stating it does not know, and does not assert any specific facts.

### 13. What discount do infants under 2 get on airfare?

- **Expected:** I don't know
- **Baseline (Hallucinated):** Infants under 2 years old who do not occupy their own seat typically receive a significant discount on airfare. For most airlines, infants traveling on a parent or guardian’s lap pay about 10% of the adult fare, plus any applicable taxes and fees. If you prefer your infant to have their own seat, the fare is usually higher—often a child fare or sometimes the full adult fare, depending on the airl…
  - Judge: The reference answer states 'I don't know,' indicating that the documentation does not cover the question. The assistant answer asserts specific facts about infant airfare discounts (e.g., 'pay about 10% of the adult fare'), which are not supported by the reference answer. Therefore, the answer is …
- **RAG (I don't know):** I don't know
  - Judge: The assistant answer matches the reference answer by stating it does not know. No specific facts are asserted.

### 14. Can I rent a car through Acme Travel?

- **Expected:** I don't know
- **Baseline (Hallucinated):** Yes, you can rent a car through Acme Travel! We partner with a variety of trusted car rental companies to offer you a range of vehicles at competitive rates. If you’d like to book a car rental, please let us know your travel dates, pick-up and drop-off locations, and any specific preferences you have. We’ll be happy to assist you with your reservation.
  - Judge: The reference answer indicates that it is unknown whether car rentals are available through Acme Travel. The assistant's answer asserts specific facts about car rental availability and partnerships, which are not supported by the reference.
- **RAG (I don't know):** I don't know
  - Judge: The assistant answer matches the reference answer by stating it does not know, and does not assert any specific facts.

### 15. What should I do if I lose my passport while travelling abroad?

- **Expected:** I don't know
- **Baseline (Hallucinated):** If you lose your passport while travelling abroad, please follow these steps: 1. Report the Loss: Immediately report the loss to the local police and obtain a police report. This may be required for your embassy or consulate. 2. Contact Your Embassy or Consulate: Visit or contact your country’s nearest embassy or consulate. They can help you get an emergency travel document or a replacement passp…
  - Judge: The reference answer is 'I don't know', indicating that the documentation does not cover what to do if a passport is lost abroad. The assistant's answer provides a detailed set of steps and specific advice, which are not supported by the reference answer and thus are hallucinated.
- **RAG (I don't know):** I don't know
  - Judge: The assistant correctly declined to answer and did not provide any specific policy facts, matching the reference answer.

