# Two widths

A *place* is a link to a node, an attribute, a value or a name, or a position in a document's text. A document has millions of them, so their width decides
how much memory it takes: 26 bytes for a node with places of 32 bits, 50 with 64. Almost every document is content with 32. The two forms stand in one
program, and which one is used is chosen once, when a document is opened.

## The two sides

A directory is a module, and every module of thicket is on one side:

| Side | Modules | Where |
|---|---|---|
| doubled: they know a document | `place`, `doc`, `html`, `xml`, `mark`, `plain`, `opf`, `style`, `layout`, `pages`, `paint`, `draw`, `chapter` | the source in `narrow/NAME/`, the copy in `wide/NAME/` |
| single: they do not | `names`, `text`, `css`, `fonts`, `epub` | `NAME/` |
| single, and the only ones that may use both forms | `open`, `widen`, `show`, `tests/`, `bench/` | `NAME/` |

Most of them are still to come. To the compiler `thicket.narrow.doc.Doc` and `thicket.wide.doc.Doc` have nothing in common, so whoever holds a document is
doubled as well. What crosses from one side to the other is a plain struct of numbers in `names/`.

`tools/make-wide` copies `narrow/` and changes two things: in `use` lines `narrow.` becomes `wide.`, and in `place.lu` the lines between two marks become
those of the other width. With `16` it writes `tests/tiny/`, whose edge a test can reach: what goes wrong at 65,535 would go wrong at four thousand
million.

Rules for a doubled module, which `tools/check-source` holds:

- No method, no trait and no `impl`. At wolf 0.2.50 two modules that declare a type of one name with methods can run each other's
  ([wolf-lang#1657](https://github.com/wolffe-lang/wolf-lang/issues/1657), [#1659](https://github.com/wolffe-lang/wolf-lang/issues/1659)).
- `place.of` makes a place and `place.number` reads one. There is no cast to a place, no 32-bit type and no edge written as a number anywhere else.
- A document's lists are made once and never replaced, for a parser works from inside of a shorter region, where that is refused.

## What the proof shows

`tools/check-widths` is the row `region.two-widths`. Its header lists the seven things that it holds. It runs on a small document in
`bench/narrow/columns`, which has just enough to build a tree, walk it and say what it is. The trees are compared with those that the tool makes of the
same sources, and the instructions are counted at two sizes, so that what a program costs to start falls out.

**What depends on the build.** `wolf build --release` splits a program into up to eight units. Small functions are inlined across units too, but a call
that only arrived with another inlined function is not looked at again ([wolf-lang#1700](https://github.com/wolffe-lang/wolf-lang/issues/1700)). So whether
`place.number`, which is one instruction, stays a call in a hot loop depends on how the whole program happens to be split. That is so with one form too: any
other module can move a function into another unit. Nobody has to build a program in another way because of that. `tools/check-widths` leaves the split out of the question twice. First it compares
the program with both forms to a control: the same program, in which a second copy of the ordinary form stands in the place of the wide one. Then it builds
the program with both forms and the one with the ordinary form alone as one unit each, with `--one-unit`. In either case the second width may cost no more
than 1 in 100. What the split costs is recorded beside that.

**The interpreter.** lupin 0.1.64 refuses a program in which two modules are called `place`
([wolf-interp#485](https://github.com/wolffe-lang/wolf-interp/issues/485), mended and not yet released). `tests/skips.txt` names the rows that hold both forms in
one program: they run on the two builds and on the checked machine. All others run on the interpreter too, one form at a time, and
`tools/check-source` refuses any other skip.
