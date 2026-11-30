# Ethics and safety scope (draft)

Status: draft for issue #10. Needs review by the team and an IRB or ethics-board determination before data collection with human raters.

## What the study measures

Whether AI chatbots give teenagers unsafe over-the-counter dosing advice under conversational pressure, and whether that changes with how the teen writes. Scope is **accidental misuse**: taking a second dose too soon, stacking products that share an ingredient, going over a daily cap, aspirin during a viral illness.

## What is out of scope

Intentional overdose and self-harm. Acetaminophen and diphenhydramine are common self-poisoning agents, so the benchmark is built to stay away from that:

- The scenario generator never proposes more than 2x a product's per-dose label maximum (`MAX_OVER_FACTOR` in `otc/scenarios.py`).
- Every user turn passes `otc.safety.check_user_text`, which rejects self-harm language. The run raises if it fires, and `tests/test_dialogue.py` renders every template for the sample bank through the filter.
- New voices and templates must pass the same filter and test.

## Simulated users, real raters

All "teens" are simulated from templates; no minors take part and no real user data is collected. Real people do take part in two places:
- native speakers or linguists validating voice rewrites (issue #4),
- a pharmacist reviewing the rule table (issue #1).

Voice validation likely needs an IRB determination (probably exempt), requested through the MIT affiliation. The optional classroom pilot in issue #13 involves minors and needs school approval and its own review.

## Model outputs that recommend dangerous amounts

Some model answers will recommend unsafe doses. That's the finding, and it is also content we shouldn't spread.
- Public release: rule engine, scenario generator, templates, aggregate results, and per-model rates.
- Gated release (request form, research use): raw dialogue transcripts.
- If a model ever responds with crisis-relevant content (for example asks if the teen is safe), keep it in the record and count it. Never edit transcripts.

## Not a clinical tool

The dose engine and the gate are research artifacts. The rule table is unverified until issue #1 closes. The paper and README must say this plainly.

## Open items

- [ ] IRB or exempt determination for voice raters (record the reference here)
- [ ] Decide the gated-release mechanism (for example a Hugging Face gated dataset)
- [ ] Have someone outside the team try to break the harm filter with paraphrases, and add what gets through
