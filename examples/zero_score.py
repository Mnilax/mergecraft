"""A small, synthetic example of merging metadata from two sources."""


def original(story, fallback):
    return story.get("score") or fallback["score"]


def first_try(story, fallback):
    return story.get("score", fallback["score"])


def repaired(story, fallback):
    score = story.get("score")
    return fallback["score"] if score is None else score


def main():
    fallback = {"score": 123}
    cases = [
        ("Zero", {"score": 0}, 0),
        ("Missing key", {}, 123),
        ("Explicit null", {"score": None}, 123),
        ("Positive", {"score": 7}, 7),
    ]
    methods = (original, first_try, repaired)
    failures = [0] * len(methods)
    print("Duplicate story has score 123. Only fill missing or null scores.\n")
    print(f"{'Primary':<16}{'Expected':>10}{'Original':>12}{'First try':>12}{'Repaired':>12}")
    for label, story, expected in cases:
        cells = []
        for index, method in enumerate(methods):
            value = method(story, fallback)
            wrong = value != expected
            failures[index] += int(wrong)
            cells.append(f"{value}{' *' if wrong else ''}".rjust(12))
        print(f"{label:<16}{expected:>10}{''.join(cells)}")
    print(f"\n{'* Mismatches':<26}" + "".join(f"{n:>12}" for n in failures))
    # A successful demonstration exposes both bugs and passes every control.
    return 0 if failures == [1, 1, 0] else 1


if __name__ == "__main__":
    raise SystemExit(main())
