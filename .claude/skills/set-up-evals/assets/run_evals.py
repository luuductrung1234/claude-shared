#!/usr/bin/env python3
"""Run evals/*.json against the current CLAUDE.md and .claude/ setup.

  python3 scripts/run_evals.py                  run every eval
  python3 scripts/run_evals.py name-of-eval     run one
  python3 scripts/run_evals.py --no-agent       do no work: every eval should FAIL
  python3 scripts/run_evals.py --threshold 0.9  pass when 90% pass
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ALLOWED_TOOLS = "Read,Grep,Glob,Edit,Write,Bash(make *),Bash(git status *),Bash(git diff *)"


def git(cwd, *args):
    identity = ["-c", "user.name=evals", "-c", "user.email=evals@localhost"]
    return subprocess.run(["git", *identity, *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def copy_setup(repo, work):
    """Replace the old setup in the scratch checkout with the one being tested."""
    shutil.rmtree(work / "evals", ignore_errors=True)
    shutil.rmtree(work / ".claude", ignore_errors=True)
    if (repo / ".claude").is_dir():
        shutil.copytree(repo / ".claude", work / ".claude", ignore=shutil.ignore_patterns("*.local.json", "test-lock"))
    if (repo / "CLAUDE.md").exists():
        shutil.copy(repo / "CLAUDE.md", work / "CLAUDE.md")


def run_agent(prompt, work, max_turns, timeout):
    """Return an error message, or None when the run succeeded."""
    command = [
        "claude", "-p", prompt, "--output-format", "json", "--permission-mode", "acceptEdits",
        "--allowedTools", ALLOWED_TOOLS, "--max-turns", str(max_turns),
    ]
    try:
        done = subprocess.run(command, cwd=work, capture_output=True, text=True, timeout=timeout)
        result = json.loads(done.stdout)
    except subprocess.TimeoutExpired:
        return "Claude timed out"
    except (OSError, json.JSONDecodeError) as error:
        return f"Claude did not return a result: {error}"
    if done.returncode or result.get("is_error"):
        return f"Claude ended with an error: {result.get('subtype') or result.get('result')}"
    return None


def run_eval(case, repo, args):
    """Return a list of problems. An empty list is a pass."""
    problems = []
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder) / "repo"
        git(repo, "clone", "--quiet", "--no-hardlinks", str(repo), str(work))
        git(work, "checkout", "--quiet", case["from"])
        git(work, "remote", "remove", "origin")
        copy_setup(repo, work)
        git(work, "add", "-A")
        git(work, "commit", "--quiet", "--allow-empty", "--no-verify", "-m", "eval start")
        start = git(work, "rev-parse", "HEAD").strip()

        if not args.no_agent:
            error = run_agent(case["prompt"], work, args.max_turns, args.timeout)
            if error:
                problems.append(error)

        git(work, "add", "-A")
        changed = git(work, "diff", "--cached", "--name-only", start).splitlines()
        outside = [path for path in changed if not path.startswith(tuple(case["may_change"]))]
        if outside:
            problems.append("changed files outside may_change: " + ", ".join(outside))

        env = {**os.environ, "EVALS_DIR": str(repo / "evals")}
        env.pop("ANTHROPIC_API_KEY", None)
        for check in case["checks"]:
            done = subprocess.run(check["run"], shell=True, cwd=work, env=env, capture_output=True, text=True)
            if done.returncode:
                tail = (done.stdout + done.stderr).strip()[-500:]
                problems.append(f"check failed: {check['name']}\n{tail}")
    return problems


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*")
    parser.add_argument("--no-agent", action="store_true")
    parser.add_argument("--threshold", type=float, default=1.0)
    parser.add_argument("--max-turns", type=int, default=40)
    parser.add_argument("--timeout", type=int, default=1200, help="seconds per eval")
    args = parser.parse_args()

    repo = Path(git(".", "rev-parse", "--show-toplevel").strip())
    cases = [json.loads(path.read_text(encoding="utf-8")) for path in sorted((repo / "evals").glob("*.json"))]
    if args.names:
        cases = [case for case in cases if case["name"] in args.names]
    if not cases:
        sys.exit("No evals found")

    passed = 0
    for case in cases:
        try:
            problems = run_eval(case, repo, args)
        except subprocess.CalledProcessError as error:
            problems = [f"could not prepare: {error.stderr.strip()}"]
        passed += not problems
        print(f"{'FAIL' if problems else 'PASS'}  {case['name']}")
        for problem in problems:
            print("      " + problem.replace("\n", "\n      "))

    rate = passed / len(cases)
    print(f"\n{passed} of {len(cases)} passed ({rate:.0%}), threshold {args.threshold:.0%}")
    if args.no_agent:
        print("With --no-agent every eval should fail. Any PASS above tests nothing.")
        sys.exit(passed > 0)
    sys.exit(rate < args.threshold)


if __name__ == "__main__":
    main()
