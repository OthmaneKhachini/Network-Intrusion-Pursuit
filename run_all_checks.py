"""
run_all_checks.py - runs EVERY automatic check of the project in one command.

    python run_all_checks.py          # logic + GUI tests + quick stress test + quick experiments (about 4 minutes)
    python run_all_checks.py --fast   # logic + GUI tests only (about 30 seconds)

At the end you get a PASS / FAIL table. Everything must say PASS.
"""
import subprocess
import sys
import time

FAST = "--fast" in sys.argv


def run(title, args):
    print(f"\n=== {title} ===", flush=True)
    t0 = time.time()
    result = subprocess.run([sys.executable] + args)
    ok = result.returncode == 0
    return title, ok, time.time() - t0


def pygame_ok():
    try:
        import pygame  # noqa: F401
        return True
    except ImportError:
        print("\n=== GUI tests ===\npygame is not installed. Run:  pip install pygame")
        return False


results = [run("Logic tests (test_project.py, 45 tests)", ["test_project.py"])]
if pygame_ok():
    results.append(run("GUI tests (test_gui.py, 22 tests)", ["test_gui.py"]))
else:
    results.append(("GUI tests (test_gui.py, 22 tests)", False, 0.0))
if not FAST:
    results.append(run("Stress test (stress_test.py --quick)", ["stress_test.py", "--quick"]))
    results.append(run("Quick experiments (experiments.py --quick)", ["experiments.py", "--quick"]))

print("\n" + "=" * 60)
for title, ok, secs in results:
    print(f"{'PASS' if ok else 'FAIL'}  {title}   ({secs:.0f}s)")
print("=" * 60)
if all(ok for _, ok, _ in results):
    print("ALL CHECKS PASSED. Now test the executable by hand (see TESTING.md, part I).")
    sys.exit(0)
print("SOME CHECKS FAILED - scroll up to see which test and why.")
sys.exit(1)
