"""Command line entry point: `hma fema|tsa|budget|all|demo`."""

from __future__ import annotations

import argparse
import logging
import os
import shutil
import sys

from hma.config import load_settings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="hma", description=__doc__)
    parser.add_argument("command", choices=["fema", "tsa", "budget", "all", "demo"])
    parser.add_argument("--config", help="path to settings.yaml")
    parser.add_argument("--data-dir", help="override data directory")
    parser.add_argument(
        "--skip-extract",
        action="store_true",
        help="rebuild silver/gold from the latest bronze files",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=os.environ.get("HMA_LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    settings = load_settings(args.config, args.data_dir)

    from hma.budget import pipeline as budget
    from hma.fema import pipeline as fema
    from hma.tsa import pipeline as tsa

    if args.command == "demo":
        from hma import samples

        for layer in ("bronze", "silver", "gold"):  # only ever clear our own layers
            shutil.rmtree(settings.data_dir / layer, ignore_errors=True)
        logging.getLogger("hma").warning("DEMO MODE: all data below is SYNTHETIC")
        samples.write_all(settings.data_dir, settings.section("budget")["fiscal_years"])
        for mod in (fema, tsa, budget):
            mod.run(settings, skip_extract=True)
        return 0

    targets = {"fema": [fema], "tsa": [tsa], "budget": [budget], "all": [fema, tsa, budget]}[
        args.command
    ]
    for mod in targets:
        mod.run(settings, skip_extract=args.skip_extract)
    return 0


if __name__ == "__main__":
    sys.exit(main())
