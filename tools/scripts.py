"""The rows that are scripts of calls: those of tests/rows, whose answers were worked out by hand, and random ones, which tools/model.py answers."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model  # noqa: E402

IMPOSSIBLE = {"narrow": 2**32 - 1, "wide": 2**63 - 1, "tiny": 2**16 - 1}


def edged(calls, impossible):
    """What is asked about the edge, which each form has somewhere else: `~3` is 3 less than the largest place, `$3` 3 less than the most names, and `%3` 3 less than
    a quarter of all places."""
    ends = {"~": impossible, "$": impossible // 2 + 1, "%": (impossible + 1) // 4}
    return [re.sub(r"([~$%])(\d+)", lambda m: str(ends[m[1]] - int(m[2])), x) if x.startswith("fits ") else x for x in calls]


def written(tree):
    """Every row of tests/rows: its name, its calls, and what they must say. A last entry that is a Trap is one."""
    names = model.Names((tree / "names/list.lu").read_text())
    rows = {}
    for file in sorted((tree / "tests/rows").glob("*.txt")):
        name = None
        for n, line in enumerate(file.read_text().split("\n"), 1):
            line = re.sub(r"@([A-Z][A-Z0-9_]*)", lambda m: str(names.by_constant[m[1]]), line)
            if re.fullmatch(r"\[.*\]", line):
                name = line[1:-1]
                if name in rows or not name.startswith(file.stem + "."):
                    raise SystemExit(f"FAIL {file.name}:{n}: {name} is there twice, or in the wrong file")
                rows[name] = ([], [])
            elif line.startswith("= ") or line == "=":
                rows[name][1].append(line[2:])
            elif line.startswith("!"):
                rows[name][1].append(model.Trap(line[1:].strip()))
            elif line and not line.startswith("#"):
                rows[name][0].append(line)
    return names, rows


def same(got, want):
    """Whether two lists of answers agree: a trap without words agrees with any."""
    def one(x, y):
        if isinstance(x, model.Trap) or isinstance(y, model.Trap):
            return isinstance(x, model.Trap) and isinstance(y, model.Trap) and (str(x).startswith(str(y)) or not str(y))
        return x == y
    return len(got) == len(want) and all(one(x, y) for x, y in zip(got, want))


def difference(got, want):
    """The first answer that is not as it should be, in words."""
    k = next((i for i in range(min(len(got), len(want))) if not same(got[i:i + 1], want[i:i + 1])), min(len(got), len(want)))

    def said(x):
        return "nothing" if k >= len(x) else f"a trap {str(x[k])!r}" if isinstance(x[k], model.Trap) else repr(x[k][:160])
    return f"answer {k + 1} of {len(want)}: want {said(want)}, got {said(got)}"


def main():
    """The hand and the model, against each other: neither needs thicket."""
    names, rows = written(Path(__file__).resolve().parents[1])
    bad = 0
    for name, (calls, want) in rows.items():
        # What a spoiled document breaks is for the hand alone.
        if name.startswith("check."):
            continue
        got = model.answers(edged(calls, IMPOSSIBLE["narrow"]), names, IMPOSSIBLE["narrow"])
        if not same(got, want):
            bad += 1
            print(f"FAIL {name}: the model and the hand differ: {difference(got, want)}")
    print("RED" if bad else "GREEN", f"scripts: {len(rows)} rows, {bad} in which the model and the hand differ")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
