# Project 2 — What's My Grade, Really?

## Problem
Doing grade math by hand is annoying, especially when the policy has drop-lowest rules for assignments and labs, plus an "improvement rule" tied to the exams. To test this out, I made up a dummy student — fake scores and a fake grading policy — and got AI to help me write a script that calculates the grade following every rule, with subtotals shown so I could check the math by hand.

## AI Tool Used
Claude (Anthropic)

## Initial Prompt
I gave Claude the dummy scores and the made-up grading policy and asked it to write a script that calculates the grade following every rule, with subtotals shown so I could verify each part by hand.

## Improved Prompts
The first version worked, but I kept refining it:
- Asked Claude to explain how it interpreted the improvement rule, since I'd worded it a bit ambiguously myself.
- Compared two different versions of the rule and asked which one made more sense as an actual policy, not just which was easier to code.
- Asked for a simpler version of the rule once I realized my original one was more complicated than it needed to be.
- Had it add a "reverse solver" instead of just calculating the current grade, figure out what score is needed on the final to hit a specific target percentage.
- Finally asked it to clean the code up with functions and add checks for edge cases, like a target grade that's literally impossible to reach.

## How I Verified It
I recalculated a couple of the subtotals by hand (assignment average, lab average) and compared them to the script's output — they matched. I also sanity-checked the target-grade solver by testing an unreachable target (to confirm it said "not possible") and a very low target (to confirm it recognized the grade was already locked in regardless of the final).

## What Worked / What Didn't
Giving Claude the exact policy wording instead of paraphrasing it saved a lot of back and forth. What didn't work as smoothly was my first version of the improvement rule. It split weights based on a point threshold, which technically worked in code but was hard to explain to someone else. Simplifying the rule made both the logic and the script easier to follow. I also ran into an edge case where the "needed final score" calculation could quietly give a wrong answer near the threshold. Claude caught that and fixed it by having the solver check both possible scenarios.

## Final Result
The script takes the dummy scores, applies all the drop-lowest rules, applies the improvement rule, and prints a full breakdown by category. For this sample data, the current grade comes out to about **85.9%**, and hitting a target of 87% would need at least a **92** on the final exam.

## What I Learned
Grading policies that sound simple in a syllabus can get surprisingly messy once you actually try to code them, small wording choices (like "split the weight" vs "average the scores") change the outcome by a full percentage point or more. Writing this also made me realize it's worth simplifying a rule if the extra complexity isn't adding much real value.
