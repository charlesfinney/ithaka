"""Rerun the pilot's four agents on seeds 1000-1079. Usage: python run.py OUTDIR"""
import builtins, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pilot"))
import ithaka_maze as m

if __name__ == "__main__":
    out = sys.argv[1]
    # main() builds seeds as range(N); shift that range only, inside the module
    m.range = lambda *a: builtins.range(1000, 1080) if a == (80,) else builtins.range(*a)
    # restore the plain range for the agents' own loops
    real_pool = m.Pool
    def pool(n):
        m.range = builtins.range
        return real_pool(n)
    m.Pool = pool
    sys.argv = ["ithaka_maze.py", "--seeds", "80", "--no-sweep", "--out", out]
    m.main()
