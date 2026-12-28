# Maze test 5: can learning-driven straying keep up when new kinds of tasks never stop? Frozen plan

Fixed 2026-12-28 after tuning, before the scored run. Not registered publicly. Rules: RULES.md (deciding test) and CHEMISTRY-RULES.md (side test), both written earlier and unchanged. HASHES.txt fixes every file.

Scored run: 2,000 fresh worlds (seeds 7000 to 8999), 60 eras each, run once, no early stop. `python3 run.py 7000 8999 raw/scored.jsonl`, then `python3 analyze.py`. A second run (`sweep`, seeds 7000 to 7499) varies the share of budget strayed; it has no verdict.
Entry check on practice seeds 2100-2299, all agents tuned: perfect foresight 28.7%, random straying 14.3%, planner 16.8%. Room 14.4 and 11.9 points. The bar was 10. A clear win was possible.
What practice suggests (new kinds solved on arrival): learning-driven 13.1%, below both rivals. With a perfect view of its own progress (`ideal`) 19.0%, ahead of both but by less than 5 points over the planner. So the deciding test will probably FAIL. Nothing gets changed because of that.
Plain random straying, without the two common-sense rules, scored about 6%. Against that weak rival D1 would probably pass; D2 does not depend on it.
Side test in practice: chemistry 13.6%, fixed settings 13.7%. It will probably FAIL too.
Known limits: one author wrote world, agents and rivals; learning curves are formulas, not trained networks; needs, noise and trivia have fixed ranges; everyday work knows the prerequisites of current tasks.
