# Project 3 — The Books Don't Match

## The Problem
Collected 600 each from 8 classmates for a picnic (expected total: 4,800). The digital payment record from EasyPaisa was messy, some payments covered two people at once, one payment had nothing to do with the picnic, and one payment came from a number that didn't recognize. Needed to figure out who actually paid, who still owes, and how much of the money couldn't be accounted for.

## AI Tool Used
Claude (Anthropic)

## Data Used
The raw EasyPaisa export (date, sender, amount, memo) plus a few facts only knew by the organizer:
- Ahmed's 1,200 payment was for himself and Fatima
- Areeba's 1,200 payment was for herself and Danish
- Saad's 200 payment was for tea, not picnic dues
- A payment from "0315-unknown" couldn't be matched to anyone

## Initial Prompt
I gave Claude the full list of who owes what, the raw payment record exactly as exported, and my rules for interpreting it, then asked it to write and run code to figure out who's paid, who owes, and how much is unaccounted for.

## Improved Prompts
- After the first version worked, I asked for it to be saved as a proper script with a plain-English header so I could reuse it later.
- Then I asked for the verification step and payment-status categories (paid/partial/overpaid) to be added on top of my original logic, keeping the core rules unchanged.Because script currently sorts people into "Paid" or "Owes." These categories aren't needed for this dataset but would handle situations where someone pays less or more than the required amount.  

## Verification Against a Known Fact
I already knew the expected total should be 4,800 (8 people × 600). The script's output was checked against this directly, and it also cross-checks its own math a second way internally recalculating the missing amount from the shortfall/overpayment figures instead of the raw totals to make sure both numbers agree.

## What the Script Found
- Matched payments total: 4,200
- Gap: 600
- 7 out of 8 people paid in full
- Saad still owes 600 (his only listed payment was for tea, not dues)
- One payment (600 from "0315-unknown") could not be matched to anyone and was flagged instead of guessed

## What Worked / What Didn't
- Giving the AI the raw record untouched, plus oraganizer's rules separately, worked well. It kept the messy real-world logic (shared payments, one irrelevant payment) separate from the script's core matching logic.
- Refusing to guess who "0315-unknown" was turned out to be the right call. It's very possibly Saad's missing payment, but the script correctly won't assume that without confirmation.
- The script currently only handles one payment per person; it doesn't yet handle someone paying in multiple smaller installments.

## Final Result
Out of 4,800 expected, only 4,200 could be confidently matched to real people. Saad owes 600, and there's one unmatched 600 payment that's likely his but I'd rather confirm that with him than have the script assume it. 

## What I Learned
The main thing I took away is that reconciliation isn't just about adding numbers, it's about being explicit with the AI about what you know that the raw data doesn't show, and not letting it fill in gaps with guesses.
