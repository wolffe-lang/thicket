"""The second way to answer the scripts of tests/chain: a document written in Python from its description, which shares nothing with narrow/doc.

Nodes are objects with a list of children. Where the description fixes numbers, as for the notes that are used again, they are worked out here too. `answers` gives what a
script must print; a misuse raises Trap with the name of the call. `chains` makes random scripts from a seed, of calls that are all allowed."""
import functools
import random
import re

DOCUMENT, ELEMENT, TEXT, COMMENT, DOCTYPE, INSTRUCTION, FRAGMENT = range(7)
TEXT_ROOM, ATTRIBUTE_ROOM, CONTENT, IDENTIFIERS, TARGET = range(1, 6)
# The namespaces in the order of their numbers, and what the dump writes before a name.
NUMBERS = ("NONE", "HTML", "SVG", "MATHML", "XLINK", "XML", "XMLNS")
# By the number of a namespace; of any other one the address stands there, in braces.
ELEMENTS, ATTRIBUTES = ("{} ", "", "svg ", "math "), ("", "html ", "svg ", "math ", "xlink ", "xml ", "xmlns ")
ADDRESSES = ("", "http://www.w3.org/1999/xhtml", "http://www.w3.org/2000/svg", "http://www.w3.org/1998/Math/MathML", "http://www.w3.org/1999/xlink",
             "http://www.w3.org/XML/1998/namespace", "http://www.w3.org/2000/xmlns/")


class Trap(Exception):
    pass


class Names:
    """The fixed list, as names/list.lu has it: read from its constants and comments alone, not from its table of places."""

    def __init__(self, text):
        self.by_constant, self.text, self.space = {}, [], []
        kinds = {"attribute": "NONE", "HTML element": "HTML", "SVG element": "SVG", "MathML element": "MATHML"}
        for what, name, constant, n in re.findall(r"/// The (.+?)(?: `([^`]*)`)?(?:, of a document type or an instruction)?\.\npub const (\w+): int = (\d+)\n", text):
            if constant.startswith("IN_") or constant == "COUNT":
                continue
            if int(n) != len(self.text):
                raise SystemExit(f"FAIL names/list.lu: {constant} is out of order")
            self.by_constant[constant] = int(n)
            self.text.append(name)
            self.space.append(kinds.get(what, what.split()[0] if what.endswith(" attribute") else "NONE"))

    def __len__(self):
        return len(self.text)


class Node:
    def __init__(self, n, kind, name=-1, data=b"", at=0):
        self.n, self.kind, self.name, self.data, self.at = n, kind, name, data, at
        self.up, self.kids, self.content, self.host = None, [], None, None
        self.public = self.system = None
        # Its attributes, each a name and the number of a value, and where they stand in the table.
        self.given, self.first, self.room = [], -1, 0
        # How many bytes its text may have where it lies, if it was moved.
        self.text_room = 0
        self.loose = kind != DOCUMENT


class Table:
    """The notes: of each node that has some, by kind; how many were ever needed at once, and how many forks the tree that finds the nodes ever needed."""

    def __init__(self):
        self.chains, self.rows, self.live, self.forks = {}, 0, 0, 0

    def add(self, node, what, fields):
        self.chains.setdefault(node, {})[what] = fields
        self.live += 1
        self.rows = max(self.rows, self.live)
        self.forks = max(self.forks, len(self.chains) - 1)

    def find(self, node, what):
        return self.chains.get(node, {}).get(what)

    def drop(self, node, what):
        if self.find(node, what) is None:
            return False
        del self.chains[node][what]
        if not self.chains[node]:
            del self.chains[node]
        self.live -= 1
        return True


class Document:
    def __init__(self, names, impossible):
        self.names, self.impossible = names, impossible
        self.nodes, self.text, self.changes, self.mode = [Node(0, DOCUMENT)], bytearray(), 0, 0
        self.table, self.spoiled = Table(), None
        # Names that are not in the fixed list, each a namespace and bytes; values; cells of the table of attributes; what was lacked.
        self.others, self.values, self.cells, self.lacked = [], [], 0, {}
        self.fixed = {(NUMBERS.index(names.space[n]), x.encode()): n for n, x in enumerate(names.text)}

    # ---- what every call asks first

    def node(self, n, call):
        if not 0 <= n < len(self.nodes):
            raise Trap(call)
        return self.nodes[n]

    def holder(self, n, call):
        x = self.node(n, call)
        if x.kind not in (DOCUMENT, ELEMENT, FRAGMENT):
            raise Trap(call)
        return x

    def above(self, x):
        """A node and all that are above it, from a fragment on to its template."""
        while x is not None:
            yield x
            x = x.host if x.kind == FRAGMENT else x.up

    def new(self, kind, name=-1, data=b""):
        x = Node(len(self.nodes), kind, name, bytes(data), len(self.text))
        self.text += data
        self.nodes.append(x)
        self.changes += 1
        return x

    def named(self, name, call):
        if not 0 <= name < len(self.names) + len(self.others):
            raise Trap(call)
        return name

    # ---- names, values, attributes

    def space(self, name):
        return NUMBERS.index(self.names.space[name]) if name < len(self.names) else self.others[name - len(self.names)][0]

    def word(self, name):
        return self.names.text[name].encode() if name < len(self.names) else self.others[name - len(self.names)][1]

    def find_name(self, space, data):
        if (space, data) in self.fixed:
            return self.fixed[space, data]
        return len(self.names) + self.others.index((space, data)) if (space, data) in self.others else -1

    def name_of(self, space, data):
        if not (0 <= space < 7 or space >= 16 and space - 16 < len(self.names) + len(self.others) and self.space(space - 16) == 0):
            raise Trap("name_of")
        if self.find_name(space, data) < 0:
            self.others.append((space, data))
            self.text += data
        return self.find_name(space, data)

    def value_of(self, data):
        if data not in self.values:
            self.values.append(data)
            self.text += data
        return self.values.index(data)

    def has(self, n, name, call):
        x = self.node(n, call)
        if x.kind != ELEMENT:
            raise Trap(call)
        self.named(name, call)
        return x, next((i for i, y in enumerate(x.given) if y[0] == name), -1)

    def give(self, x, name, v):
        """Puts an attribute behind the others of an element, which move if there is no room for it."""
        many = len(x.given)
        if not many:
            x.first, self.cells = self.cells, self.cells + 1
        elif x.first + many == self.cells:
            self.cells += 1
        elif x.room <= many:
            x.first, x.room = self.cells, 2 * (many + 1)
            self.cells += x.room
            if self.table.find(x.n, ATTRIBUTE_ROOM) is None:
                self.table.add(x.n, ATTRIBUTE_ROOM, (x.room, 0, 0, 0))
            else:
                self.table.chains[x.n][ATTRIBUTE_ROOM] = (x.room, 0, 0, 0)
        x.given.append([name, v])
        self.changes += 1

    def attribute_add(self, n, name, data):
        x, i = self.has(n, name, "attribute_add")
        if i < 0:
            self.give(x, name, self.value_of(data))
        return i < 0

    def attribute_put(self, n, name, v):
        x, i = self.has(n, name, "attribute_put")
        if not 0 <= v < len(self.values):
            raise Trap("attribute_put")
        if i < 0:
            self.give(x, name, v)
        return i < 0

    def attribute_set(self, n, name, data):
        x, i = self.has(n, name, "attribute_set")
        v = self.value_of(data)
        if i < 0:
            self.give(x, name, v)
        elif x.given[i][1] != v:
            x.given[i][1] = v
            self.changes += 1

    def attribute_drop(self, n, name):
        x, i = self.has(n, name, "attribute_drop")
        if i < 0:
            return False
        del x.given[i]
        if not x.given:
            x.first, x.room = -1, 0
            self.table.drop(n, ATTRIBUTE_ROOM)
        self.changes += 1
        return True

    def lack(self, what, name, n):
        self.node(n, "lack")
        if what < 0:
            raise Trap("lack")
        if name != -1:
            self.named(name, "lack")
        self.lacked.setdefault((what, name), [0, n])[0] += 1

    # ---- text that grows, and whether more fits

    def with_text(self, n, call, kinds):
        x = self.node(n, call)
        if x.kind not in kinds:
            raise Trap(call)
        return x

    def note(self, x, what, a):
        if self.table.find(x.n, what) is None:
            self.table.add(x.n, what, (a, 0, 0, 0))
        else:
            self.table.chains[x.n][what] = (a, 0, 0, 0)

    def text_more(self, n, data):
        x = self.with_text(n, "text_more", (TEXT, COMMENT, INSTRUCTION))
        if not data:
            return
        end, new = x.at + len(x.data), x.data + data
        if end == len(self.text):
            self.text += data
        elif len(new) <= x.text_room:
            self.text[end:end + len(data)] = data
        else:
            x.at, x.text_room = len(self.text), 2 * len(new)
            self.text += new + bytes(len(new))
            self.note(x, TEXT_ROOM, x.text_room)
        x.data = new
        self.changes += 1

    def split(self, n, at):
        x = self.with_text(n, "split", (TEXT,))
        k = at - x.at
        if not 0 <= k <= len(x.data) or k < len(x.data) and x.data[k] & 192 == 128:
            raise Trap("split")
        y = Node(len(self.nodes), TEXT, data=x.data[k:], at=at)
        self.nodes.append(y)
        x.data, x.text_room = x.data[:k], 0
        self.table.drop(n, TEXT_ROOM)
        if x.up:
            x.up.kids.insert(x.up.kids.index(x) + 1, y)
            y.up, y.loose = x.up, False
        self.changes += 1
        return y.n

    def fits(self, nodes, attributes, size, onto):
        x = self.node(onto, "fits")
        if min(nodes, attributes, size) < 0:
            raise Trap("fits")
        most, last = self.impossible, self.impossible // 2 + 1
        cells, letters = attributes, size
        # What ends its table stays there if nothing else can be added to that. Otherwise it may move, and more than once.
        if x.kind == ELEMENT and x.given and attributes and (nodes or x.first + len(x.given) != self.cells):
            cells = 2 * len(x.given) + 4 * attributes
        if x.kind in (TEXT, COMMENT, INSTRUCTION) and x.data and size and (nodes or attributes or x.at + len(x.data) != len(self.text)):
            letters = 2 * len(x.data) + 4 * size
        return (len(self.nodes) + nodes <= most and self.table.rows + 2 * nodes + 2 * (onto != 0) <= most and self.cells + cells <= most and
                len(self.text) + letters <= most and len(self.names) + len(self.others) + attributes <= last and len(self.values) + attributes < last)

    # ---- the calls that change

    def element(self, name):
        return self.new(ELEMENT, self.named(name, "element")).n

    def instruction(self, name, data):
        x = self.new(INSTRUCTION, self.named(name, "instruction"), data)
        self.table.add(x.n, TARGET, (name, 0, 0, 0))
        return x.n

    def doctype(self, name, public, system):
        x = self.new(DOCTYPE, self.named(name, "doctype"))
        x.public, x.system = public, system
        where = []
        for y in (public, system):
            where += [len(self.text), len(y)] if y is not None else [self.impossible, 0]
            self.text += y or b""
        if public is not None or system is not None:
            self.table.add(x.n, IDENTIFIERS, tuple(where))
        return x.n

    def set_mode(self, m):
        if m not in (0, 1, 2):
            raise Trap("set_mode")
        self.changes += m != self.mode
        self.mode = m

    def set_content(self, n, f):
        x, y = self.node(n, "set_content"), self.node(f, "set_content")
        if x.kind != ELEMENT or x.name != self.names.by_constant["TEMPLATE"] or y.kind != FRAGMENT or x.content or y.host or y in self.above(x):
            raise Trap("set_content")
        x.content, y.host = y, x
        self.table.add(n, CONTENT, (f, 0, 0, 0))
        self.changes += 1

    def hung(self, call, top, n, before=None, looks=True):
        t, x = self.holder(top, call), self.node(n, call)
        if not x.loose or x.kind in (DOCUMENT, FRAGMENT):
            raise Trap(call)
        at = len(t.kids)
        if before is not None:
            b = self.node(before, call)
            if b not in t.kids:
                raise Trap(call)
            at = t.kids.index(b)
        if x in self.above(t):
            raise Trap(call)
        t.kids.insert(at, x)
        x.up, x.loose = t, False
        self.changes += 1

    def take_out(self, n):
        x = self.node(n, "take_out")
        if x.loose or x.kind in (DOCUMENT, FRAGMENT):
            raise Trap("take_out")
        x.up.kids.remove(x)
        x.up, x.loose = None, True
        self.changes += 1

    def move_children(self, a, b):
        x, y = self.holder(a, "move_children"), self.holder(b, "move_children")
        if x is y or x.kids and x in self.above(y):
            raise Trap("move_children")
        for z in x.kids:
            z.up = y
        self.changes += bool(x.kids)
        y.kids, x.kids = y.kids + x.kids, []

    # ---- what is asked

    def shown(self, name):
        """A name as the scripts write it: a number of the fixed list, or `+` and which one of the others it is."""
        return name if name < len(self.names) else f"+{name - len(self.names)}"

    def shown_space(self, space):
        return space if space < 16 + len(self.names) else f"^{space - 16 - len(self.names)}"

    def look(self, n):
        x = self.nodes[n]
        mates = x.up.kids if x.up else [x]
        i = mates.index(x)
        name = self.shown(x.name)
        numbers = (x.up.n if x.up else 0, x.kids[0].n if x.kids else 0, x.kids[-1].n if x.kids else 0,
                   mates[i + 1].n if i + 1 < len(mates) else 0, mates[i - 1].n if i else 0, name)
        said = "{} up {} first {} last {} next {} prev {} name {}".format(x.kind, *numbers) + " loose" * x.loose
        return said + (f' "{x.data.decode()}"' if x.kind in (TEXT, COMMENT, INSTRUCTION) else "")

    def order(self, top, over):
        out = []

        def go(x):
            out.append(str(x.n))
            if x.n != over:
                todo.extend(reversed(x.kids))
        todo = [self.nodes[top]]
        while todo:
            go(todo.pop())
        return " ".join(out)

    def designated(self, name, words):
        space = self.space(name)
        return (words[space] if space < len(words) else "{" + (self.word(space - 16).decode() if space >= 16 else ADDRESSES[space]) + "} ") + self.word(name).decode()

    def tree(self, top):
        """The lines of the public tree tests."""
        x, out = self.nodes[top], []
        todo = [(y, 0) for y in reversed(x.kids)] if x.kind in (DOCUMENT, FRAGMENT) else [(x, 0)]
        while todo:
            y, deep = todo.pop()
            if y == "content":
                out.append("| " + "  " * deep + "content\n")
                continue
            name = self.word(y.name).decode() if y.name >= 0 else ""
            line = {ELEMENT: f"<{self.designated(y.name, ELEMENTS) if y.name >= 0 else ''}>", TEXT: f'"{y.data.decode()}"', COMMENT: f"<!-- {y.data.decode()} -->",
                    INSTRUCTION: f"<?{name} {y.data.decode()}?>"}.get(y.kind, "")
            if y.kind == DOCTYPE:
                ids = f' "{(y.public or b"").decode()}" "{(y.system or b"").decode()}"' if y.public or y.system else ""
                line = f"<!DOCTYPE {name}{ids}>"
            out.append("| " + "  " * deep + line + "\n")
            given = [(self.designated(a, ATTRIBUTES), self.values[v].decode()) for a, v in y.given]
            out += ["| " + "  " * (deep + 1) + f'{a}="{v}"\n' for a, v in sorted(given, key=lambda x: x[0].encode("utf-16-be"))]
            todo += [(z, deep + 1) for z in reversed(y.kids)]
            if y.content:
                todo += [(z, deep + 2) for z in reversed(y.content.kids)] + [("content", deep + 1)]
        return "".join(out)


def broken(d):
    """What a spoiled document breaks: only the kinds of spoiling that the rows use."""
    return f"broken {d.spoiled}" if d.spoiled else "sound"


def answers(script, names, impossible):
    """Every line that the script makes the program print; the last may be a Trap."""
    out = []
    try:
        for line in run(script, names, impossible):
            out.append(line)
    except Trap as e:
        out.append(e)
    return out


def numbers(words, names):
    """The words of a call, each as a number if it is one."""
    return [int(x) if re.fullmatch(r"-?\d+", x) else int(x[1:]) + len(names) + 16 * (x[0] == "^") if re.fullmatch(r"[+^]\d+", x) else x for x in words]


CHANGES = ("name_of", "add", "put", "set", "drop", "value_of", "lack")


def given(d, call, v, data):
    """The calls on names, values, attributes and lacks that may change a document; what each answers, if something."""
    if call == "name_of":
        return d.shown(d.name_of(v[0], data))
    if call == "value_of":
        return d.value_of(data)
    if call == "add":
        return str(d.attribute_add(v[0], v[1], data)).lower()
    if call == "put":
        return str(d.attribute_put(v[0], v[1], v[2])).lower()
    if call == "drop":
        return str(d.attribute_drop(v[0], v[1])).lower()
    return d.attribute_set(v[0], v[1], data) if call == "set" else d.lack(v[0], v[1], v[2])


def run(script, names, impossible):
    d, each = Document(names, impossible), False
    for line in script:
        if line == "new":
            d, each = Document(names, impossible), False
            continue
        if line == "each":
            each = True
            continue
        # The model has no builders: whichever is used, the answers are the same.
        if line in ("builder", "other"):
            continue
        # A guess changes no answer.
        if line.startswith("with "):
            d, each = Document(names, impossible), False
            continue
        w = line.split()
        v = numbers(w[1:], names)
        data = line.partition(":")[2].encode()
        changes = True
        if w[0] == "element":
            yield str(d.element(v[0]))
        elif w[0] in ("text", "comment"):
            yield str(d.new(TEXT if w[0] == "text" else COMMENT, -1, data).n)
        elif w[0] == "instruction":
            yield str(d.instruction(v[0], data))
        elif w[0] == "doctype":
            yield str(d.doctype(v[0], *(None if x == "-" else x[1:].encode() for x in w[2:])))
        elif w[0] == "fragment":
            yield str(d.new(FRAGMENT).n)
        elif w[0] == "append":
            d.hung("append", *v)
        elif w[0] == "insert":
            d.hung("insert", *v)
        elif w[0] == "hang":
            d.hung("hang", v[0], v[1], v[2] or None)
        elif w[0] in ("set_mode", "set_content", "take_out", "move_children"):
            getattr(d, w[0])(*v)
        elif w[0] == "note_add":
            d.table.add(v[0], v[1], tuple(v[2:]))
        elif w[0] == "note_drop":
            yield str(d.table.drop(v[0], v[1])).lower()
        elif w[0] == "text_more":
            d.text_more(v[0], data)
        elif w[0] == "split":
            yield str(d.split(v[0], v[1]))
        elif w[0] in CHANGES:
            answer = given(d, w[0], v, data)
            if answer is not None:
                yield str(answer)
        else:
            changes = False
            yield from asked(d, w[0], v, data)
        if changes and each:
            yield f"  {d.changes} {broken(d)}"


def asked(d, call, v, data):
    x = d.nodes[v[0]] if v and isinstance(v[0], int) and 0 <= v[0] < len(d.nodes) else None
    if call in ("look", "name", "element_name", "text_from", "text_to", "up", "kind", "content", "host", "public_id", "system_id", "dump", "order", "first_attribute", "attribute", "attributes") and x is None:
        raise Trap("")
    if call == "about":
        yield f"{len(d.nodes)} nodes, mode {d.mode}, {d.changes} changes"
    elif call == "look":
        yield d.look(v[0])
    elif call in ("name", "element_name"):
        if call == "element_name" and x.kind != ELEMENT:
            raise Trap(call)
        yield str(d.shown(x.name))
    elif call in ("text_from", "text_to"):
        if x.kind not in (TEXT, COMMENT, INSTRUCTION):
            raise Trap(call)
        yield str(x.at + (len(x.data) if call == "text_to" else 0))
    elif call in ("up", "kind"):
        yield str(x.kind if call == "kind" else x.up.n if x.up else 0)
    elif call in ("content", "host"):
        y = getattr(x, call)
        yield str(y.n if y else 0)
    elif call in ("public_id", "system_id"):
        if x.kind != DOCTYPE:
            raise Trap(call)
        y = getattr(x, call[:-3])
        yield "absent" if y is None else f'"{y.decode()}"'
    elif call == "name_text":
        if not 0 <= v[0] < len(d.names) + len(d.others):
            raise Trap("")
        yield f'{d.shown_space(d.space(v[0]))} "{d.word(v[0]).decode()}"'
    elif call == "namespace_of":
        yield str(ADDRESSES.index(data.decode()) if data.decode() in ADDRESSES else -1)
    elif call in ("find_name", "find_with"):
        yield str(d.shown(d.find_name(v[0], data)))
    elif call == "first_attribute":
        yield str(x.first)
    elif call == "attribute":
        yield str(next((y[1] for y in x.given if y[0] == v[1]), -1))
    elif call == "attributes":
        yield " ".join(f'{d.shown(a)}={b}' for a, b in x.given) or "none"
    elif call in ("value", "value_is"):
        if not 0 <= v[0] < len(d.values):
            raise Trap("")
        yield f'"{d.values[v[0]].decode()}"' if call == "value" else str(d.values[v[0]] == data).lower()
    elif call == "fits":
        yield str(d.fits(*v)).lower()
    elif call == "guess":
        attributes = v[4] + v[4] // 3 + 4
        yield f"{2 * v[0] + v[1] + 8} {attributes} {attributes // 3 + 16} {(v[3] + 3 * v[2] // 8) * 33 // 32 + 256}"
    elif call == "lacks":
        yield str(len(d.lacked))
    elif call == "lack_at":
        if not 0 <= v[0] < len(d.lacked):
            raise Trap("")
        (what, name), (count, first) = list(d.lacked.items())[v[0]]
        yield f"{what} {d.shown(name)} {count} {first}"
    elif call == "order":
        yield d.order(v[0], v[1] if len(v) > 1 else -1)
    elif call == "dump":
        text = d.tree(v[0])
        yield from text.split("\n")[:-1]
        yield f"({len(text.encode())} bytes)"
    elif call == "note":
        got = d.table.find(v[0], v[1])
        yield "none" if got is None else " ".join(map(str, got))
    elif call == "notes":
        yield f"{d.table.live} in use, {d.table.rows} made, {d.table.forks} entries"
    elif call == "check":
        yield broken(d)
    elif call == "spoil":
        d.spoiled = "by hand"
    else:
        raise SystemExit(f"FAIL the model has no call {call}")


def dearest(has, more, behind, single=False, way=False):
    """The most that a table grows by when `more` places are added to it, some to a run of `has` and the others to new ones, in any order and in any pieces, or one by
    one if `single`; `behind` says whether something stands behind the run from the beginning. With `way` it answers the pieces, those of others below 0."""
    @functools.lru_cache(None)
    def go(size, room, behind, left):
        if not left:
            return 0, ()
        best = (-1, ())
        for p in range(1, 2 if single else left + 1):
            new = size + p
            if not behind and size >= room:
                cost, then = p, go(new, room, False, left - p)
            elif new <= room:
                cost, then = 0, go(new, room, behind, left - p)
            else:
                cost, then = 2 * new, go(new, 2 * new, False, left - p)
            other = go(size, room, True, left - p)
            best = max(best, (cost + then[0], (p, *then[1])), (p + other[0], (-p, *other[1])), key=lambda x: x[0])
        return best
    return go(has, 0, behind, more)[way]


def chains(seed, count, names, longest=60):
    """Random scripts: each a document of its own, grown, changed, and looked at in every way after every few calls."""
    r, out = random.Random(seed), []
    template = names.by_constant["TEMPLATE"]
    pick = [names.by_constant[x] for x in ("P", "Q", "B", "TEMPLATE", "TEMPLATE", "SVG_SVG", "SVG_FOREIGN_OBJECT", "MATH_MI")]
    words = ["", "a", "é", "two words", "€ 5", "\U0001f600", '"<&>']
    for _ in range(count):
        d, script = Document(names, 1), ["new", "each"]

        def do(line):
            script.append(line)
            for _ in run_one(d, line):
                pass
        # Every tenth chain or so is about the attributes of few elements, which get many of them.
        many = r.random() < 0.1
        if many:
            do(f"element {pick[0]}")
            do(f"element {pick[1]}")
            for i in range(24):
                do(f"name_of 0 :n{i}")
        for _ in range(r.randint(60, 160) if many else r.randint(1, longest)):
            if not many and r.random() < 0.02:
                for does in promised(r, d):
                    do(does)
                continue
            if not many and r.random() < 0.12:
                does = grown(r, d, words)
                if does:
                    do(does)
                continue
            loose = [x for x in d.nodes if x.loose and x.kind != FRAGMENT]
            inside = [x for x in d.nodes if not x.loose and x.kind != DOCUMENT]
            tops = [x for x in d.nodes if x.kind in (DOCUMENT, ELEMENT, FRAGMENT)]
            what = r.choice((0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, r.random())) if many else r.random()
            if what < 0.30:
                do(r.choice([f"element {r.choice(pick)}"] * 5 + [f"text :{r.choice(words)}"] * 3 + [f"comment :{r.choice(words)}", "fragment", f"instruction {names.by_constant['XML_STYLESHEET']} :{r.choice(words)}",
                             f"doctype {r.choice([names.by_constant['DOCTYPE_HTML'], names.by_constant['EMPTY']])} {r.choice(['-', '=', '=p'])} {r.choice(['-', '=', '=s'])}"]))
            elif what < 0.50:
                does = attributed(r, d, names)
                if does:
                    do(does)
            elif what < 0.76 and loose:
                x = r.choice(loose)
                may = [t for t in tops if x not in d.above(t)]
                if may:
                    t = r.choice(may)
                    b = r.choice(t.kids).n if t.kids and r.random() < 0.5 else 0
                    do(r.choice([f"insert {t.n} {x.n} {b}" if b else f"append {t.n} {x.n}", f"hang {t.n} {x.n} {b}"]))
            elif what < 0.83 and inside:
                do(f"take_out {r.choice(inside).n}")
            elif what < 0.89:
                a = r.choice(tops)
                may = [t for t in tops if t is not a and not (a.kids and a in d.above(t))]
                if may:
                    do(f"move_children {a.n} {r.choice(may).n}")
            elif what < 0.93:
                x, note = r.choice(d.nodes), r.choice((7, 6))
                do(f"note_add {x.n} {note} {r.randint(0, 9)} {r.randint(0, 9)} 0 {len(script)}" if d.table.find(x.n, note) is None else f"note_drop {x.n} {note}")
            elif what < 0.97:
                empty = [x for x in d.nodes if x.name == template and x.kind == ELEMENT and not x.content]
                free = [f for f in d.nodes if f.kind == FRAGMENT and not f.host]
                may = [(x, f) for x in empty for f in free if f not in d.above(x)]
                if may:
                    x, f = r.choice(may)
                    do(f"set_content {x.n} {f.n}")
            else:
                do(f"set_mode {r.randint(0, 2)}")
        script.append("about")
        elements = [x for x in d.nodes if x.kind == ELEMENT]
        script += [f"{y} {x.n}" for x in elements for y in ("attributes", "first_attribute")] + [f"value {v}" for v in range(len(d.values))]
        script += [f"name_text +{n}" for n in range(len(d.others))] + ["lacks"] + [f"lack_at {i}" for i in range(len(d.lacked))]
        script += [f"look {x.n}" for x in d.nodes]
        script += [f"content {x.n}" for x in d.nodes if x.name == template] + [f"host {x.n}" for x in d.nodes if x.kind == FRAGMENT]
        script += [f"{y} {x.n}" for x in d.nodes if x.kind == DOCTYPE for y in ("public_id", "system_id")]
        script += [f"note {x.n} {y}" for x in d.nodes for y in (TEXT_ROOM, ATTRIBUTE_ROOM, 6, 7)]
        roots = [x for x in d.nodes if x.up is None]
        script += [f"{y} {x.n}" for x in roots for y in ("order", "dump")]
        some = r.choice(d.nodes)
        script += [f"order {some.n} {r.choice(d.nodes).n}", f"dump {some.n}", "notes"]
        out.append(script)
    return out


def promised(r, d):
    """After a yes: all that was asked for, in the order that takes the most. Calls for a text that is there already and for new ones."""
    texts = [x for x in d.nodes if x.kind in (TEXT, COMMENT, INSTRUCTION) and x.data]
    if not texts:
        return
    x, more = r.choice(texts), r.randint(1, 12)
    has, before = len(x.data), len(d.text)
    yield f"fits {more} 0 {more} {x.n}"
    for p in dearest(has, more, x.at + has != before, way=True):
        yield f"text_more {x.n} :{'b' * p}" if p > 0 else f"text :{'c' * -p}"
    if len(d.text) - before > 2 * has + 4 * more:
        raise SystemExit(f"FAIL {has} bytes that got {more} more took {len(d.text) - before}")


def grown(r, d, words):
    """A random call that lets a text grow or parts it, or asks what fits, near the edge or far from it; or nothing."""
    texts = [x for x in d.nodes if x.kind in (TEXT, COMMENT, INSTRUCTION)]
    if r.random() < 0.2 or not texts:
        near = lambda: r.choice((0, 1, r.randint(0, 40), f"~{r.randint(0, 200)}", f"${r.randint(0, 700)}"))  # noqa: E731
        asked = [0, 0, 0]
        asked[r.randrange(3)] = near()
        return f"fits {asked[0]} {asked[1]} {asked[2]} {r.choice(d.nodes).n}"
    x = r.choice(texts[:3]) if r.random() < 0.6 else r.choice(texts)
    if r.random() < 0.7 or x.kind != TEXT:
        return f"text_more {x.n} :{r.choice(words)}"
    places = [k for k in range(len(x.data) + 1) if k == len(x.data) or x.data[k] & 192 != 128]
    return f"split {x.n} {x.at + r.choice(places)}"


def attributed(r, d, names):
    """A random call on names, values, attributes or lacks, most of them on one element, so that some get many; or nothing."""
    elements = [x for x in d.nodes if x.kind == ELEMENT]
    fixed = [names.by_constant[x] for x in ("AT_CLASS", "AT_ID", "AT_HREF", "XLINK_HREF", "XML_LANG")]
    known = fixed + [f"+{i}" for i in range(len(d.others))]
    words = ["", "x", "y", "two words", "é", "\U0001f600"]
    what = r.random()
    if what < 0.22:
        plain = [f"^{i}" for i, x in enumerate(d.others) if x[0] == 0]
        space = r.choice([0, 0, 0, 1, 2, 4] + plain[:2])
        return f"name_of {space} :{r.choice(['class', 'href', 'data-a', 'data-b', 'x', 'y', 'z', 'é', chr(0xff21), chr(0x1d538), 'urn:a'] + [f'n{i}' for i in range(12)])}"
    if what < 0.26:
        return f"value_of :{r.choice(words)}"
    if what < 0.31:
        return r.choice(("builder", "other", "other"))
    if what < 0.34:
        return f"lack {r.randint(0, 2)} {r.choice(known[:4] + [-1])} {r.choice(d.nodes).n}"
    if not elements:
        return None
    x, name = elements[0] if r.random() < 0.6 else r.choice(elements), r.choice(known)
    if what < 0.78:
        return f"put {x.n} {name} {r.randrange(len(d.values))}" if d.values and r.random() < 0.5 else f"add {x.n} {name} :{r.choice(words)}"
    if what < 0.95 or not x.given:
        return f"set {x.n} {name} :{r.choice(words)}"
    return f"drop {x.n} {d.shown(r.choice(x.given)[0])}"


def run_one(d, line):
    """One changing call on a document that is there already."""
    w = line.split()
    v = numbers(w[1:], d.names)
    data = line.partition(":")[2].encode()
    if w[0] in ("text", "comment"):
        d.new(TEXT if w[0] == "text" else COMMENT, -1, data)
    elif w[0] == "fragment":
        d.new(FRAGMENT)
    elif w[0] == "instruction":
        d.instruction(v[0], data)
    elif w[0] == "doctype":
        d.doctype(v[0], *(None if x == "-" else x[1:].encode() for x in w[2:]))
    elif w[0] in ("append", "insert"):
        d.hung(w[0], *v)
    elif w[0] == "hang":
        d.hung("hang", v[0], v[1], v[2] or None)
    elif w[0] == "note_add":
        d.table.add(v[0], v[1], tuple(v[2:]))
    elif w[0] == "note_drop":
        d.table.drop(v[0], v[1])
    elif w[0] == "text_more":
        d.text_more(v[0], data)
    elif w[0] == "fits":
        return ()
    elif w[0] in CHANGES:
        given(d, w[0], v, data)
    elif w[0] not in ("builder", "other"):
        getattr(d, w[0])(*v)
    return ()
