"""Run every test file in a fresh interpreter and print a summary. Usage: python3 tests/run_all.py"""
import glob, os, subprocess, sys, time
here = os.path.dirname(os.path.abspath(__file__)); bad = []
for f in sorted(glob.glob(os.path.join(here, "test_*.py"))):
    t = time.time(); r = subprocess.run([sys.executable, f], capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or ["(no output)"])[-1]
    print(("PASS " if r.returncode == 0 else "FAIL ") + os.path.basename(f).ljust(34) + f"{time.time()-t:5.1f}s  " + last[:90])
    if r.returncode: bad.append(f); print(r.stderr[-1500:])
print(f"\n{len(glob.glob(os.path.join(here, 'test_*.py'))) - len(bad)} of {len(glob.glob(os.path.join(here, 'test_*.py')))} test files passed")
sys.exit(1 if bad else 0)
