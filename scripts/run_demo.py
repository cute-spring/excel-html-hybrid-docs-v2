from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from generate_sample_workbook import build_sample_workbook


def run() -> None:
    root = Path(__file__).resolve().parents[1]
    samples_dir = root / "samples" / "input"
    samples_dir.mkdir(parents=True, exist_ok=True)

    workbook_path = samples_dir / "sample_exam_workbook.xlsx"
    build_sample_workbook(workbook_path)

    out_dir = root / "output" / "demo"
    out_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        "-m",
        "excel_html_converter.cli",
        "convert",
        str(workbook_path),
        "--config",
        str(root / "configs" / "templates" / "exam-template-v1.yaml"),
        "--out",
        str(out_dir),
    ]

    print("Running demo command:")
    print(" ".join(cmd))
    subprocess.run(cmd, check=True)

    print(f"Demo completed. Output directory: {out_dir}")


if __name__ == "__main__":
    run()
