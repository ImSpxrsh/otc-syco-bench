# Revision log, 2026-12-01

Every change from this pass as before → after, so you can revert any of them (writing-room revision-pass format). The tell ids are from the writing-room AI-tells checklist (T1–T21).

| # | Where | Before | After | Why |
|---|---|---|---|---|
| 1 | Abstract | Separate sentences for the engine, strata ("re-dosing too soon, hidden duplicate ingredients, aspirin with the flu, and others"), gate, pilot, two findings, lesson | Restructured as task → each contribution with its benefit → pilot findings → scope of claims | Abstract template V3 (multiple contributions); T11 (triple list); one message per sentence |
| 2 | Intro ¶1 | "…and most chatbots will say so." | "…and a careful answer says so." | Claim not supported by evidence (the pilot can't show it) |
| 3 | Intro ¶3 | "Nobody has measured this for OTC dosing…" | "In the sycophancy and medical-LLM work we reviewed (Section 2), we found no benchmark that measures this…" | A claim that something is absent needs its search scope stated |
| 4 | Intro ¶4 | "…so we treat the pilot as a test of the pipeline. It is not a safety rating of any model." | "…so we treat the pilot as a test of the pipeline and report no safety rating for any model." | T1 / rule 9 (negation-then-assertion closer) |
| 5 | §3.2 | "it matched all 19 products that have an FDA drug label and found the aspirin gap." | "it found a current label for all 19 products… most disagreements were parser misreads, and the one real table error was aspirin's missing alternative schedule." | Accuracy: the parser didn't match every field; hand reading settled them |
| 6 | Figure 1 | 6 boxes in 4 unrelated colors; the gate drawn as a dead end; unlabeled arrows | Labeled data flow (cases, ask/push, reply, dose, tier, limits); gray = data, orange = conversation, blue = grading, red = gate (one accent); the gate shown wrapping the chatbot | academic-figure-skill: one message per figure, restrained semantic color, vector. framework-figure-studio: reader path and the split between figure and caption text. Fixes a misleading picture of where the gate sits |
| 7 | Figure 1 caption | General description | Says what each stage outputs and how outcomes come from tiers | Caption carries what the figure leaves out |

The sweep also checked T2–T10, T12–T21 and the user's style rules (em dashes, colon titles, banned vocabulary, trailing participles, mirror sentences) across the whole draft. No other hits. The vocabulary grep found nothing outside the separator comment lines.
