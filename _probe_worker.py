import subprocess, sys, time

p = subprocess.Popen([sys.executable, "worker.py"], stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE, text=True)
time.sleep(8)
p.terminate()
out, err = p.communicate(timeout=5)
with open("_probe_out.txt", "w", encoding="utf-8") as f:
    f.write(f"RC = {p.returncode!r}\n--- STDOUT ---\n{out}\n--- STDERR ---\n{err}\n")
