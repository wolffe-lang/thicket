"""How many instructions a program takes, in user mode: valgrind's cachegrind counts them on Linux, the program's own and no others. On macOS
`/usr/bin/time -l` says what the processor counted, in which the system's own work has a share. Each count is taken three times and the middle one is used;
on Linux the three must agree within 1 in 1,000. The same work at two sizes gives the difference, from which a program's beginning falls out.

A virtual Mac may say nothing of them. Then `NotCounted` is raised, which is no pass."""
import re
import subprocess
import sys
from pathlib import Path

APART = 0.001


class NotCounted(Exception):
    """This machine does not count instructions, as a virtual one may not."""


class Unreadable(Exception):
    """A count is there and cannot be right, or cannot be read, or the program failed."""


def counter():
    """What counts here, for the log."""
    if sys.platform == "darwin":
        return "/usr/bin/time -l"
    try:
        return subprocess.run(["valgrind", "--version"], capture_output=True, text=True, check=True).stdout.strip() + ", cachegrind"
    except FileNotFoundError:
        raise SystemExit("FAIL there is no valgrind to count instructions with") from None


def said(text):
    """The count in what `/usr/bin/time -l` said. It leaves out a counter that is 0, and a virtual machine may have none of the processor's. So with
    neither instructions nor cycles nothing counts here, and with only one of them something is wrong."""
    lines = re.findall(r"(?m)^\s*(\S*)\s*instructions retired$", text)
    if not lines and "cycles elapsed" not in text and re.search(r"(?m)^\s*\d+\s+maximum resident set size$", text):
        raise NotCounted("/usr/bin/time -l gives neither instructions nor cycles on this machine")
    if len(lines) != 1 or not lines[0].isdecimal() or int(lines[0]) == 0:
        raise Unreadable(f"/usr/bin/time -l gives no count that can be used: {text[-300:]!r}")
    return int(lines[0])


def once(args, cwd):
    if sys.platform == "darwin":
        got = subprocess.run(["/usr/bin/time", "-l", *args], cwd=cwd, capture_output=True, text=True)
        if got.returncode != 0:
            raise Unreadable(f"the counted program ended with {got.returncode}: {got.stderr.strip()[-300:]!r}")
        return said(got.stderr)
    out = Path(cwd).resolve() / "counted.out"
    out.unlink(missing_ok=True)
    got = subprocess.run(["valgrind", "--tool=cachegrind", "--cache-sim=no", f"--cachegrind-out-file={out}", *args], cwd=cwd, capture_output=True, text=True)
    found = re.search(r"(?m)^summary: (\d+)", out.read_text()) if out.exists() else None
    if got.returncode != 0 or not found or int(found[1]) == 0:
        raise Unreadable(f"valgrind gives no count: {got.returncode} {got.stderr.strip()[-300:]!r}")
    return int(found[1])


def middle(three):
    """The middle one of three counts, which must agree where they can."""
    least, one, most = sorted(three)
    if sys.platform != "darwin" and most - least > APART * one:
        raise Unreadable(f"three counts do not agree within 1 in 1,000: {least} {one} {most}")
    return one


def retired(args, cwd):
    """A whole program's instructions."""
    return middle([once(args, cwd) for _ in range(3)])


def spent(args, nodes, cwd, turned):
    """Instructions of a program that works on a document of so many nodes. If the work is a turn that can be repeated, eleven turns less one, by ten."""
    if turned:
        return (retired([*args, str(nodes), "11"], cwd) - retired([*args, str(nodes), "1"], cwd)) / 10
    return retired([*args, str(nodes), "0"], cwd)
