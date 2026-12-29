#!/usr/bin/env python3
"""Finite synthetic build; use a disposable output directory."""
import argparse
import json
from pathlib import Path
import py_compile
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=False)
    source = out / "hello.py"
    source.write_text('print(sum(range(1, 11)))\n')
    py_compile.compile(str(source), cfile=str(out / "hello.pyc"), doraise=True)
    result = subprocess.run([sys.executable, "-I", str(out / "hello.pyc")],
                            capture_output=True, text=True, timeout=3, check=True)
    if result.stdout != "55\n":
        raise RuntimeError("Synthetic project returned an unexpected result")
    (out / "result.json").write_text(json.dumps({"sum_1_to_10": 55}) + "\n")
    print("Synthetic build completed; this alone is not an isolation test.")


if __name__ == "__main__":
    main()
