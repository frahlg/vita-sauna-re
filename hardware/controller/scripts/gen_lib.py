
from __future__ import annotations
import re
from pathlib import Path

SYM_DIR = Path("/usr/share/kicad/symbols")

def extract_symbol(lib_path: Path, name: str, seen: set[str] | None = None, lib_name: str | None = None) -> str:
    seen = seen if seen is not None else set()
    key = (str(lib_path), name)
    if key in seen:
        return ""
    seen.add(key)
    lib_name = lib_name or lib_path.stem
    text = lib_path.read_text()
    needle = "\t(symbol \"%s\"" % name
    i = text.find(needle)
    if i < 0:
        raise SystemExit("symbol %s not in %s" % (name, lib_path))
    start = text.find("(", i)
    depth = 0
    for j, ch in enumerate(text[start:], start):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                block = text[start:j + 1]
                break
    else:
        raise SystemExit("unbalanced symbol %s" % name)
    # Prefix only the top-level symbol name, not unit sub-symbols.
    if not block.startswith('(symbol "%s"' % name):
        raise SystemExit("unexpected symbol header for %s" % name)
    block = '(symbol "%s:%s"' % (lib_name, name) + block[len('(symbol "%s"' % name):]
    # KiCad embedded lib_symbols cannot reliably use (extends ...); flatten instead.
    m = re.search(r'\(extends "([^"]+)"\)', block)
    if m:
        parent_name = m.group(1)
        parent_block = extract_symbol(lib_path, parent_name, seen=set(), lib_name=lib_name)
        # extract_symbol prefixes the parent as lib:parent_name
        parent_block = parent_block.replace('(symbol "%s:%s"' % (lib_name, parent_name), '(symbol "%s:%s"' % (lib_name, name), 1)
        parent_block = parent_block.replace('(symbol "%s_' % parent_name, '(symbol "%s_' % name)
        # Drop the derived (extends) block; copy parent properties we care about (Value).
        parent_block = re.sub(r'\(property "Value" "[^"]+"', '(property "Value" "%s"' % name, parent_block, count=1)
        return parent_block
    return block

def pin_coords(lib_path: Path, name: str):
    block = extract_symbol(lib_path, name)
    coords = {}
    for m in re.finditer(
        r'\(pin \w+ \w+\s+\(at ([0-9.-]+) ([0-9.-]+) ([0-9]+)\)[\s\S]*?\(number "([^"]+)"',
        block,
    ):
        coords[m.group(4)] = (float(m.group(1)), float(m.group(2)), int(m.group(3)))
    return coords
