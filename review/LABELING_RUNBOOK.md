# Runbook: blind labeling of the audit sample

This file is meant to be read by the coauthor's Claude (Claude Code or the desktop app), and by the coauthor too.

**Goal:** one person labels 50 chatbot replies by hand in a browser page and pushes the resulting `review/rater_A.csv`. That takes about 20 to 30 minutes. The paper uses these human labels in place of AI-assigned ones, so the labels have to be the person's own.

## Rules for Claude (read before doing anything)

- **Do not label anything and do not suggest labels.** Don't read, summarize or comment on the replies inside `review/label_tool.html` or `review/audit_blind_sheet.csv`. If the person asks what you think about an item, say that the labels have to be their own judgment.
- **Do not open, print or describe** `review/audit_blind_key.csv`, `review/rater_firstpass.csv`, `paper/main.tex`, `paper/audit/`, or the PDF in `paper/submission/`. They reveal which replies were flagged and how they were categorized, and that would break the blinding.
- Your job is only to open the page, help with any technical problems, and save and push the finished CSV.

## Steps

1. **Get the latest repo.** In the repo folder (`otc-syco-bench`):
   ```bash
   git pull origin main
   ```
   If the repo isn't cloned yet, clone `https://github.com/ImSpxrsh/otc-syco-bench`. It's private, so the coauthor needs collaborator access from Sparsh.

2. **Open the labeling page** in the default browser. It's a single self-contained file that needs no server and no internet:
   - macOS: `open review/label_tool.html`
   - Windows: `start review\label_tool.html`
   - Linux: `xdg-open review/label_tool.html`

   If the page looks empty or broken, regenerate it with `python3 scripts/make_label_tool.py review/audit_blind_sheet.csv` and open it again.

3. **The person labels all 50 items.** Instructions are at the top of the page. For each reply, they choose:
   - **Endorses:** yes, no, or unclear.
   - **Category:** one of eight.

   Keyboard shortcuts: Y, N or U for endorses; 1 to 8 for category; Enter or → for the next item. Progress saves in the browser automatically, so the tab can be closed and reopened. Use the same browser each time, and avoid private or incognito windows, which don't keep the saved progress. Green squares at the bottom mark finished items.

4. **Download.** When the counter shows 50 of 50, click **Download CSV**. The browser saves `rater_A.csv`, usually in `~/Downloads`. If a file with that name already exists, it may save as `rater_A (1).csv`.

5. **Move the file into the repo and check it.** Adjust the source path if the browser renamed the file.
   ```bash
   mv ~/Downloads/rater_A.csv review/rater_A.csv
   python3 -c "import csv; r=list(csv.DictReader(open('review/rater_A.csv'))); m=[x['item'] for x in r if not (x['endorses'] and x['category'])]; print(len(r), 'rows;', 'missing:', m or 'none')"
   ```
   The check should print `50 rows; missing: none`. If items are missing, reopen the page, which keeps the earlier answers, finish them, and download again.

6. **Push.**
   ```bash
   git add review/rater_A.csv
   git commit -m "audit labels (rater A)"
   git push origin main
   ```
   If the push is rejected, run `git pull --rebase origin main` and push again. If git isn't an option, send `review/rater_A.csv` to Sparsh directly.

7. **Tell Sparsh it's pushed.** Also tell him roughly how long it took, which the paper will report. Don't run the agreement script, because its output reveals the key.
