"""Command line entry point.

  python -m bear_mini.cli collect roots.txt data/dataset.json
  python -m bear_mini.cli report data/dataset.json --threshold 5 > RESULTS.md
"""

from __future__ import annotations

import argparse
import json
import sys

from .analyze import report
from .collect import Collector, read_roots, save
from .depsdev import DepsDevClient


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="bear_mini")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("collect", help="fetch data from deps.dev")
    c.add_argument("roots")
    c.add_argument("out")
    c.add_argument("--cache", default=".cache")

    r = sub.add_parser("report", help="print the Markdown report")
    r.add_argument("dataset")
    r.add_argument("--threshold", type=float, default=5.0)

    args = p.parse_args(argv)
    if args.cmd == "collect":
        collector = Collector(DepsDevClient(args.cache))
        save(collector.collect(read_roots(args.roots)), args.out)
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        with open(args.dataset) as fh:
            sys.stdout.write(report(json.load(fh), args.threshold))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
