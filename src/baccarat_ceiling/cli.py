"""Command-line entry point for the smoke, full, report, and explorer paths."""

from __future__ import annotations

import argparse
import os

from .analysis import run


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="baccarat_ceiling")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--smoke", action="store_true", help="small end-to-end run")
    group.add_argument("--full", action="store_true", help="the campaign")
    group.add_argument("--report", action="store_true", help="regenerate figures and HTML")
    group.add_argument("--explorer", action="store_true", help="rebuild the explorer")
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--out", default=None, help="override the artifact root (tests, reruns)")
    parser.add_argument("--fast", action="store_true", help="tiny smoke for tests only")
    args = parser.parse_args(argv)

    if args.smoke:
        return run(
            True,
            workers=args.workers or 1,
            out_root=args.out,
            reports_root=None if args.out is None else os.path.join(args.out, "reports"),
            fast=args.fast,
        )
    if args.full:
        return run(
            False,
            workers=args.workers or min(12, os.cpu_count() or 1),
            out_root=args.out,
            reports_root=None if args.out is None else os.path.join(args.out, "reports"),
        )
    if args.report:
        from .report import rebuild

        return rebuild()
    if args.explorer:
        from .explorer_js import rebuild_explorer

        return rebuild_explorer()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
