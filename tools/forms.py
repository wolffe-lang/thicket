"""A copy of the modules for a program to be built with: thicket's own, the small documents of bench/narrow beside them, and all of it in the
other forms too, as tools/make-wide makes them."""
import importlib.machinery
import importlib.util
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WOLF = (ROOT / ".wolf-bin" / "bin" / "wolf").resolve()
LUPIN = (ROOT / ".wolf-bin" / "bin" / "lupin").resolve()
SINGLE = ("names",)


def tool(name):
    """One of the tools beside this file, as a module."""
    path = Path(__file__).with_name(name)
    spec = importlib.util.spec_from_loader(name.replace("-", "_"), importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(path)))
    got = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(got)
    return got


def copied(source, home):
    shutil.copytree(source, home, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".*"))


def source_of(row, tree=ROOT):
    """The program that a row runs."""
    if row == "region.two-widths":
        return tree / "tests/widths/main.lu"
    return tree / "tests/regions" / row.split(".")[1] / "main.lu"


def holds_both(text):
    """Whether a program uses two forms of a document at once."""
    return len(set(re.findall(r"(?m)^use thicket\.(narrow|wide|tests\.tiny)\.", text))) > 1


def skips(tree=ROOT):
    """The rows that skip lupin, each with the reason, as tests/skips.txt has them."""
    return dict(x.split(maxsplit=1) for x in (tree / "tests/skips.txt").read_text().split("\n") if x and x[0] != "#")


def stage(work, tree=ROOT, small=True, wide="64"):
    """Fills work/thicket, which a program in work/NAME/ names by a link beside it. With `wide="32"` a second copy of the ordinary form stands in the
    place of the wide one."""
    home = work / "thicket"
    shutil.rmtree(work, ignore_errors=True)
    home.mkdir(parents=True)
    shutil.copy(tree / "wolf.pkg", home)
    for name in (*SINGLE, "narrow"):
        copied(tree / name, home / name)
    if small:
        copied(tree / "bench/narrow", home / "narrow")
        shutil.copy(home / "narrow/columns/work.lu", home / "narrow/records/work.lu")
    for width in (wide, "16"):
        tool("make-wide").make(home, width)
    return home


def program(work, name, text):
    """A program beside the modules; answers its directory."""
    home = work / name
    home.mkdir()
    (home / "main.lu").write_text(text)
    (home / "thicket").symlink_to("../thicket")
    return home
