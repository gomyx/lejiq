"""lejiq - ring winding for geographic coordinates, in Python"""
import re
import sys

NAME = "lejiq"
NOUN = "point"


def split_units(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


def _pair(unit):
    parts = [tok for tok in re.split(r"[,\s;]+", unit.strip()) if tok]
    if len(parts) != 2:
        return None
    try:
        return float(parts[0]), float(parts[1])
    except ValueError:
        return None


def _fmt(value):
    return ("%.6f" % value).rstrip("0").rstrip(".")


def check_unparsed(unit, n, units):
    if _pair(unit) is None:
        return "%r is not a 'latitude,longitude' pair of decimal numbers" % unit
    return None


def _signed_area(units):
    pts = [_pair(u) for u in units]
    if None in pts or len(pts) < 3:
        return 0.0
    # x is longitude, y is latitude; positive area means counterclockwise
    return sum(a[1] * b[0] - b[1] * a[0] for a, b in zip(pts, pts[1:] + pts[:1])) / 2


def check_ring_winding(unit, n, units):
    if n == 0 and _signed_area(units) < 0:
        return "ring of %d points winds clockwise; RFC 7946 wants exterior rings counterclockwise" % len(units)
    return None


def fix_ring_winding(units):
    return units[::-1] if _signed_area(units) < 0 else units


def _key(unit):
    pt = _pair(unit)
    return None if pt is None else (round(pt[0], 6), round(pt[1], 6))


def check_point_dedupe(unit, n, units):
    key = _key(unit)
    if key is None:
        return None
    for earlier in range(n):
        if _key(units[earlier]) == key:
            return "same coordinates as point #%d (rounded to 6 decimals)" % (earlier + 1)
    return None


def fix_point_dedupe(units):
    seen, out = set(), []
    for unit in units:
        key = _key(unit)
        if key is not None and key in seen:
            continue
        seen.add(key)
        out.append(unit)
    return out


RULES = [
    ("unparsed_point", check_unparsed),
    ("ring_winding", check_ring_winding),
    ("point_dedupe", check_point_dedupe),
]


def read_source(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def run(args: list[str]) -> int:
    paths = []
    for arg in args:
        if arg.startswith("-"):
            print("%s: unknown option %s" % (NAME, arg), file=sys.stderr)
            return 2
        paths.append(arg)
    if len(paths) != 1:
        print("usage: lejiq [options] <file>", file=sys.stderr)
        return 2
    try:
        text = read_source(paths[0])
    except OSError as exc:
        print("%s: cannot read %s: %s" % (NAME, paths[0], exc.strerror or exc), file=sys.stderr)
        return 2
    units = split_units(text)
    found = 0
    for n, unit in enumerate(units):
        for rule_id, check in RULES:
            message = check(unit, n, units)
            if message:
                found += 1
                print("%s [note] %s #%d: %s" % (NAME, NOUN, n + 1, message))
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1:]))
