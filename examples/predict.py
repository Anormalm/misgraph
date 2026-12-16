"""Read exported questions on stdin and write benchmark predictions on stdout."""

import json
import sys


def predict(prompt):
    """Replace this function with one independent model call returning (text, finish)."""
    from misgraph.baselines import solve

    return json.dumps(solve(prompt, "first")), "stop"


def main():
    for line in sys.stdin:
        question = json.loads(line)
        text, finish = predict(question["prompt"])
        print(json.dumps({"id": question["id"], "text": text, "finish": finish}), flush=True)


if __name__ == "__main__":
    main()
