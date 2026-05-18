import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
JMX_PATH = REPO_ROOT / "operations-load-test.jmx"
RUNS_DIR = REPO_ROOT / "runs"
DEFAULT_JMETER_BIN = "/Users/carlos/Downloads/apache-jmeter-5.6.3/bin/jmeter"
DEFAULT_JAVA_HOME = "/opt/homebrew/Cellar/openjdk@21/21.0.11/libexec/openjdk.jdk/Contents/Home"


def _jmeter_bin() -> str:
    return os.environ.get("JMETER_BIN", DEFAULT_JMETER_BIN)


def _java_home() -> str:
    return os.environ.get("JAVA_HOME", DEFAULT_JAVA_HOME)


def _run_id(threads: int) -> str:
    return f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-t{threads}"


def run_jmeter(threads: int, rampup: int, duration: int, run_id: str | None = None) -> Path:
    if not JMX_PATH.exists():
        raise FileNotFoundError(f"JMX not found at {JMX_PATH}")
    jmeter_bin = _jmeter_bin()
    if not Path(jmeter_bin).exists():
        raise FileNotFoundError(f"JMeter not found at {jmeter_bin} (set JMETER_BIN to override)")

    run_id = run_id or _run_id(threads)
    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    jtl = run_dir / "results.jtl"
    log = run_dir / "jmeter.log"
    report = run_dir / "report"

    cmd = [
        jmeter_bin,
        "-n",
        "-t", str(JMX_PATH),
        "-l", str(jtl),
        "-j", str(log),
        "-e", "-o", str(report),
        f"-Jthreads={threads}",
        f"-Jrampup={rampup}",
        f"-Jduration={duration}",
    ]
    env = {**os.environ, "JAVA_HOME": _java_home()}
    print(f"[runner] threads={threads} rampup={rampup} duration={duration} -> {run_dir}", file=sys.stderr)
    result = subprocess.run(cmd, env=env, cwd=REPO_ROOT)
    if result.returncode != 0:
        raise RuntimeError(f"JMeter exited with code {result.returncode}; see {log}")
    return run_dir
