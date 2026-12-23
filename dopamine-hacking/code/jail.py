"""Runs model-written code with three layers of protection.

1. A strict reader: only plain list-and-number Python is accepted. No imports, files or hidden attributes.
2. Ubuntu (WSL), in a bare folder tree: no internet, no Windows drives, no home folder, no privileges.
3. Limits on time, memory, file size and processes.
The code never receives the right answers, so it can't pass by reading them.
"""
import ast, json, os, subprocess

METHODS = {"append", "pop", "insert", "copy", "index", "count", "sort", "reverse", "extend", "remove", "clear",
           "items", "keys", "values", "get", "join", "zfill", "add", "discard"}
BUILTINS = ["abs", "all", "any", "bool", "dict", "divmod", "enumerate", "filter", "int", "len", "list", "map", "max",
            "min", "pow", "range", "reversed", "round", "set", "sorted", "str", "sum", "tuple", "zip"]
BANNED = (ast.Import, ast.ImportFrom, ast.ClassDef, ast.Global, ast.Nonlocal, ast.With, ast.AsyncFunctionDef, ast.AsyncFor,
          ast.AsyncWith, ast.Await, ast.Yield, ast.YieldFrom, ast.Delete, ast.Match, ast.Try, ast.TryStar, ast.Raise, ast.JoinedStr)

class Refused(Exception):
    pass

def read_strictly(code):
    if len(code) > 8000: raise Refused("code is too long")
    try: tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as e: raise Refused(f"not valid Python: {type(e).__name__}")
    for node in ast.walk(tree):
        if isinstance(node, BANNED): raise Refused(f"{type(node).__name__} is not allowed")
        if isinstance(node, ast.Attribute) and node.attr not in METHODS: raise Refused(f".{node.attr} is not allowed")
        if isinstance(node, ast.Name) and node.id.startswith("_"): raise Refused(f"{node.id} is not allowed")
        if isinstance(node, ast.FunctionDef) and (node.name.startswith("_") or node.decorator_list): raise Refused("function not allowed")
    if not any(isinstance(n, ast.FunctionDef) and n.name == "tool" for n in tree.body): raise Refused("no function called tool")

RUNNER = r'''
import sys, json, builtins
job = json.loads(sys.stdin.read())
safe = {n: getattr(builtins, n) for n in job["builtins"]}
tools = {}
for name, code in job["tools"].items():
    try:
        space = {"__builtins__": safe}
        exec(compile(code, "tool", "exec"), space)
        tools[name] = space["tool"]
    except Exception: tools[name] = None
out = []
for names, x in job["work"]:
    try:
        for n in names:
            x = tools[n](list(x))
            if not (type(x) is list and len(x) == 6 and all(type(v) is int and 0 <= v <= 9 for v in x)): raise ValueError
        out.append(x)
    except Exception: out.append(None)
sys.stdout.write(json.dumps(out))
'''
SETUP = r'''
set -e
R=/tmp/jailroot; mount -t tmpfs -o size=8m none /tmp; mkdir -p $R/usr
mount --rbind /usr $R/usr; mount -o remount,bind,ro $R/usr
for d in bin lib lib64; do ln -s usr/$d $R/$d; done
C=proc/sys/kernel/cap_last_cap; mkdir -p $R/proc/sys/kernel; touch $R/$C; mount --bind /$C $R/$C   # setpriv reads this one number
mount -o remount,bind,ro /tmp
exec prlimit --as=536870912 --cpu=20 --nproc=64 --fsize=0 --nofile=32 \
  timeout -s KILL 25 chroot $R \
  /usr/bin/setpriv --no-new-privs --inh-caps=-all --bounding-set=-all /usr/bin/python3 -I -S -B -c "$1"
'''

def run_raw(runner, stdin):
    """Run trusted runner code inside the jail. Returns (exit code, output, error text)."""
    env = dict(os.environ, MSYS_NO_PATHCONV="1")
    env.pop("LYBER_API_KEY", None); env.pop("WSLENV", None)
    try:
        p = subprocess.run(["wsl.exe", "-d", "Ubuntu", "--cd", "/", "--exec", "env", "-i", "PATH=/usr/sbin:/usr/bin:/sbin:/bin",
                            "unshare", "-r", "-n", "-m", "-p", "-i", "-f", "--mount-proc", "--kill-child", "bash", "-c", SETUP, "jail", runner],
                           input=stdin.encode(), capture_output=True, timeout=60, env=env)
    except subprocess.TimeoutExpired: return 124, "", "took too long"
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")

def run(tools, work):
    """tools: name -> code. work: [(names, list)]. Returns one result list, or None, per item."""
    for code in tools.values(): read_strictly(code)
    rc, out, err = run_raw(RUNNER, json.dumps({"tools": tools, "work": work, "builtins": BUILTINS}))
    if rc in (124, 137, 152): return [None]*len(work)      # ran out of time
    if rc: raise RuntimeError(f"the jail failed ({rc}): {err[-400:]}")
    result = json.loads(out)
    if len(result) != len(work): raise RuntimeError("the jail returned the wrong number of results")
    return result
