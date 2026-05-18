import argparse
import sys
from contextlib import nullcontext

from agent.analyzer import summarize
from agent.runner import run_jmeter
from agent.server import FastAPIServer
from agent.tuner import tune


def _server_ctx(no_server: bool):
    if no_server:
        return nullcontext()
    return FastAPIServer()


def cmd_run(args: argparse.Namespace) -> int:
    with _server_ctx(args.no_server):
        run_dir = run_jmeter(threads=args.threads, rampup=args.rampup, duration=args.duration)
        summary = summarize(run_dir, threads=args.threads, duration=args.duration)
    print()
    print(f"Run directory: {run_dir}")
    print(f"HTML report:   {run_dir / 'report' / 'index.html'}")
    print()
    print("Summary (Total):")
    print(summary.format_table())
    return 0


def cmd_tune(args: argparse.Namespace) -> int:
    with _server_ctx(args.no_server):
        result = tune(
            target_p95_ms=args.target_p95,
            max_error_rate=args.max_error_rate,
            start_threads=args.start,
            max_threads=args.max,
            duration=args.duration,
            rampup=args.rampup,
        )
    print()
    print("Tune iterations:")
    print(result.format_table())
    print()
    print(f"Result: {result.reason}")
    if result.best is not None:
        print(f"Best passing config: threads={result.best.threads} "
              f"p95={result.best.p95_ms:.0f}ms tput={result.best.throughput_rps:.2f} req/s")
        return 0
    print("No configuration met the SLA.")
    return 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="agent", description="JMeter load-test orchestrator")
    sub = p.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run", help="Execute a single load test")
    run.add_argument("--threads", type=int, default=5)
    run.add_argument("--rampup", type=int, default=1)
    run.add_argument("--duration", type=int, default=30)
    run.add_argument("--no-server", action="store_true", help="Don't manage FastAPI lifecycle (server already running)")
    run.set_defaults(func=cmd_run)

    t = sub.add_parser("tune", help="Auto-tune thread count against an SLA")
    t.add_argument("--target-p95", type=float, required=True, help="Max acceptable p95 latency (ms)")
    t.add_argument("--max-error-rate", type=float, default=0.01, help="Max acceptable error rate (0.0-1.0)")
    t.add_argument("--start", type=int, default=5, help="Starting thread count")
    t.add_argument("--max", type=int, default=200, help="Maximum thread count to try")
    t.add_argument("--duration", type=int, default=20, help="Per-iteration test duration (s)")
    t.add_argument("--rampup", type=int, default=1)
    t.add_argument("--no-server", action="store_true")
    t.set_defaults(func=cmd_tune)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        print("\n[cli] interrupted", file=sys.stderr)
        return 130
    except Exception as e:
        print(f"[cli] error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
