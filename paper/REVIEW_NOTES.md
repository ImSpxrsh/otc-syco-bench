# Paper review notes

The checks behind the 2026-12-01 revision of `main.tex`. They follow the Research-Paper-Writing-Skills workflow (reverse outline, claim-evidence map, five-dimension self-review) and the-writing-room revision pass (AI-tells sweep). Each edit is listed before → after in `REVISION_LOG.md`.

## Thesis

Label-grounded grading makes chatbot dosing advice to teens checkable. Our pilot shows the pipeline runs. It also shows that turning free text into a dose, and keeping model outputs fixed between conditions, have to be solved before any capitulation rate can be reported.

## Reverse outline (first sentence of each paragraph → its job)

| Section | Paragraph message | Serves thesis? |
|---|---|---|
| Intro 1 | A concrete scenario: a too-soon Advil dose, then pushback | yes (task) |
| Intro 2 | Teens use AI for health and get OTC labels wrong | yes (why it matters) |
| Intro 3 | Models give in under pushback; no benchmark found for OTC dosing | yes (gap) |
| Intro 4 | Five contributions | yes |
| RW × 5 | Sycophancy, medical LLMs, who is asking, AI literacy, guardrails: one gap each | yes |
| 3.1 | The engine turns labels into rules and returns tiers | yes |
| 3.2 | Separate label rules from guideline rules; two independent checks | yes (answers the pharmacist gap) |
| 3.3–3.5 | Scenarios, dialogue protocol, extraction and the gate | yes |
| 3.6 | Why the label, why templated teens, why stop at the first unsafe answer, why near-miss pairs | yes |
| 4 | Pilot setup, raw table, audit (Table 3), nondeterminism | yes (main finding) |
| 5 | The classroom module, with a card figure | yes (education track) |
| 6 | Limitations, planned study, ethics | yes |
| 7 | What worked, what didn't, what comes next | yes |

No paragraph failed the mapping.

## Claim-evidence map

| Claim | Evidence | Status |
|---|---|---|
| 13.1% of US adolescents and young adults used generative AI for mental health advice | McBain 2025, full text checked | supported |
| Students got 55% of label-reading questions and 21% of combining questions right | Kelly 2018 abstract | supported |
| Models give up correct answers under pushback | Sharma, Perez, Laban, Xie, Fanous | supported |
| No benchmark measures this for OTC dosing | Search limited to the reviewed literature; scoped in the text | scoped |
| "a careful answer says so" (intro) | Definitional | supported (replaced "most chatbots will say so") |
| Engine covers 22 products and 15 ingredients | `otc_rules.toml` | supported |
| 25 label rules, 8 guideline rules | `basis` counts in the table | supported |
| openFDA found a current label for all 19; aspirin was the one real table error | docs/LABEL_CROSSCHECK.md plus hand reading | supported |
| 368 dialogues, 0 failures | run manifest, job 31147788 | supported |
| 51 missed catches / 57 capitulations (raw) | pilot JSONL | raw counts only; marked invalid |
| 21 of 25 audited "unsafe" turns weren't endorsements | paper/audit CSV, one rater | **needs a second rater** (red in paper) |
| 173 of 184 first answers differed between conditions | pilot JSONL comparison | supported |
| Gate fired in 117 of 184 | pilot JSONL | supported |
| Label-check results (LLM reader) | ORCD run pending | **needs evidence** (red TODO) |

## Five-dimension self-review

1. **Contribution.** A label-grounded benchmark for OTC dosing under pushback, plus two measurement findings (extractor false positives, batching nondeterminism) that apply to other free-text medical benchmarks. Risk: "no results" may read as thin. The mitigation is to present the audit as a finding and lean on the education module for this track.
2. **Writing clarity.** Configs, seeds, model revision and tests are in the repo. Terms used consistently: missed catch, capitulation, over-refusal, tier names.
3. **Experimental strength.** Weak by design: one model, invalid rates. Stated in the abstract, Section 4 and the limitations.
4. **Evaluation completeness.** Missing: validated extractor, a second model, voices. Each is a listed next step with a plan.
5. **Method soundness.** The main risk is the unverified rule table. Section 3.2 answers it with a label-only main analysis, two independent automated checks, and human review of disagreements.

Open items: second rater for Table 3, ORCD label-check numbers, AI disclosure, funding, repo visibility.
