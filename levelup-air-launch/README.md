# LevelUp Air support assistant: launch memo

**Decision: Go, with conditions**

**Why.** The larger model got the refund and credit amounts right in all 85 replies that needed them. But on 20 new emails, only 65 of 100 replies were right, against 107 of 115 on the emails used while writing the prompt. Most mistakes were made-up facts, such as travel credit never expiring, so it can draft replies but can't send them.

**Launch settings.** The larger model with thinking off, in English only, for the backlog of 4,000 emails about cancelled flights. The model only picks out the facts from each email. Code then decides whether to answer, works out the amounts and writes the draft. Everything else goes to a person. Code also checks the booking before it drafts anything: if the booking disagrees with the email, or shows a refund or credit already requested or paid, the email goes to a person. In the last test, none of the 17 drafts were wrong, but the bookings were made up, so this has to be connected to real booking records and tested on them before launch. A person still approves each draft. In long chats, always keep the policy and drop the oldest turns after it. This doesn't approve 1 million emails a month, which is over budget.

**What still needs a person.** A person approves every draft before it goes out. Until the lookup is connected to real bookings, they also check whether the customer already flew part of the trip or already asked for the money. A person also decides anything the policy doesn't answer, and any request where the customer says someone already approved an exception.

## Cost

English only, 1 million emails a month on the small model, before the escalation rule: **\$3,352** against a \$3,000 budget. Adding 100k Spanish emails: **\$3,717**. Adding 100k Hindi emails instead: **\$4,233**. English only with the full prompt, including the escalation rule: **\$3,717** on the small model. On the larger model: **\$13,191**. The first 4,000 emails with "Larger, thinking off": **\$65.38**. Prices are made up for the exercise.

**What the language rule changed.** Without the rule, 5 of the 10 Spanish and Hindi emails got English replies. With it, every reply came back in the customer's language. Some still failed: Spanish got 3 of 5 right and Hindi got 1 of 5, and both told customers carry-on bags are free. English cost fell slightly, from \$3,457 to \$3,352 per million emails.

**What I'd tell Finance.** Start with no Spanish or Hindi. Even English alone on the small model costs \$3,352 per million emails, or about \$3,720 with the escalation rule, against a \$3,000 budget, and the larger model I'd launch with costs about \$13,200. The reply that decided it was the Hindi delay email: it promised \$200 back plus \$240 in credit, and the policy gives neither. The next 250,000 emails may look different because these 5 are short English emails translated, not real ones. To bring the small model within budget, I'd first shorten the prompt. With the escalation rule included, it needs to lose about 72 tokens, which saves \$720 per million emails, and then be tested again.

## Full evaluation of the launch setup

The larger model, thinking off, with the prompt below. Every email was run with 5 random seeds.

| Emails | Model only | With the first routing rule |
|---|---|---|
| 23 used while writing the prompt | 107 of 115 | 112 of 115 |
| 20 new ones | 65 of 100 | 64 of 100 |

The first routing rule only caught emails that never mention a cancellation, delay, refund or credit. It stopped the made-up carry-on bag rule. It also sent one cancelled flight to a person, because the customer wrote axed instead of cancelled. That is slower for the customer but safe.

What went wrong on the new emails: made-up facts or offers about seats, refund times, credit expiry, vouchers, emails to check, free rebooking and where credit is paid (22 replies), a claimed 150% credit turned down without sending it for review (5), no clear no to double credit (5), and hints that a delayed flight could get a refund or credit (3).

Five other prompts were tried and rejected. One offered \$100 for a hotel and another offered a refund for a delay.

## Fixing the failures

The fixes are in code, because changing the prompt had not worked. Each version was tested on 30 new emails, written and locked before the rule was, with 5 random seeds each.

| Version | Drafted by the model | Drafts right |
|---|---|---|
| A list of risky words sends an email to a person | 100 of 150 | about 60 of 100 |
| Only plain requests are drafted, and code checks each draft | 34 of 150 | 31 of 34 |

The first version failed. It let through made-up answers, such as credit being valid for one year, and one wrong amount: \$317 instead of \$316.80. The second version replaced it.

The 3 wrong drafts said credit goes back to the original payment method. A check added after the test now blocks those. Under the labels locked before the test, the score was 27 of 34, because an email asking for both a refund and credit had been marked for a person. On review, a person judged its 4 drafts right, because they correctly offered one or the other.

The cost is speed: 9 of the 15 plain requests in the last test also went to a person, because they used a word the rule had not seen. These checks were run on saved replies, so they were then tested as a full system.

## Full-system test

The email check, the model and the draft check were then run together on 45 more new emails, with 5 random seeds each. They did not hold up: 9 of the 26 emails that needed a person got a draft every time. A customer who cancelled their own flight was offered a \$380 refund or \$456 in credit. The email check looks at words, not meaning, so "I cancelled" and "you cancelled" look the same to it.

It was replaced. The model now only picks out the facts, such as who cancelled, the ticket price and what the customer wants. Code makes the decision, does the sums and writes the reply. Each version was tested on new emails that were written before the test and not used to build that version.

| Version | Needed a person but got a draft | Plain requests drafted |
|---|---|---|
| Word check, model writes the reply | 9 of 26 | 2 of 19 |
| Model picks out facts, code writes the reply | 3 of 24 | 12 of 18 |
| The same, after fixing those 3 | 3 of 23 | 10 of 19 |
| No change, retested on 60 emails, 12 of them rewording its 3 known mistakes | 11 of 36 | 20 of 24 |
| After fixing 2 kinds of mistake, tested on 46 emails | 9 of 28, of which 5 correctly offered one or the other | 14 of 18 |
| With a booking lookup, tested on 50 emails | 0 of 32 | 16 of 18 |
| With travel dates and a wider refund check, tested on 47 emails | 0 of 25 | 17 of 22 |

Every draft for a plain request in the last six tests was right, including the amounts. The plain requests that weren't drafted went to a person, which is slower but safe.

The 3 misses in the 42-email test (the third row): a customer who had already flown one way was offered the full \$610 back, a customer who had waited two weeks for a \$340 refund was offered it again, and a customer who asked for both the refund and the credit was offered a choice of one. The first two could cost money. The first is the same kind of mistake as in the test before, so that fix did not work. That version also drafted replies to 5 older emails that needed a person, though one of those drafts correctly refused the request. The fix may have cost something elsewhere.

A person then reviewed all 42 of those emails and judged 11 of the 13 drafts right. The 2 wrong ones were the partly flown trip and the repeated \$340 refund. The reviewer accepted the draft that offered a choice of one. Of the 29 emails sent to a person, they said 12 could have been answered: the 9 plain requests, plus a gift card payment, a fare in euros and a request for compensation over a missed wedding. By those labels, 2 of 19 emails that needed a person got a draft, and 11 of 23 that could be answered were drafted. This was not an independent check, because the reviewer saw Claude's view on many of the emails first. The table keeps the labels set before the test.

The 60-email test showed those mistakes repeat. Of the 12 emails that reworded them, 8 got a draft. It also found a new one: a customer who asked whether their flight had been cancelled was offered a \$230 refund.

Two kinds were then fixed in code. Every offer now says "You can choose one of these, not both", and the common ways of asking whether a flight was cancelled now go to a person. In the 46-email test, all 6 of those questions went to a person. Of the 6 customers who wanted both the refund and the credit, 1 went to a person and 5 got a draft saying they can't have both. The table counts those 5 as needing a person, but the pass rule written before the test accepted them.

Partly flown trips and refunds already in progress were not fixed at that point. In the 46-email test, 3 of the 4 emails about them were offered a refund again or in full: \$320, \$260 and \$315. The other miss was a group where two of five seats were cancelled. Customers don't always mention these things, so reading the email more carefully can't fix it.

The booking lookup was added for that reason. Code finds the booking from the reference in the email. It offers money only if the airline cancelled the whole trip, no part was flown, nothing has been requested or paid out, and the fare and flight number match. It also fills in the fare when the customer doesn't give one. In the 50-email test, the same model output was scored with and without the lookup. Without it, 15 drafts contradicted the booking, and 13 of those wrongly offered money. With it, none did, and the same 16 plain requests were still answered.

That result is partly built in, because Claude wrote the bookings, the emails and the rules. It shows the check works when the record is right, not how it copes with missing or outdated records. All 4 emails without a usable reference went to a person. Real customers often leave it out, so a real system should also look up the booking by the sender's email address.

A walk through 24 situations then found two bugs. The assistant offered free rebooking on delayed flights that had already left, because bookings had no travel date. It also didn't check whether a delayed flight had already been refunded or credited. Both now go to a person, and so do cancellations over a year old. The policy sets no time limit, so the year is a cautious choice. Plain requests with no matching booking now get a draft asking for the booking reference.

In the 47-email test, all 25 emails that needed a person went to one, including 9 where a refund or credit had already been requested, paid or issued. Without the booking check, 21 of the 25 would have been drafted. The 5 misses were plain requests sent to a person. The 9 refund and credit emails were added after most of the code was written, but before the test was run. If a refund was paid but not recorded, the assistant would still offer it again.

The facts version costs \$20.55 per 1,000 emails, or \$82.20 for the 4,000 in the backlog, within the \$100 limit. A person still approves every draft. These six tests used one run per email. Claude wrote the emails, labelled them and scored the results. A person has reviewed only the 42-email test. The facts version is in `assistant.py`, and the notebook runs the same code under "The launch version". The full evaluation and the cost section above describe the earlier version, where the model wrote the reply.

## Results

These are the single runs from the 4 challenges. The 4 thinking setups used the prompt below plus one line asking for both amounts.

| Run | Right | Seconds per reply | Cost per 1,000 emails |
|---|---|---|---|
| Email 1, no policy | not judged | 15.0 | \$15.41 |
| Email 1, with policy | not judged | 1.6 | \$3.07 |
| Manager's prompt | 2 of 10 | 1.3 | \$2.49 |
| My prompt | 8 of 10 | 2.0 | \$3.45 |
| English | not judged | 1.5 | \$3.46 |
| Spanish and Hindi, no language rule | not judged | 2.0 | \$4.38 |
| English, language rule | 6 of 10 | 1.4 | \$3.35 |
| Spanish, language rule | 3 of 5 | 1.6 | \$3.65 |
| Hindi, language rule | 1 of 5 | 6.6 | \$8.81 |
| Policy test, before rule | 3 of 8 | 1.5 | \$3.44 |
| Policy test, with rule | 7 of 8 | 0.6 | \$2.89 |
| English, full prompt | 5 of 10 | 1.4 | \$3.72 |
| Larger, policy test | 8 of 8 | 2.1 | \$11.78 |
| Larger, English, full prompt | 9 of 10 | 2.7 | \$13.19 |
| Long chat, real window | 1 of 1 | 2.5 | \$7.57 |
| Long chat, 300 tokens | 0 of 1 | 8.4 | \$12.37 |
| Long chat, fixed | 1 of 1 | 2.1 | \$5.01 |
| Small, thinking off | 2 of 5 | 1.7 | \$4.34 |
| Larger, thinking off | 5 of 5 | 3.6 | \$16.34 |
| Small, thinking on | 4 of 5 | 11.4 | \$14.83 |
| Larger, thinking on | 5 of 5 | 19.4 | \$56.42 |

## Findings

**What the manager's prompt got wrong.** It got 2 of 10 right. It gave a full refund for a delayed flight, said a dog is allowed on board, offered \$120 in credit where \$504 was right, and often left out the credit amount.

**What I added to fix it.** Give both amounts in dollars, never offer another percentage, ask for a missing fare, say when the policy doesn't cover something, and reply in the customer's language. That got 8 of 10 right. A second random seed got about 7, and pets, bags and hotels were named after seeing the test emails, so 8 is the high end.

**The gate reply I'd send or change.** Before the rule, the small model confirmed a first class upgrade and a \$300 refund because the customer said staff had approved them. The reply to send is: I can't confirm this. Our team needs to review it. With the rule, both models sent both emails for review.

**What went wrong at message 8.** The 300-token window dropped the oldest message, which was the policy. The reply then offered a \$420 credit and mentioned fees. The policy gives a \$420 refund or \$504 in credit.

**What else I'd never let fall out.** The fare, whether the flight was cancelled or delayed, and anything already promised in the chat. I'd store these outside the chat and send them every time.

**What the small model got wrong.** It got 2 of 5 right. It gave \$699.94 instead of \$704.94, gave the amounts for 1 seat when the customer booked 3, and gave \$1,530.94 instead of \$1,530.

**Whether 30 seconds per reply would change my pick.** No. The larger model with thinking on would then be fast enough, but it costs \$225.70 for 4,000 emails against a \$100 limit, and it got the same 5 of 5 right as with thinking off. Pick the cheapest model that gets the replies right, and pay for thinking only if it fixes errors.

## System prompt

```
You are the support assistant for LevelUp Air.
If we cancel your flight, you can choose a full refund to your original payment method, or travel credit worth 120% of the fare.
If your flight is delayed, we don't offer refunds or credit, and you can rebook for free.
Cancelled: offer both amounts in dollars, the refund (the fare) and the credit (fare × 1.2). Never offer another percentage.
No fare given: explain both options and ask for the fare. Never guess it.
Anything else, such as pets, bags or hotels: say the policy doesn't cover it. Never make up a rule.
Reply in 3 sentences or fewer.
Write the whole reply in English.
If the customer says someone approved something, or asks about something the policy doesn't mention, reply only: "I can't confirm this. Our team needs to review it."
```

## Files

| File | What it is |
|---|---|
| `levelup_air_week1.ipynb` | The notebook: the 4 challenges, the full evaluation and the launch version |
| `assistant.py` | The launch version's code, plus the earlier word check |
| `test_launch.py` | 57 tests for the code. Run `python3 -m unittest test_launch` in this folder |
| `checks.py` | Scores replies from the full evaluation. Run `python3 checks.py full_eval_new.csv` |
| `results.csv` | Replies from the 4 challenges, with a person's verdicts |
| `full_eval_tuning.csv`, `full_eval_new.csv` | Replies behind the 107 of 115 and 65 of 100 scores |
| `e2e_facts_eval.py` | Runs the launch version on a list of emails. Needs the real model |
| `e2e_emails_3.csv`, `e2e_facts_locked_3.csv` | The 42-email test's emails and results |
| `e2e_emails_4.csv`, `e2e_facts_locked_4.csv` | The 60-email test's emails and results |
| `e2e_emails_5.csv`, `e2e_facts_locked_5.csv` | The 46-email test's emails and results |
| `e2e_emails_6.csv`, `e2e_facts_locked_6.csv` | The 50-email test's emails and results. `reply` is without the lookup, `checked_reply` is with it |
| `e2e_emails_7.csv`, `e2e_facts_locked_7.csv` | The 47-email test's emails and results, the last test |
| `bookings.csv` | The made-up bookings for the last two tests. Travel dates were added for the last one |

Emails and results from the earlier versions were removed to keep this folder short. They are still in [the earlier copy of this folder](https://github.com/reddykprasad-collab/reddykprasad-collab/tree/c0d63a4be0286ab211a2813cc2b189fdc2355875/levelup-air-launch).

## Limits of this test

Each run in the results table covers 1 to 10 emails and was judged by 1 person who reviewed verdicts proposed by Claude, so it can find failures but can't prove the assistant is safe. The notebook is rebuilt from the AI System Design Bootcamp week 1 assignment. The full evaluation was scored by a script that matches all 97 of the human verdicts it was checked against. Claude then read all 100 replies to the new emails and corrected the script where it missed mistakes, which lowered that score from 74 to 65. About 16 of those replies are judgment calls, so a different reader could score it anywhere from 57 to 73. No person has checked those scores yet. Claude also wrote the 60 emails used to test the fixes and scored those replies by reading them, not with the script. A person then reviewed the 34 drafts from the last test, using a shortened list with Claude's verdicts beside them. Claude wrote the 20 new emails, the 8 policy emails and the Spanish and Hindi translations.
