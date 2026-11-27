"""Refresh the frozen source extracts, gate marts on freshness and tests, and publish docs."""

import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", choices=["local", "bigquery"], default="local")
    target = parser.parse_args().target
    for args in [
        ["seed", "--full-refresh"],
        ["source", "freshness"],
        ["build", "--exclude", "resource_type:seed"],
        ["docs", "generate"],
    ]:
        subprocess.run(
            ["dbt", *args, "--profiles-dir", ".", "--target", target],
            cwd=ROOT,
            check=True,
        )


if __name__ == "__main__":
    main()
