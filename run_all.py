"""Run the complete Credit Card Fraud Analysis pipeline from the repository root."""

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SCRIPTS = [
    "generate_data.py",
    "clean_analyze.py",
    "verify_sqlite_parity.py",
    "analyze_data.py",
    "build_notebook.py",
    "build_report_pdf.py",
    "build_demo_video.py",
]

if __name__ == "__main__":
    for script in SCRIPTS:
        print(f"\n=== Running scripts/{script} ===")
        subprocess.run([sys.executable, str(ROOT / "scripts" / script)], check=True, cwd=ROOT)
    print("\nAll pipeline stages completed successfully!")
