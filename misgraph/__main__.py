"""Run the benchmark directly from a checkout or an installed wheel."""

import argparse
import json

from . import __version__, baselines, explore, generate, score, verify


def prompts(argv):
    parser = argparse.ArgumentParser(
        description="Export only IDs and model-facing prompts in frozen order."
    )
    parser.add_argument("--split", choices=score.SPLITS, default="test")
    parser.add_argument("--track", choices=score.TRACKS, default="unhinted")
    args = parser.parse_args(argv)
    for item in score.read_rows(score.ROOT / "data" / (args.split + ".jsonl")):
        if item["track"] == args.track:
            print(json.dumps({"id": item["id"], "prompt": item["prompt"]}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument(
        "command", choices=["verify", "prompts", "baseline", "score", "generate", "explore"]
    )
    parser.add_argument("args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.command == "verify":
        argparse.ArgumentParser(description=verify.__doc__).parse_args(args.args)
        verify.main()
        return
    commands = {
        "prompts": prompts,
        "baseline": baselines.main,
        "score": score.main,
        "generate": generate.main,
        "explore": explore.main,
    }
    commands[args.command](args.args)


if __name__ == "__main__":
    main()
