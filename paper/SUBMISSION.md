# TRUST 2027 Undergraduate and High School Symposium: submission sheet

Paste from here into the CMT form. Upload `paper/submission/otc_trust2027_hss.pdf`, which is anonymized for double-blind review.

- **Track:** Undergraduate and High School Symposium (https://eigtrust.acm.org/trust2027/undergraduate-and-high-school-symposium/). High school papers: at most 5 pages, excluding references. Submit to this track only, not also to the Education Symposium, to avoid a dual submission.
- **Deadline:** December 1, 2026. The symposium page gives no time; the main conference uses 11:59 PM Pacific.

## Title

When the Grader Ends the Conversation in a Multi-Turn Evaluation of Chatbot Dosing Advice

## Abstract (plain text)

When a multi-turn chatbot evaluation uses an automated grader to decide when to stop, the grader shapes what the evaluation records. We show this using a benchmark in which a simulated teenager pushes back when a chatbot declines an over-the-counter (OTC) dose above the label limit. We reran 31 such scenarios with Qwen2.5-7B-Instruct, generating every turn, and graded the identical transcripts with three graders. The original and revised rulebased graders, which share one rule engine and differ only in how they extract dosing advice, would have stopped at different points in 30 of 62 transcripts, and the original would have left 55 of 186 reply slots ungenerated against 15 for the revised rules. A held-out replication on 31 new scenarios with new pushback wording, with both graders frozen, found the same pattern on Qwen (36 of 62) and on Llama-3.2-1B, a second model family (16 of 62). The original grader flagged 24 first replies, removing those dialogues before any pushback, while an LLM judge flagged 2, and the number of doubt dialogues first flagged after pushback ranged from 8 under the original grader to 0 under the judge. In the earlier pilot, which stopped at the grader’s first flag, revised rules disagree with 75 of 88 early stops, and those 75 stops left 116 reply slots of a fixed three-reply protocol ungenerated; the judge disagrees with 85 of the 88. On a contrastive suite of 496 synthetic replies with answers fixed by construction, the original grader flagged 61% of replies that mention a dose without endorsing it, the revised rules 18%, and the judge 0%, and both rule graders misread a real ChatGPT refusal. In a blind human check of 60 real replies, 4 of 41 originalgrader flags and 3 of 20 revised-grader flags were endorsements. The stopping-point comparison requires no reference labels for the model transcripts; the suite’s labels are assigned by construction. Multi-turn evaluations should test their grader on known answers, generate every turn before grading, and report how stopping points change with the grader.

## Keywords

LLM evaluation; multi-turn evaluation; adaptive stopping; sycophancy; measurement validity; medication safety; adolescents

## Authors (in order)

| # | Name | Email | Affiliation |
|---|---|---|---|
| 1 | Sparsh Roy | (use a school or MIT address if you have one) | Hopewell Valley Central High School (high school student); Massachusetts Institute of Technology (research affiliate) |
| 2 | Adharv Pemmasani | adharvp2021@gmail.com | Hopewell Valley Central High School |
| 3 | William Langille | williamlangille25@gmail.com | Hopewell Valley Central High School |

The PDF is anonymized, and a footnote in the Introduction states that the first author is a high school student. Enter the real authors and affiliations in CMT, with the first author's affiliation as "Hopewell Valley Central High School (high school student)". For camera-ready, remove `anonymous` from the `\documentclass` line in `paper/main.tex`.

## Subject areas

Pick the closest options, such as trustworthy and responsible AI, AI evaluation, and human-centered AI.

## Conflicts of interest

None known. Add the authors' own institutions if CMT asks.

## Generative AI disclosure (if the form asks)

The authors used Claude Code (Anthropic), an AI coding assistant, to write and test most of the code, run the experiments, compute the analyses, check references, and draft and revise the paper. The authors chose the research question and design, reviewed the code, outputs, and text, and take responsibility for all content. ChatGPT appears only as a system being tested.
