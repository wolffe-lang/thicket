"""A copy of the modules for a program to be built with: thicket's own, the small documents of bench/narrow beside them, and all of it in the
other forms too, as tools/make-wide makes them."""
import importlib.machinery
import importlib.util
import os
import re
import shutil
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WOLF = (ROOT / ".wolf-bin" / "bin" / "wolf").resolve()
LUPIN = (ROOT / ".wolf-bin" / "bin" / "lupin").resolve()
SINGLE = ("names",)
# Both engines read the library that came with the compiler, each by a variable of its own.
ENV = {**os.environ, "WOLF_STD": str(WOLF.parent / "std"), "LUPIN_STD": str(WOLF.parent / "std")}


def tool(name):
    """One of the tools beside this file, as a module."""
    path = Path(__file__).with_name(name)
    spec = importlib.util.spec_from_loader(name.replace("-", "_"), importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(path)))
    got = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(got)
    return got


def copied(source, home):
    shutil.copytree(source, home, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".*"))


def rows(tree=ROOT):
    """Every row, with the engines that it is for."""
    return {x.split()[0]: x.split()[1:] for x in (tree / "tests/rows.txt").read_text().split("\n") if x and x[0] != "#"}


def source_of(row, tree=ROOT):
    """The program that a row runs."""
    if row == "region.two-widths":
        return tree / "tests/widths/main.lu"
    if row.startswith("grow.fits-"):
        return tree / "tests/regions/fits/main.lu"
    return tree / "tests/regions" / row.split(".")[1] / "main.lu"


def modules(text, tree=ROOT):
    """Every module that a program holds, itself or through what it imports, as its path below the package."""
    found, todo = set(), re.findall(r"(?m)^use thicket\.([\w.]+)", text)
    while todo:
        name = todo.pop()
        if name in found:
            continue
        found.add(name)
        form = next((x for x in ("narrow.", "wide.", "tests.tiny.") if name.startswith(x)), "")
        last = name.removeprefix(form)
        homes = [tree / x / last for x in (("narrow", "bench/narrow") if form else (".",)) if (tree / x / last).is_dir()]
        if not homes:
            raise SystemExit(f"FAIL no module {name} is there")
        for f in homes[0].glob("*.lu"):
            # Only a copy of a doubled module means its own form where it says `narrow`.
            todo += [re.sub(r"^narrow\.", form or "narrow.", x) for x in re.findall(r"(?m)^use thicket\.([\w.]+)", f.read_text())]
    return found


def must_skip(tree=ROOT):
    """The rows that can't run on the pinned lupin though they are for it: their programs hold two modules of one last name in different directories, which
    it refuses (E0306, wolf-interp#485). wolf-toolchain.toml says whether the pin carries the mend; then there are none."""
    if tomllib.loads((tree / "wolf-toolchain.toml").read_text())["lupin"]["carries_485"]:
        return set()
    out = set()
    for row, engines in rows(tree).items():
        if "lupin" in engines:
            lasts = [x.split(".")[-1] for x in modules(source_of(row, tree).read_text(), tree)]
            out |= {row} if len(lasts) != len(set(lasts)) else set()
    return out


def skips(tree=ROOT):
    """The rows that skip lupin, each with the reason, as tests/skips.txt has them."""
    return dict(x.split(maxsplit=1) for x in (tree / "tests/skips.txt").read_text().split("\n") if x and x[0] != "#")


# What the first line of `hash` is in a build whose keys all begin where a file wants them.
FLAT = {"zero": "    if to >= from then return 0\n",
        "tail": "    if to - from >= 4 then return (((src[to - 4] as int << 7 | src[to - 3] as int) << 7 | src[to - 2] as int) << 7) | src[to - 1] as int\n"}


class NothingHashes(Exception):
    pass


def counted(m):
    """The call that a comment on a step becomes."""
    call = {None: 'eprint_raw("x")', " grows": 'eprint_raw("(")', " grown": 'eprint_raw(")")', " moved": 'eprint_raw("m")'}[m[2]]
    return f"{m[1]}if {m[3]} {{ {call} }}" if m[3] else m[1] + call


def stage(work, tree=ROOT, small=True, control=False, looks=False, steps=False, flat=""):
    """Fills work/thicket, which a program in work/NAME/ names by a link beside it. As `control` it has a second copy of the ordinary
    form in the place of the wide one. With `looks` the calls that trust their caller look all the same.
    With `steps` every comment `// step` writes a character to the error stream: `x`, or a bracket for `// step grows` and for `// step grown`, between which a
    table that got larger takes its keys in once more, or `m` for `// step moved`, a record that moves with its run; behind any of them may stand `if` and a condition. With `flat` every hash of bytes is 0, if
    it is "zero", or what the key's last four bytes say, seven bits each, if it is "tail"."""
    home = work / ("source" if control else "thicket")
    shutil.rmtree(work, ignore_errors=True)
    home.mkdir(parents=True)
    shutil.copy(tree / "wolf.pkg", home)
    for name in (*SINGLE, "narrow"):
        copied(tree / name, home / name)
    if small:
        copied(tree / "bench/narrow", home / "narrow")
        shutil.copy(home / "narrow/columns/work.lu", home / "narrow/records/work.lu")
    if looks:
        file = home / "narrow/doc/doc.lu"
        text, off = file.read_text(), "const LOOKS: bool = false\n"
        if text.count(off) != 1:
            raise SystemExit("FAIL narrow/doc/doc.lu must have LOOKS once, and false")
        file.write_text(text.replace(off, "const LOOKS: bool = true\n"))
    if steps:
        for file in [*(home / "narrow/doc").glob("*.lu"), *(home / "names").glob("*.lu")]:
            file.write_text(re.sub(r"(?m)^( *)// step( grows| grown| moved)?(?: if (.*))?$", counted, file.read_text()))
    if flat:
        file = home / "names/names.lu"
        text, n = re.subn(r"(pub\(pkg\) fn hash\([^)]*\) -> int \{)\n", r"\1\n" + FLAT[flat], file.read_text())
        if n != 1:
            raise NothingHashes("there is no hash of bytes that could be made flat")
        file.write_text(text)
    if control:
        tool("make-wide").control(home, work / "thicket")
        return work / "thicket"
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
