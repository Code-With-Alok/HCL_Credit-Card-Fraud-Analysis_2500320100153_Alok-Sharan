"""Re-run the verified fraud analytics core using the bundled raw CSVs.

This does not regenerate synthetic raw data, charts, ML benchmarks or media.
The original generator and chart-building scripts still require recovery.
"""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

if __name__ == "__main__":
    for script in ("clean_analyze.py", "verify_sqlite_parity.py"):
        print(f"\n=== Running scripts/{script} ===", flush=True)
        subprocess.run([sys.executable, str(ROOT / "scripts" / script)], cwd=ROOT, check=True)
    print("\nVerified analytics core completed successfully using existing raw data.")
    print("Raw generation, chart/ML rebuilding and media export were not run.")
