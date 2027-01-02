# thicket

A reading engine, written in [wolf](https://github.com/wolffe-lang/wolf-lang): it is to turn HTML, XHTML, EPUB books, Markdown and plain
text into laid-out pages and to draw them, for [birch](https://github.com/wolffe-lang/birch), a reader.

**Status: just begun.** So far there is the document: nodes, names, attributes and their values can be made, moved, taken out, walked and written
down, in both widths. Text that grows, and everything that fills a document from a file, are still to come. Nothing can be read with it yet.

## How a document is stored

A document is a few flat lists of numbers in one region, and is freed at once when that region ends. A link from one node to another is a *place*, a
number. In 32 bits a place can name more than four thousand million nodes or bytes, which is enough for all but the largest files, and there is no
other limit: a document that is too large for that is opened with places of 64 bits.

Both kinds are in one program. The modules that know a document are written once, in `narrow/`, and `tools/make-wide` makes their copy in `wide/`, in
which only the width of a place differs. `names/` is on neither side and holds what both share. [docs/WIDTHS.md](docs/WIDTHS.md) says how this works,
and how it is checked that an ordinary document does not pay for it.

A file chooses its own names, values, and which nodes have rare facts, and it can choose them so that a common hash table gets slow: the work would grow with
the square of the file. So whatever is found here by a key that a file chooses is found in a number of steps that the length of the key bounds, whatever
other keys there are. Numbers are found in trees of their bits, and bytes by a hash and, where keys meet in one slot, by such a tree as well. The rows `flood.`
count the steps against keys that were chosen to be slow.

## Working on it

```sh
python3 -I tools/fetch-toolchain     # the pinned wolf and lupin, into .wolf-bin/
python3 -I tools/check-source        # what no row can hold: the two sides, the made copies, the public names, formatting
python3 -I tools/check-rows          # every row, on the default and the release build, the checked machine and the interpreter
python3 -I tools/check-widths        # the proof that two widths live in one program
python3 -I tools/check-plants        # each planted fault is caught, for the right reason
python3 -I tools/scripts.py          # the rows' answers by hand against those of a second document, in Python
python3 -I tools/check-calls         # what an optimized build leaves of the smallest calls, counted in thirteen programs
python3 -I tools/make-names PAGE     # write names/list.lu anew from the HTML standard's page
python3 -I tools/compare-layouts     # two ways to lay out a document's nodes, measured
python3 -I tools/make-wide           # write wide/ anew; with 16, tests/tiny/
```

Python 3.11 or later. [CONTRIBUTING.md](CONTRIBUTING.md) has the rules, among them which sources may be read.

## License

GPL-3.0-or-later, with the wolf Training Data Permission ([LICENSE](LICENSE), [LICENSE-TRAINING-DATA](LICENSE-TRAINING-DATA)).
