#!/usr/bin/env python3
"""Resolve start/end dates from a months offset and write to GITHUB_OUTPUT."""

import argparse
import os
from datetime import date

from dateutil.relativedelta import relativedelta


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--months", type=int, required=True)
    args = parser.parse_args()

    today = date.today()
    start = today - relativedelta(months=args.months)

    output_file = os.environ.get("GITHUB_OUTPUT", "")
    lines = f"start={start.isoformat()}\nend={today.isoformat()}\n"

    if output_file:
        with open(output_file, "a") as f:
            f.write(lines)
    else:
        print(lines, end="")


if __name__ == "__main__":
    main()
