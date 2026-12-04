"""Synthetic detached representation study; not a hostile-input sandbox."""
import base64
import sqlite3
import xml.etree.ElementTree as ET
from .canonical import loads, normalize, bytes_
from .verified_bytes import verify_chunks

MAX_ROWS = 4096
MAX_DEPTH = 64
MAX_NODES = 100000
MAX_LINE = 65536

class DecodeRejected(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise DecodeRejected(reason)


def finish(meta, records, events):
    require(type(meta) is dict and len(records) + len(events) <= MAX_ROWS, "BUNDLE_SHAPE")
    seen = set()
    for row in records:
        require(type(row) is dict and set(row) == {"key", "value"}, "RECORD_SHAPE")
        key = row["key"]
        require(type(key) is str and bool(key) and key not in seen, "RECORD_KEY")
        seen.add(key)
    require(all(type(e) is dict for e in events), "EVENT_SHAPE")
    out = normalize(dict(meta=meta, records=records, events=events))
    pending = [(out, 0)]
    count = 0
    while pending:
        obj, depth = pending.pop()
        count += 1
        require(count <= MAX_NODES and depth <= MAX_DEPTH, "VALUE_BUDGET")
        if type(obj) is dict:
            pending.extend((v, depth+1) for v in obj.values())
        elif type(obj) is list:
            pending.extend((v, depth+1) for v in obj)
    bytes_(out)  # refuse non-UTF-8-encodable values, including lone surrogates
    return out


def jsonl(data):
    require(data.endswith(b"\n"), "JSONL_TERMINATION")
    lines = data[:-1].split(b"\n")
    require(len(lines) <= MAX_ROWS+1, "ROW_BUDGET")
    records, events = [], []
    meta = None
    for i, line in enumerate(lines):
        require(0 < len(line) <= MAX_LINE, "LINE_BUDGET")
        row = loads(line.decode("utf-8", errors="strict"))
        require(type(row) is dict, "ROW_SHAPE")
        kind = row.get("kind")
        if i == 0 and kind == "meta" and set(row) == {"kind", "value"}:
            meta = row["value"]
        elif kind == "record" and set(row) == {"kind", "key", "value"} and not events:
            records.append(dict(key=row["key"], value=row["value"]))
        elif kind == "event" and set(row) == {"kind", "value"}:
            events.append(row["value"])
        else:
            raise DecodeRejected("ROW_ORDER_OR_SHAPE")
    return finish(meta, records, events)


class BoundedTree(ET.TreeBuilder):
    def __init__(self):
        super().__init__()
        self.depth = self.nodes = 0

    def start(self, tag, attrs):
        self.depth += 1
        self.nodes += 1
        require(self.depth <= MAX_DEPTH and self.nodes <= MAX_NODES, "XML_BUDGET")
        return super().start(tag, attrs)

    def end(self, tag):
        self.depth -= 1
        return super().end(tag)

    def doctype(self, name, pubid, system):
        raise DecodeRejected("XML_DTD")


def shape(node, tag, attrs=None, children=None):
    require(node.tag == tag and node.attrib == ({} if attrs is None else attrs), "XML_SHAPE")
    if children is not None:
        require([n.tag for n in node] == children, "XML_CHILDREN")
    if len(node):
        require(not (node.text or "").strip(), "XML_MIXED_TEXT")
        require(all(not (n.tail or "").strip() for n in node), "XML_MIXED_TEXT")


def text64(node, tag):
    shape(node, tag, {"encoding": "base64-utf8"}, [])
    return base64.b64decode((node.text or "").encode("ascii"), validate=True).decode("utf-8")


def value(wrapper, tag):
    shape(wrapper, tag)
    require(len(wrapper) == 1 and not (wrapper.text or "").strip(), "XML_VALUE")
    node = wrapper[0]
    kind = node.tag
    if kind == "str":
        return text64(node, "str")
    shape(node, kind)
    if kind == "array":
        require(not (node.text or "").strip(), "XML_MIXED_TEXT")
        return [value(item, "item") for item in node]
    if kind == "object":
        require(not (node.text or "").strip(), "XML_MIXED_TEXT")
        out = {}
        for member in node:
            shape(member, "member", children=["key", "value"])
            key = normalize(text64(member[0], "key"))
            require(key not in out, "XML_DUPLICATE_KEY")
            out[key] = value(member[1], "value")
        return out
    require(not len(node), "XML_SCALAR_CHILDREN")
    if kind == "null" and not (node.text or "").strip(): return None
    if kind == "bool" and node.text in ("true", "false"): return node.text == "true"
    if kind == "int" and node.text is not None:
        number = int(node.text)
        require(str(number) == node.text, "XML_INTEGER")
        return normalize(number)
    raise DecodeRejected("XML_SCALAR")


def xml(data):
    # Parse UTF-8 text only; the target refuses DTDs before entity declarations.
    root = ET.fromstring(data.decode("utf-8", errors="strict"), parser=ET.XMLParser(target=BoundedTree()))
    shape(root, "durable-workspace-snapshot", {"format": "DWSK-XML-1"}, ["meta", "records", "events"])
    meta, rows, events = root
    shape(rows, "records"); shape(events, "events")
    require(not (rows.text or "").strip() and not (events.text or "").strip(), "XML_MIXED_TEXT")
    require(len(rows)+len(events) <= MAX_ROWS, "ROW_BUDGET")
    records = []
    for row in rows:
        shape(row, "record", children=["key", "value"])
        records.append(dict(key=normalize(text64(row[0], "key")), value=value(row[1], "value")))
    return finish(value(meta, "meta"), records, [value(e, "event") for e in events])


SCHEMA = {
    "meta": "CREATE TABLE meta(key TEXT PRIMARY KEY, value_json TEXT NOT NULL)",
    "records": "CREATE TABLE records(key TEXT PRIMARY KEY, value_json TEXT NOT NULL)",
    "events": "CREATE TABLE events(seq INTEGER PRIMARY KEY, event_json TEXT NOT NULL)",
}


def sqlite_image(data):
    require(len(data) >= 100 and data[:16] == b"SQLite format 3\x00" and data[18:20] == b"\x01\x01", "SQLITE_IMAGE_PROFILE")
    require(hasattr(sqlite3.Connection, "deserialize"), "SQLITE_CAPABILITY")
    conn = sqlite3.connect(":memory:")
    try:
        conn.deserialize(data)
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("PRAGMA query_only=ON")
        require(conn.execute("PRAGMA trusted_schema").fetchone() == (0,) and conn.execute("PRAGMA query_only").fetchone() == (1,), "SQLITE_CAPABILITY")
        schema = conn.execute("SELECT type,name,tbl_name,sql FROM sqlite_schema ORDER BY name").fetchall()
        expected = [("table", n, n, s) for n, s in SCHEMA.items()]
        expected += [("index", "sqlite_autoindex_"+n+"_1", n, None) for n in ("meta", "records")]
        require(schema == sorted(expected, key=lambda row: row[1]), "SQLITE_SCHEMA")
        require(conn.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "SQLITE_INTEGRITY")
        m = conn.execute("SELECT key,value_json FROM meta ORDER BY key LIMIT ?", (MAX_ROWS+1,)).fetchall()
        r = conn.execute("SELECT key,value_json FROM records ORDER BY key LIMIT ?", (MAX_ROWS+1,)).fetchall()
        e = conn.execute("SELECT seq,event_json FROM events ORDER BY seq LIMIT ?", (MAX_ROWS+1,)).fetchall()
        require(len(m)+len(r)+len(e) <= MAX_ROWS, "ROW_BUDGET")
        meta = {}
        for key, raw in m:
            require(type(key) is str and type(raw) is str, "SQLITE_TYPE")
            key = normalize(key)
            require(key not in meta, "SQLITE_DUPLICATE_META")
            meta[key] = loads(raw)
        records = []
        for key, raw in r:
            require(type(key) is str and type(raw) is str, "SQLITE_TYPE")
            records.append(dict(key=normalize(key), value=loads(raw)))
        events = []
        for seq, raw in e:
            require(type(seq) is int and type(raw) is str, "SQLITE_TYPE")
            event = loads(raw)
            require(type(event) is dict and type(event.get("seq")) is int and event["seq"] == seq, "SQLITE_EVENT_SEQUENCE")
            events.append(event)
        return finish(meta, records, events)
    finally:
        conn.close()


def decode(kind, chunks, *, expected_size, expected_sha256):
    require(type(kind) is str and kind in ("jsonl", "xml", "sqlite"), "FORMAT_NOT_ADMITTED")
    data = verify_chunks(chunks, expected_size=expected_size, expected_sha256=expected_sha256)
    try:
        return {"jsonl": jsonl, "xml": xml, "sqlite": sqlite_image}[kind](data)
    except DecodeRejected:
        raise
    except (ValueError, TypeError, RecursionError, ET.ParseError, sqlite3.Error) as exc:
        raise DecodeRejected("DECODE_REFUSED") from exc
