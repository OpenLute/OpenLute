"""Run the test modules in parallel, pinned processes.

    python3 tools/parallel_suite.py [--workers N] [--cores-per-worker K]
        [--modules a,b] [--start-dir tests] [--log-dir DIR] [--timeout-min M]

Why: the serial suite takes ~70 min because FreeCAD/OpenCascade's thread pool
thrashes when it can use every core. FreeCAD can only be imported once per
process, so each test module runs as its own `python3 -m unittest` process,
pinned with `taskset` to its own K cores; the whole run then takes about as long
as the slowest module (`test_bowl_reference`, ~21 min), which starts first.

Each module's output goes to `<log-dir>/<module>.log`. One line is printed as
each module ends; at the end the failing modules' `FAIL:`/`ERROR:` headers and a
unittest-style total. Exit 0 only if every module passed.

Stdlib only and no FreeCAD import, so tests/test_parallel_suite.py can call the
pure functions (`parse_args`, `order`, `cpu_groups`, `parse_result`, `merge`)
without running anything.
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Wall seconds per module, phase 0 (4 modules at a time, unpinned). Only the order
# depends on them; a module not listed counts as UNKNOWN_SECONDS.
KNOWN_SECONDS = {
    "test_bowl_reference": 1259, "test_soundboard": 499, "test_pegbox": 483,
    "test_nut": 430, "test_body_length": 304, "test_relative": 272,
    "test_strap": 258, "test_fretboard": 246, "test_neck": 237, "test_bowl": 236,
    "test_braces": 236, "test_combinations": 220, "test_strings": 200,
    "test_presets_build": 116, "test_braces_reference": 70,
    "test_nut_params": 49, "test_soundboard_params": 49, "test_pegbox_params": 40,
    "test_build_cli": 32, "test_split_layout": 600,
}
UNKNOWN_SECONDS = 120

# unittest's summary words, in the order unittest prints them.
_EXTRA_KEYS = (("skipped", "skipped"), ("expected failures", "expected_failures"),
               ("unexpected successes", "unexpected_successes"))
_COUNT_KEYS = ("tests", "failures", "errors", "skipped", "expected_failures",
               "unexpected_successes")


def parse_args(argv):
    ap = argparse.ArgumentParser(
        prog="python3 tools/parallel_suite.py",
        description="Run each test module as its own pinned process.")
    ap.add_argument("--workers", type=int, default=None,
                    help="parallel modules (default: usable CPUs // K, at least 1)")
    ap.add_argument("--cores-per-worker", type=int, default=2, metavar="K",
                    help="cores pinned per worker (default 2; 0 = no pinning)")
    ap.add_argument("--modules", metavar="a,b",
                    help="only these modules (names without .py)")
    ap.add_argument("--start-dir", default="tests",
                    help="directory with the test_*.py modules (default tests)")
    ap.add_argument("--log-dir", default=None,
                    help="per-module logs (default: a new temp dir)")
    ap.add_argument("--timeout-min", type=float, default=60,
                    help="kill a module after this many minutes (default 60)")
    args = ap.parse_args(argv)
    if args.cores_per_worker < 0:
        ap.error("--cores-per-worker must be 0 or more")
    if args.workers is not None and args.workers < 1:
        ap.error("--workers must be at least 1")
    return args


def order(modules, known):
    """Longest first by `known` seconds (UNKNOWN_SECONDS if absent), ties by name."""
    return sorted(modules, key=lambda m: (-known.get(m, UNKNOWN_SECONDS), m))


def cpu_groups(cpus, workers, k):
    """One CPU list per worker: the i-th group of k from the sorted `cpus`.

    k == 0 means no pinning: every group is empty. More workers than there are
    k-CPU groups raises ValueError.
    """
    cpus = sorted(cpus)
    if k == 0:
        return [[] for _ in range(workers)]
    if workers > len(cpus) // k:
        raise ValueError("%d workers × %d cores need %d CPUs; %d usable (%s)"
                         % (workers, k, workers * k, len(cpus),
                            ",".join(map(str, cpus))))
    return [cpus[i * k:(i + 1) * k] for i in range(workers)]


def parse_result(log_text, returncode):
    """Counts and `ok` from one module's unittest output and exit code.

    Reads the last `Ran N tests` line and the `OK`/`FAILED (...)` line after it.
    Without a `Ran` line (a crash, segfault or timeout), or with a return code that
    the summary doesn't explain, the module is not ok and counts at least 1 error.
    """
    result = dict.fromkeys(_COUNT_KEYS, 0)
    lines = log_text.splitlines()
    ran = None
    for i, line in enumerate(lines):
        m = re.match(r"Ran (\d+) tests? in ", line)
        if m:
            ran = i
            result["tests"] = int(m.group(1))
    status = None
    if ran is not None:
        for line in lines[ran + 1:]:
            m = re.match(r"(OK|FAILED)\b(?: \((.*)\))?\s*$", line)
            if m:
                status = m.group(1)
                for part in (m.group(2) or "").split(","):
                    key, _, value = part.strip().partition("=")
                    if value.isdigit():
                        result[key.replace(" ", "_")] = int(value)
                break
    result["ok"] = returncode == 0 and status == "OK"
    explained = status == "FAILED" and returncode != 0
    if not result["ok"] and not explained and not (result["failures"] or result["errors"]):
        result["errors"] = 1
    return result


def merge(results):
    """Totals of every count over `results`, and `ok` only if all are ok."""
    total = {key: sum(r[key] for r in results) for key in _COUNT_KEYS}
    total["ok"] = all(r["ok"] for r in results)
    return total


def summary(total):
    """unittest's last line for merged counts: `OK (...)` or `FAILED (...)`."""
    parts = []
    if not total["ok"]:
        parts += ["%s=%d" % (key, total[key]) for key in ("failures", "errors")
                  if total[key]]
    parts += ["%s=%d" % (word, total[key]) for word, key in _EXTRA_KEYS if total[key]]
    word = "OK" if total["ok"] else "FAILED"
    return "%s (%s)" % (word, ", ".join(parts)) if parts else word


def _modules(start_dir, only):
    found = sorted(f[:-3] for f in os.listdir(start_dir)
                   if f.startswith("test_") and f.endswith(".py"))
    if not only:
        return found
    wanted = [m.strip() for m in only.split(",") if m.strip()]
    unknown = [m for m in wanted if m not in found]
    if unknown:
        print("unknown modules in %s: %s" % (start_dir, ", ".join(unknown)),
              file=sys.stderr)
        raise SystemExit(2)
    return wanted


def _failure_lines(log_text):
    heads = [line for line in log_text.splitlines()
             if line.startswith(("FAIL:", "ERROR:"))]
    return heads or log_text.splitlines()[-20:]


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    start_dir = os.path.abspath(os.path.join(ROOT, args.start_dir)) \
        if not os.path.isabs(args.start_dir) else args.start_dir
    modules = order(_modules(start_dir, args.modules), KNOWN_SECONDS)
    cpus = sorted(os.sched_getaffinity(0))
    k = args.cores_per_worker
    workers = args.workers or max(1, len(cpus) // k if k else len(cpus))
    try:
        groups = cpu_groups(cpus, workers, k)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    log_dir = args.log_dir or tempfile.mkdtemp(prefix="parallel-suite-")
    os.makedirs(log_dir, exist_ok=True)
    print("logs: %s (%d modules, %d workers, cores %s)"
          % (log_dir, len(modules), workers,
             " ".join(",".join(map(str, g)) for g in groups) if k else "unpinned"),
          flush=True)

    start = time.monotonic()
    queue, free = list(modules), list(range(workers))
    running = {}   # module -> (Popen, worker, started, log file)
    results = {}
    limit = args.timeout_min * 60
    while queue or running:
        while queue and free:
            module, worker = queue.pop(0), free.pop(0)
            cmd = [sys.executable, "-m", "unittest", "discover", "-s", start_dir,
                   "-p", module + ".py", "-v"]
            if groups[worker]:
                cmd = ["taskset", "-c", ",".join(map(str, groups[worker]))] + cmd
            log = open(os.path.join(log_dir, module + ".log"), "w")
            proc = subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            running[module] = (proc, worker, time.monotonic(), log)
        time.sleep(0.5)
        for module, (proc, worker, started, log) in list(running.items()):
            timed_out = proc.poll() is None and time.monotonic() - started > limit
            if timed_out:
                proc.kill()
                proc.wait()
            if proc.poll() is None:
                continue
            log.close()
            with open(log.name) as fh:
                text = fh.read()
            result = parse_result(text, proc.returncode)
            if timed_out:
                result["ok"] = False
                result["errors"] = max(result["errors"], 1)
                result["timed_out"] = True
            results[module] = result
            del running[module]
            free.append(worker)
            free.sort()
            state = "ok" if result["ok"] else ("timeout" if timed_out else "FAILED")
            print("%-28s %-7s %4d tests %7.0fs" % (module, state, result["tests"],
                                                   time.monotonic() - started),
                  flush=True)

    wall = time.monotonic() - start
    for module in modules:
        if not results[module]["ok"]:
            print("\n--- %s (%s)" % (module, os.path.join(log_dir, module + ".log")))
            with open(os.path.join(log_dir, module + ".log")) as fh:
                print("\n".join(_failure_lines(fh.read())))
    total = merge([results[m] for m in modules])
    print("\nRan %d tests in %.3fs\n\n%s" % (total["tests"], wall, summary(total)))
    return 0 if total["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
