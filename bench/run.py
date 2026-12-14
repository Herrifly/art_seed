"""Before/after benchmark: run each harness configuration on a task N times, verify, and summarize.

    uv run python bench/run.py --runs 2
    uv run python bench/run.py --configs v1-lazy --runs 1      # smoke run
    uv run python bench/run.py --task warehouse --max-turns 200 --runs 3

Needs ART_LLM_API_KEY (env or .env). Workdirs and logs go to bench/runs/<stamp>/, the summary to
bench/results/<stamp>/.
"""

import argparse
import importlib.util
import json
import os
import shutil
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BENCH = Path(__file__).resolve().parent
ROOT = BENCH.parent
sys.path.insert(0, str(BENCH / "tasks" / "inventory"))
from make_log import generate  # noqa: E402

TASKS = BENCH / "tasks"
# Agents run bash on this host and what it prints goes to the LLM provider: pass them no other shell variables.
PASSED_ENV = {"PATH", "LANG", "TERM", "TMPDIR", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "SSL_CERT_FILE"}
CONFIGS = {
    "v0": [],
    "v1-eager": ["--tool-loading", "eager"],
    "v1-lazy": ["--tool-loading", "lazy"],
    "v1-lazy-nocompact": ["--tool-loading", "lazy", "--no-compaction"],
}


def load_dotenv(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    pairs = (ln.split("=", 1) for ln in path.read_text().splitlines() if "=" in ln and not ln.startswith("#"))
    return {k.strip(): v.strip().strip("\"'") for k, v in pairs}


def prepare(task: str, workdir: Path) -> None:
    if task == "warehouse":
        workdir.mkdir()
        return
    shutil.copytree(TASKS / task / "repo", workdir)
    generate(workdir / "logs" / "app.log")


def load_verify(task: str):
    spec = importlib.util.spec_from_file_location(f"verify_{task}", TASKS / task / "verify.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.verify


def run_one(config: str, index: int, out_dir: Path, args: argparse.Namespace, env: dict[str, str]) -> dict:
    name = f"{config}-{index}"
    workdir = out_dir / name
    prepare(args.task, workdir)
    task_dir = TASKS / args.task
    stats_path = out_dir / f"{name}.stats.json"
    task = (task_dir / "prompt.md").read_text()
    # A task may bring its own entry points (extra skill or tools).
    v0 = task_dir / "agent_v0.py"
    v1 = task_dir / "agent_v1.py"
    run_env = {**env, "BENCH_STATS_PATH": str(stats_path), "BENCH_MAX_TURNS": str(args.max_turns)}
    # Agents have an unrestricted bash: keep `cd ~` away from the user's real home directory.
    home = out_dir / f"{name}.home"
    home.mkdir()
    run_env["HOME"] = str(home)
    if config == "v0":
        cmd = [sys.executable, str(v0 if v0.exists() else BENCH / "baseline" / "main_v0.py"), task]
    else:
        cmd = [
            sys.executable,
            *([str(v1)] if v1.exists() else ["-m", "art_seed.cli"]),
            "--task-file",
            str(task_dir / "prompt.md"),
            "--workdir",
            str(workdir),
            "--context-window",
            str(args.context_window),
            "--max-turns",
            str(args.max_turns),
            "--stats-json",
            str(stats_path),
            "--trace",
            str(out_dir / f"{name}.trace.jsonl"),
            *CONFIGS[config],
        ]
    started = time.monotonic()
    with (out_dir / f"{name}.log").open("w") as log:
        try:
            subprocess.run(
                cmd, cwd=workdir, env=run_env, stdout=log, stderr=subprocess.STDOUT, timeout=args.timeout, check=False
            )
            timed_out = False
        except subprocess.TimeoutExpired:
            timed_out = True
    stats = json.loads(stats_path.read_text()) if stats_path.exists() else {"stop_reason": "no stats"}
    if timed_out:
        stats["stop_reason"] = "bench_timeout"
    stats.setdefault("duration_s", round(time.monotonic() - started, 1))
    result = {"config": config, "run": index, **stats, "verify": load_verify(args.task)(workdir)}
    print(
        f"{name}: success={result['verify']['success']} score={result['verify']['score']} "
        f"tokens={stats.get('total_tokens')} stop={stats.get('stop_reason')}",
        flush=True,
    )
    return result


def summarize(results: list[dict]) -> str:
    def med(rows: list[dict], key: str) -> str:
        values = [r.get(key) or 0 for r in rows]
        return f"{statistics.median(values):,.0f}" if values else "-"

    header = (
        "| config | runs | success | score | total tokens | prompt | completion | cache hit | "
        "peak prompt | turns | compactions s1/s2 | time, s |"
    )
    lines = [header, "|" + "---|" * 12]
    for config in CONFIGS:
        rows = [r for r in results if r["config"] == config]
        if not rows:
            continue
        success = sum(r["verify"]["success"] for r in rows)
        score = statistics.mean(r["verify"]["score"] for r in rows)
        hit = statistics.mean(r.get("cache_hit_rate") or 0 for r in rows)
        comp = f"{med(rows, 'compactions_stage1')}/{med(rows, 'compactions_stage2')}" if config != "v0" else "-"
        lines.append(
            f"| {config} | {len(rows)} | {success}/{len(rows)} | {score:.2f} | {med(rows, 'total_tokens')} | "
            f"{med(rows, 'prompt_tokens')} | {med(rows, 'completion_tokens')} | {hit:.0%} | "
            f"{med(rows, 'peak_prompt_tokens')} | {med(rows, 'turns')} | {comp} | {med(rows, 'duration_s')} |"
        )
    lines += [
        "",
        "Per run:",
        "",
        "| run | success | score | total tokens | turns | stop |",
        "|---|---|---|---|---|---|",
    ]
    lines += [
        f"| {r['config']}-{r['run']} | {r['verify']['success']} | {r['verify']['score']} | "
        f"{r.get('total_tokens', 0):,} | {r.get('turns', '-')} | {str(r.get('stop_reason'))[:80]} |"
        for r in results
    ]
    return "\n".join(lines)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--task", choices=["inventory", "warehouse"], default="inventory")
    p.add_argument("--configs", default=",".join(CONFIGS))
    p.add_argument("--runs", type=int, default=2)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--context-window", type=int, default=32_000)
    p.add_argument("--max-turns", type=int, default=60)
    p.add_argument("--timeout", type=int, default=1800)
    args = p.parse_args()

    env = {
        k: v
        for k, v in {**load_dotenv(ROOT / ".env"), **os.environ}.items()
        if k.startswith(("ART_", "LC_")) or k.upper() in PASSED_ENV
    }
    if not env.get("ART_LLM_API_KEY"):
        sys.exit("ART_LLM_API_KEY is not set (env or .env)")
    env.setdefault("ART_MAX_TOTAL_TOKENS", "10000000")  # long tasks: do not stop runs on the token budget
    env["PATH"] = f"{Path(sys.executable).parent}{os.pathsep}{env.get('PATH', '')}"

    stamp = time.strftime("%Y%m%d-%H%M%S")
    out_dir = BENCH / "runs" / stamp
    out_dir.mkdir(parents=True)
    jobs = [(c, i) for i in range(1, args.runs + 1) for c in args.configs.split(",")]
    with ThreadPoolExecutor(args.workers) as pool:
        results = list(pool.map(lambda job: run_one(*job, out_dir, args, env), jobs))
    results.sort(key=lambda r: (list(CONFIGS).index(r["config"]), r["run"]))

    res_dir = BENCH / "results" / stamp
    res_dir.mkdir(parents=True)
    (res_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
    settings = f"task={args.task}, context_window={args.context_window}, max_turns={args.max_turns}, runs={args.runs}"
    (res_dir / "summary.md").write_text(f"# Benchmark {stamp}\n\n{settings}\n\n{summarize(results)}\n")
    print("\n" + summarize(results) + f"\n\nSaved to {res_dir}")


if __name__ == "__main__":
    main()
