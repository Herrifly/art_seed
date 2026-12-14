import argparse
import json
import sys
import uuid
from pathlib import Path

from art_seed.config import Settings
from art_seed.factory import create_agent
from art_seed.trace import Tracer


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="art-seed", description="Run the coding agent on a task.")
    p.add_argument("task", nargs="*", help="Task text. Use --task-file for long tasks.")
    p.add_argument("--task-file", type=Path)
    p.add_argument("--workdir", type=Path)
    p.add_argument("--model", help="Model name, overrides ART_LLM_MODEL.")
    p.add_argument("--base-url", help="OpenAI-compatible base URL, overrides ART_LLM_BASE_URL.")
    p.add_argument("--tool-loading", choices=["lazy", "eager"])
    p.add_argument("--no-compaction", action="store_true")
    p.add_argument("--context-window", type=int)
    p.add_argument("--max-turns", type=int)
    p.add_argument("--trace", type=Path, help="JSONL trace path (default: <workdir>/.art_seed/traces/<id>.jsonl).")
    p.add_argument("--stats-json", type=Path, help="Write run statistics to this file.")
    p.add_argument("-q", "--quiet", action="store_true")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    task = args.task_file.read_text() if args.task_file else " ".join(args.task)
    if not task.strip():
        print("No task provided.", file=sys.stderr)
        return 2
    overrides = {
        "workdir": args.workdir,
        "llm_model": args.model,
        "llm_base_url": args.base_url,
        "tool_loading": args.tool_loading,
        "context_window": args.context_window,
        "max_turns": args.max_turns,
        "compaction": False if args.no_compaction else None,
    }
    settings = Settings(**{k: v for k, v in overrides.items() if v is not None})
    if not settings.llm_api_key:
        print("ART_LLM_API_KEY is not set (env or .env).", file=sys.stderr)
        return 2
    trace_path = (
        args.trace or settings.workdir.resolve() / settings.state_dir_name / "traces" / f"{uuid.uuid4().hex[:8]}.jsonl"
    )
    tracer = Tracer(trace_path, verbose=not args.quiet)
    try:
        result = create_agent(settings, tracer=tracer).run(task)
    finally:
        tracer.close()
    stats = result.stats.to_dict()
    if args.stats_json:
        args.stats_json.write_text(json.dumps(stats, indent=2))
    print(
        f"\n{result.answer}\n\nstop={stats['stop_reason']} turns={stats['turns']} "
        f"tokens={stats['total_tokens']} cached={stats['cache_hit_rate']:.0%} trace={trace_path}"
    )
    return 0 if stats["stop_reason"] == "done" else 1


if __name__ == "__main__":
    sys.exit(main())
