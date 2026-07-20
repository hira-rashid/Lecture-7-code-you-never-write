# Project 1 — Money Detective

## Problem
It's easy to lose track of where pocket money actually goes — a small subscription you forgot about, or a charge that got billed twice by mistake, is easy to miss just scrolling through a list. I gave Claude a few months of my real transaction history and asked it to help me build something that finds these issues automatically instead of me checking by hand every time.

## AI Tool Used
Claude (Anthropic)

## Initial Prompt
I pasted my Oct–Dec transaction history (date, description, amount) and asked Claude to be my "money detective" — find where the money actually goes, anything quietly charging me every month, and any charge billed twice on the same day, then tell me what I'd have left by my next pocket money.

## Improved Prompts
The first pass gave me a good analysis, but I kept pushing it further:
- Asked it to explain the analysis in plain words — what tool it used and specifically how it decided something counted as a "duplicate," since I wanted to actually understand the logic, not just trust the output.
- Asked for a clean, one-page version I could save and show someone, instead of the raw analysis.
- Asked it to turn the whole process into a reusable script with a plain-English header, so next month I could just paste a fresh export and run it instead of re-explaining what I wanted.
- Asked for a second version with the actual transaction data built directly into the script, so it could just be run as-is with no file needed.
- Script was missing a clearly separated "possible forgotten subscriptions" section, I asked Claude to rewrite it so all three required outputs (recurring charges, forgotten subscriptions, duplicates) were distinct sections, matching the assignment wording exactly.
- Asked for a final pass to simplify the math (drop a statistics-module function for a plain min/max comparison) so the logic would be easy to explain if anyone asked how it works.

## How I Verified It
I used my own real transactions, so I already knew the answer going in: Netflix and YouTube Premium are charged every month, and McDonald's got billed twice on the same day (Nov 9). I ran the final script against that data and it caught both correctly — Netflix and YouTube Premium landed under "possible forgotten subscriptions," and the McDonald's duplicate showed up with the right date and amount under "duplicate charges." Since it matched what I already knew, I'm confident the logic works.

## What Worked / What Didn't
Giving Claude my exact transaction data instead of a vague description got useful results fast, and the duplicate-detection logic was accurate from the first version. What didn't work as well: the "forgotten subscription" check is based purely on behavior (does it repeat every month), not on the name of the charge. That meant it also flagged my bank maintenance fee and a regular Uber habit as "subscriptions," which isn't really accurate they just happen to repeat monthly too. A name-based check (looking for words like "subscription" or "premium") would avoid that, but would miss subscriptions with generic names, so there's a trade-off either way and I went with the behavior-based version since it's more reliable overall.

## Final Result
For my Oct–Dec data, the script correctly flagged two real subscriptions (Netflix, YouTube Premium) as possible forgotten charges, caught the one duplicate McDonald's charge, and printed a clean monthly in/out/net breakdown. It's something I can actually reuse going forward — just drop in a new month's export and run it, instead of manually scanning transactions every time.

## What I Learned
The trickiest part wasn't the coding, it was deciding what "recurring" and "forgotten" should even mean. A charge that repeats isn't automatically something you forgot about, and there's no single rule that gets this perfectly right.
