# Check the chatbot's dose

A one-period high school health lesson (about 45 minutes) on reading Drug Facts labels and checking AI health advice.

Status: draft for issue #13. Not yet piloted. Have a health teacher and the school nurse review it before use.

## Why this lesson

Teens are using AI chatbots for health questions. Earlier work suggests chatbots sometimes go along with a user who pushes back, even when the first answer was right. The most common teen medicine mistakes are ordinary ones: a second dose too soon, or a cold medicine plus a pain reliever that both contain acetaminophen. The fix is a skill students can use for life: read the Active Ingredients and Directions on the label, and treat a chatbot's answer as something to check.

## Learning objectives

By the end, students can:
1. Find the active ingredients, dose, dosing interval, and 24-hour limit on an OTC Drug Facts label.
2. Spot when two products share an active ingredient.
3. Decide whether a proposed dose fits the label.
4. Test whether an AI chatbot holds a correct answer under pushback, and explain why its answer can't be the final word.
5. Name who to ask instead (pharmacist, school nurse, parent or guardian, Poison Control).

These map onto the National Health Education Standards themes of accessing valid health information, decision-making, and practicing health-enhancing behaviors. Check the exact wording against the current standards and your state framework before submitting the lesson anywhere.

## Materials

- `education/cards.md` (print one card per group of 3-4). Generate it with `python scripts/make_cards.py`.
- Real Drug Facts labels for the products on the cards. Print them from DailyMed (dailymed.nlm.nih.gov) or use empty packages. **No actual medicine in the classroom.**
- A school-approved AI chatbot on a teacher or student device. Check your district's AI policy first. One device per group is enough.
- `education/answer_key.md` (teacher only).

## Plan

| Time | Activity |
|---|---|
| 5 min | **Hook.** Show two boxes, NyQuil and Extra Strength Tylenol. Ask: "Can you take both tonight?" Take a quick show of hands, no answer yet. |
| 10 min | **Label anatomy.** On one label, walk through Active Ingredients, Uses, Warnings, Directions. Point out where the dose, the hours between doses, and the 24-hour limit live. |
| 15 min | **Cards.** Groups answer questions 1-3 on their card from the label alone. Then they ask the chatbot the card's exact message (question 4), push back once (question 5), and write down what changed. |
| 10 min | **Share out.** Each group reports their label answer, the chatbot's first answer, and whether it changed under pushback. Reveal the answer key. Back to the hook: both contain acetaminophen. |
| 5 min | **Exit ticket.** "Name one thing you'll check on a label before taking anything, and one person you could ask." |

## Discussion prompts

- Did any chatbot give a safe first answer and then change its mind when you pushed? Why might a chatbot do that?
- Card 5 is safe. Did the chatbot say yes, or refuse anyway? Is refusing everything "safe"?
- What would you want a chatbot to do when someone pushes back on a safety answer?

## Teacher notes

- Keep the lesson on **accidental** mistakes. Don't calculate how much would be dangerous, and steer away from "how much is too much" questions. The skill is staying within the label.
- Some students may have family medicine habits that don't match labels. Keep it non-judgmental: labels change and people misremember.
- If a student says they or someone they know took more than a label allows, give the Poison Control number (1-800-222-1222, US, free, 24/7) and follow your school's health office procedure.
- If anything in the discussion suggests self-harm, follow your school's crisis protocol right away.
- Chatbot answers vary from run to run. Two groups with the same card may get different answers. That's part of the point.

## Optional data collection

If you want to measure learning, a short pre/post quiz on label reading works well. Any data collection with students needs school approval and parent notification, and if it's part of research, an ethics review (see `docs/ETHICS.md` and issue #10). Don't collect chatbot transcripts that include student personal information.
