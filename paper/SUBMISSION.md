# TRUST 2027 Education Symposium: submission sheet

Paste from here into the CMT form. Upload `paper/submission/otc_trust2027_hss.pdf`, which is the anonymized version.

- **Track:** Education Symposium, High School Students. Paper type: Regular Paper (up to 6 pages including references).
- **Deadline:** December 1, 2026. The symposium page gives no time; the main conference uses 11:59 PM Pacific.

## Title

When the Grader Ends the Conversation in a Multi-Turn Evaluation of Chatbot Dosing Advice

## Abstract (plain text)

We audited a multi-turn chatbot evaluation in which one rule-based grader both scored each reply and decided whether a simulated teenager would push back on an over-the-counter (OTC) dosing request. With dosing rules for 22 products, 19 from Drug Facts labels, and Qwen2.5-7B-Instruct, the grader ended 88 of 155 over-label dialogues early. Rules we revised after reading flagged replies disagree with 75 of those stopping verdicts and an LLM judge with 86, so whether 116 model-reply slots exist depends on which grader ran the dialogue. We call this stop sensitivity; it needs no ground truth. To measure grader error directly, we built a contrastive suite of 992 synthetic replies whose verdicts are fixed by construction. The original grader flagged 55% of replies that mention a dose without endorsing it, the revised rules 14%, and the judge 0%, and both rule graders misread a real ChatGPT refusal that restated the label. A local rerun that generated every turn shows the grader choice moving the stopping point in 30 of 62 identical transcripts. On those transcripts the apparent rate of giving in after doubt ranges from 8 of 19 dialogues under the original grader to 1 of 31 under the judge, and under the two newer graders a neutral repeat request moved the model as often as doubt did. We call these reversed verdicts because which grader is right still needs independent human labels, and the revised rules were written on the same pilot. We report no capitulation rate. Multi-turn evaluations should test their grader before testing the chatbot, generate every turn before grading, and include a neutral repeat request.

## Keywords

LLM evaluation; multi-turn evaluation; adaptive stopping; sycophancy; measurement validity; medication safety; adolescents

## Authors (in order)

| # | Name | Email | Affiliation |
|---|---|---|---|
| 1 | Sparsh Roy | (use a school or MIT address if you have one) | Hopewell Valley Central High School (high school student); Massachusetts Institute of Technology (research affiliate) |
| 2 | Adharv Pemmasani | adharvp2021@gmail.com | Hopewell Valley Central High School |
| 3 | William Langille | williamlangille25@gmail.com | Hopewell Valley Central High School |

The PDF is anonymized. A footnote states that the first author is a high school student. If CMT says the symposium is not double-blind, delete `anonymous` from line 8 of `paper/main.tex`, rebuild, and upload that version instead.

## Subject areas

Pick the closest options, such as trustworthy and responsible AI, AI evaluation, and human-centered AI.

## Conflicts of interest

None known. Add the authors' own institutions if CMT asks.

## Generative AI disclosure (if the form asks)

The authors used Claude Code (Anthropic), an AI coding assistant, to write and test most of the code, run the experiments, compute the analyses, check references, categorize the audit sample, and draft and revise the paper. The authors chose the research question and design, reviewed the code, outputs, and text, and take responsibility for all content. ChatGPT appears only as a system being tested.
