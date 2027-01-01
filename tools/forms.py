"""A copy of the modules for a program to be built with: thicket's own, the small documents of bench/narrow beside them, and all of it in the
other forms too, as tools/make-wide makes them."""
import importlib.machinery
import importlib.util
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


def stage(work, tree=ROOT, small=True):
    """Fills work/thicket, which a program in work/NAME/ names by a link beside it."""
    home = work / "thicket"
    shutil.rmtree(work, ignore_errors=True)
    home.mkdir(parents=True)
    shutil.copy(tree / "wolf.pkg", home)
    for name in (*SINGLE, "narrow"):
        copied(tree / name, home / name)
    if small:
        copied(tree / "bench/narrow", home / "narrow")
        shutil.copy(home / "narrow/columns/work.lu", home / "narrow/records/work.lu")
    for width in ("64", "16"):
        tool("make-wide").make(home, width)
    return home


def program(work, name, text):
    """A program beside the modules; answers its directory."""
    home = work / name
    home.mkdir()
    (home / "main.lu").write_text(text)
    (home / "thicket").symlink_to("../thicket")
    return home
