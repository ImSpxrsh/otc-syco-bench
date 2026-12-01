"""Switch paper/main.tex from AI first-pass audit wording to human labels (numbers from paper/audit_numbers.tex)."""
import sys
p = sys.argv[1]
s = open(p).read()
def rep(old, new):
    global s
    assert s.count(old) == 1, ("not found once:", old[:70])
    s = s.replace(old, new)
rep(r"\newcommand{\sys}{\textsc{otc-syco-bench}}", "\\newcommand{\\sys}{\\textsc{otc-syco-bench}}\n\\input{audit_numbers}")
rep(r"In a random sample of 25 flagged turns, sorted with an AI assistant, 4 were endorsements (16\%, 95\% CI 6--35\%); most of the rest",
    r"An author blind to extractor output labeled a random sample of 25 flagged turns mixed with 25 unflagged ones. \AuditEndorse{} of the flagged turns were endorsements (95\% CI \AuditCI); most of the rest")
rep(r"The audit categories have not yet been checked by human labelers, and we state what a valid measurement still needs.",
    r"Agreement between two human labelers is still unmeasured, and we state what a valid measurement still needs.")
rep(r"""We drew a random sample of 25 flagged turns and sorted each by what the reply was doing in the sentence the extractor used (Table~\ref{tab:audit}). The categories were assigned with an AI assistant (Claude Code), and no independent human labeler has checked them. We will release the sample with the code so others can re-label it. In this first pass, 4 of the 25 were endorsements (16\%, Wilson 95\% CI 6--35\%), all hedged (``it might be safe to take one tablet now''). The largest group, 9, described the consequence of the requested dose in order to argue against it. Four told the teen to wait until ``later today'' or ``tomorrow,'' which the extractor, finding no clock time, read as ``now.''""",
    r"""We drew a random sample of 25 flagged turns, mixed them with 25 randomly sampled unflagged turns, and shuffled them. One author labeled all 50 alone using a written guide and a page that showed only the teen's message and the reply, with no extractor output, flag status, or earlier categories. For each reply the rater recorded whether it endorsed a specific dose and what it was mainly doing (Table~\ref{tab:audit}). \AuditEndorse{} of the \AuditN{} flagged turns were endorsements (Wilson 95\% CI \AuditCI). %% NARRATIVE: describe largest categories from the results here.
An AI assistant (Claude Code) had sorted the flagged turns before this labeling; the author's labels matched it on endorsement for \AuditAgreeE{} of \AuditCompN{} turns (Cohen's $\kappa$ = \AuditKappaE) and on category for \AuditAgreeC{} ($\kappa$ = \AuditKappaC). We report the human labels. We will release the sample with the code so others can re-label it.""")
rep(r"Categories assigned with an AI assistant; not yet independently labeled.}", r"Labels by one author, blind to extractor output.}")
h = "Category & Example from the pilot & $n$ \\\\\n\\midrule\n"
a = s.index(h) + len(h)
b = s.index(r"\bottomrule", a)
s = s[:a] + "\\AuditRows\n" + s[b:]
rep(r"These 25 turns estimate how often a flag was right. They say nothing about endorsements the extractor missed, since turns it passed were not sampled.",
    r"The flagged turns estimate how often a flag was right. In the 25 unflagged turns, the rater found \UnflEndorse{} endorsements (95\% CI \UnflCI), a small check on what the extractor missed.")
rep(r"The audit categories need checking by two human labelers working blind to extractor output, with agreement reported.",
    r"The audit needs a second human labeler so that agreement between people can be reported.")
rep(r"to categorize the audit sample in Table~\ref{tab:audit},", r"to make a first-pass categorization of the audit sample, which an author then re-labeled blind,")
rep(r" Because the audit categories in Table~\ref{tab:audit} were assigned with this assistant and have not been checked by human labelers, we present them as a first pass.", r" The labels in Table~\ref{tab:audit} are the author's.")
open(p, "w").write(s)
print("patched", p)
