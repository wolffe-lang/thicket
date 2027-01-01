# Contributing

## Sources

thicket is written from public standards: those of the W3C, the WHATWG, Unicode and the IETF, the ZIP application note, and CommonMark's
specification. **Do not read the source of a browser engine, an HTML, CSS or Markdown parser, a layout or text-shaping library, an e-book reader, a ZIP
or deflate library or an image decoder**, whatever its license, while working on this one, and discard an answer that looks as if it came from one. The
organization's own repositories may be read. [docs/SOURCES.md](docs/SOURCES.md) lists what was used; add to it when you use something new.

## Tests come first

1. Write the row. Run it and see it fail, for the reason you expect. A row that does not build shows nothing.
2. Commit it failing. Then make it pass, in another commit.
3. A test that has never failed proves nothing, so every kind of mistake we guard against also has a planted fault in `tests/plants.toml`, and
   `tools/check-plants` demands that it is caught for the right reason. If a fault stays green, mend the row and not the fault.

What is right never comes from the code under test. It is worked out by hand, or by a second program that shares nothing with the first.

## Two forms

A module that knows a document stands in `narrow/`. Run `tools/make-wide`, and `tools/make-wide 16`, after each change there, and commit what they
write; never change `wide/` or `tests/tiny/` by hand. Only `place.lu` knows how wide a place is. [docs/WIDTHS.md](docs/WIDTHS.md) has the rules.

## Limits

There are no artificial ones. A bound that protects against a hostile file is a refusal with a reason; anything else has no bound.

## Style

`wolf fmt` decides the layout. Commits are small, imperative and one line. Text here is public: plain words, no private names, American spelling.
