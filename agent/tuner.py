import sys
from dataclasses import dataclass

from agent.analyzer import RunSummary, summarize
from agent.runner import run_jmeter


@dataclass
class TuneResult:
    iterations: list[RunSummary]
    best: RunSummary | None
    reason: str

    def format_table(self) -> str:
        header = f"  {'threads':>8}  {'p95':>8}  {'err%':>7}  {'tput':>8}  {'verdict':>10}"
        lines = [header, "  " + "-" * (len(header) - 2)]
        for s in self.iterations:
            verdict = "ok" if (s.p95_ms <= self._target_p95 and s.error_rate <= self._max_err) else "broken"
            lines.append(
                f"  {s.threads:>8}  {s.p95_ms:>8.0f}  {s.error_rate * 100:>6.2f}%  "
                f"{s.throughput_rps:>8.2f}  {verdict:>10}"
            )
        return "\n".join(lines)

    _target_p95: float = 0.0
    _max_err: float = 0.0


def _within_sla(s: RunSummary, target_p95_ms: float, max_error_rate: float) -> bool:
    return s.p95_ms <= target_p95_ms and s.error_rate <= max_error_rate


def tune(
    target_p95_ms: float,
    max_error_rate: float,
    start_threads: int = 5,
    max_threads: int = 200,
    duration: int = 20,
    rampup: int = 1,
) -> TuneResult:
    iterations: list[RunSummary] = []
    last_good: RunSummary | None = None
    first_broken: RunSummary | None = None

    threads = start_threads
    print(f"[tuner] target p95<={target_p95_ms}ms, err<={max_error_rate * 100:.2f}%", file=sys.stderr)
    print(f"[tuner] phase 1: doubling from {start_threads}", file=sys.stderr)

    while threads <= max_threads:
        run_dir = run_jmeter(threads=threads, rampup=rampup, duration=duration)
        summary = summarize(run_dir, threads=threads, duration=duration)
        iterations.append(summary)
        ok = _within_sla(summary, target_p95_ms, max_error_rate)
        print(
            f"[tuner] threads={threads} p95={summary.p95_ms:.0f}ms "
            f"err={summary.error_rate * 100:.2f}% tput={summary.throughput_rps:.2f} "
            f"-> {'ok' if ok else 'broken'}",
            file=sys.stderr,
        )
        if ok:
            last_good = summary
            threads *= 2
        else:
            first_broken = summary
            break
    else:
        result = TuneResult(iterations=iterations, best=last_good, reason=f"reached max_threads={max_threads}")
        result._target_p95 = target_p95_ms
        result._max_err = max_error_rate
        return result

    if last_good is None:
        result = TuneResult(iterations=iterations, best=None, reason="failed at start_threads — server cannot meet SLA at all")
        result._target_p95 = target_p95_ms
        result._max_err = max_error_rate
        return result

    if first_broken is None:
        result = TuneResult(iterations=iterations, best=last_good, reason=f"reached max_threads={max_threads}")
        result._target_p95 = target_p95_ms
        result._max_err = max_error_rate
        return result

    print(
        f"[tuner] phase 2: refining between {last_good.threads} (ok) and {first_broken.threads} (broken)",
        file=sys.stderr,
    )
    good = last_good.threads
    broken = first_broken.threads
    while broken - good >= 2:
        step = max(1, (broken - good) // 5)
        threads = good + step
        if threads >= broken:
            break
        run_dir = run_jmeter(threads=threads, rampup=rampup, duration=duration)
        summary = summarize(run_dir, threads=threads, duration=duration)
        iterations.append(summary)
        ok = _within_sla(summary, target_p95_ms, max_error_rate)
        print(
            f"[tuner] threads={threads} p95={summary.p95_ms:.0f}ms "
            f"err={summary.error_rate * 100:.2f}% tput={summary.throughput_rps:.2f} "
            f"-> {'ok' if ok else 'broken'}",
            file=sys.stderr,
        )
        if ok:
            good = threads
            last_good = summary
        else:
            broken = threads

    result = TuneResult(iterations=iterations, best=last_good, reason=f"converged: ceiling between {good} and {broken} threads")
    result._target_p95 = target_p95_ms
    result._max_err = max_error_rate
    return result
