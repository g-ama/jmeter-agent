import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class RunSummary:
    threads: int
    duration: int
    samples: int
    errors: int
    error_rate: float
    mean_ms: float
    p50_ms: float
    p90_ms: float
    p95_ms: float
    p99_ms: float
    throughput_rps: float

    def format_table(self) -> str:
        rows = [
            ("threads", self.threads),
            ("duration (s)", self.duration),
            ("samples", self.samples),
            ("errors", self.errors),
            ("error rate", f"{self.error_rate * 100:.2f}%"),
            ("throughput (req/s)", f"{self.throughput_rps:.2f}"),
            ("mean (ms)", f"{self.mean_ms:.0f}"),
            ("p50 (ms)", f"{self.p50_ms:.0f}"),
            ("p90 (ms)", f"{self.p90_ms:.0f}"),
            ("p95 (ms)", f"{self.p95_ms:.0f}"),
            ("p99 (ms)", f"{self.p99_ms:.0f}"),
        ]
        width = max(len(k) for k, _ in rows)
        return "\n".join(f"  {k:<{width}}  {v}" for k, v in rows)


def summarize(run_dir: Path, threads: int, duration: int) -> RunSummary:
    stats_path = run_dir / "report" / "statistics.json"
    if not stats_path.exists():
        raise FileNotFoundError(f"statistics.json not found at {stats_path}")
    data = json.loads(stats_path.read_text())
    total = data.get("Total")
    if total is None:
        raise ValueError(f"No 'Total' row in {stats_path}")

    samples = int(total["sampleCount"])
    errors = int(total["errorCount"])
    return RunSummary(
        threads=threads,
        duration=duration,
        samples=samples,
        errors=errors,
        error_rate=(errors / samples) if samples else 0.0,
        mean_ms=float(total["meanResTime"]),
        p50_ms=float(total["medianResTime"]),
        p90_ms=float(total["pct1ResTime"]),
        p95_ms=float(total["pct2ResTime"]),
        p99_ms=float(total["pct3ResTime"]),
        throughput_rps=float(total["throughput"]),
    )
