"""Raw data for check B of posthoc.py: the same code, seeds and settings, one line per run.
Usage: python coldstart.py OUTFILE"""
import json, sys
from multiprocessing import Pool
from gate_world import run

if __name__ == "__main__":
    jobs = [(maze, days, (a, s, dict(old=maze == "pilot", child=days, mire=1., income=1e9, cap=1e9)))
            for maze in ("pilot", "random") for days in (0, 30)
            for a in ("greedy", "egreedy", "planetes_off") for s in range(3000, 3200)]
    with Pool() as p, open(sys.argv[1], "w") as f:
        for (maze, days, _), r in zip(jobs, p.imap(run, [j[2] for j in jobs], chunksize=10)):
            f.write(json.dumps(dict(maze=maze, free_days=days, agent=r["agent"], seed=r["seed"], rec=r["rec"], total=r["total"])) + "\n")
