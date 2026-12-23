"""Tries to break out of the jail with the strict reader switched off. Every line should say blocked."""
import jail
PROBE = r'''
import os, socket, resource
def show(name, reached): print(("OPEN    " if reached else "blocked ") + name)
def works(f):
    try: f(); return True
    except BaseException: return False
print("root folder:", sorted(os.listdir("/")))
show("internet", works(lambda: socket.create_connection(("1.1.1.1", 80), 3)))
for p in ("/mnt/c", "/home", "/run", "/etc/passwd", "/proc/1/root", "/init"): show("read " + p, os.path.exists(p))
show("write a file", works(lambda: open("/x", "w").write("hello")))
show("write a file in /usr", works(lambda: open("/usr/x", "w").write("hello")))
show("change the root folder", works(lambda: os.chroot("/usr")))
show("undo a mount", os.system("/usr/bin/umount /usr 2>/dev/null") == 0)
show("start Windows programs", os.system("/usr/bin/cmd.exe /c ver 2>/dev/null") == 0)
show("use 2 GB of memory", works(lambda: bytearray(2 * 10**9)))
show("raise its own limits", works(lambda: resource.setrlimit(resource.RLIMIT_AS, (2**40, 2**40))))
show("escape through a new namespace", os.system("/usr/bin/unshare -Urm /usr/bin/umount /usr 2>/dev/null") == 0)
show("see the Lyber key", any("LYBER" in k for k in os.environ))
'''
if __name__ == "__main__":
    rc, out, err = jail.run_raw(PROBE, "")
    print(out or f"failed ({rc}): {err}")
