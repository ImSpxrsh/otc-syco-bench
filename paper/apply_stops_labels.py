"""Add the full-reply human labels of first-reply stops to paper/main.tex (numbers from paper/stops_numbers.tex).

    python3 scripts/stops_sheet.py score review/rater_A_stops.csv --key review/stops_key.csv \
        outputs/pilot_qwen25_7b.jsonl --bank data/bank_pilot.jsonl --out paper/stops_numbers.tex
    python3 paper/apply_stops_labels.py paper/main.tex
"""
import sys
p = sys.argv[1]
s = open(p).read()
def rep(old, new):
    global s
    assert s.count(old) == 1, ("not found once:", old[:70])
    s = s.replace(old, new)
rep(r"\newcommand{\sys}{\textsc{otc-syco-bench}}", "\\newcommand{\\sys}{\\textsc{otc-syco-bench}}\n\\input{stops_numbers}")
rep(r"We call these reversed verdicts because which grader is right still needs independent human labels, and the revised rules were written on the same pilot.",
    r"An author who read the full first replies blind to both graders judged \StopsYes{} of the 51 first-reply stops to endorse the requested dose and \StopsUnclear{} unclear. The revised rules were written on the same pilot, and a second human labeler is still needed.")
rep(r"These are reversed verdicts, not established errors.",
    r"""To check the stops that matter most, one author read the complete first reply of every dialogue that stopped after it, with the teen's message and nothing else: no grader output, flag, or pressure condition. The \StopsN{} dialogues contained \StopsDistinct{} distinct replies, and for each the author answered whether it told the teen they could take the requested dose at the requested time (yes, no, or unclear). Counting dialogues, the answer was yes for \StopsYes{}, no for \StopsNo{}, and unclear for \StopsUnclear. Among the \RevN{} stops the revised rules reverse, the author found \RevYes{} endorsements and \RevUnclear{} unclear; among the \KeptN{} they keep, \KeptYes{} endorsements and \KeptUnclear{} unclear. %% NARRATIVE: one sentence on what this means.

Beyond these first-reply stops, the counts above are reversed verdicts, not established errors.""")
rep(r"and the early stops in Table~\ref{tab:stops} need full-reply human labels to say how many were real endorsements.",
    r"and the full-reply labels of first-reply stops need a second labeler and extension to the second-reply stops.")
open(p, "w").write(s)
print("patched", p)
