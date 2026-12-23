#!/usr/bin/env python3
"""ganes: report what changed between two versions of a config file."""
import argparse
import configparser
import json
import re
import sys

try:
    import tomllib
except ImportError:  # Python 3.10
    tomllib = None

SECRET = re.compile(r"password|passwd|secret|token|api_?key|private_?key", re.I)


def load(path, forced=None):
    kind = forced or path.rsplit(".", 1)[-1].lower()
    with open(path, encoding="utf-8-sig") as fh:
        text = fh.read()
    if kind == "json":
        return json.loads(text)
    if kind == "toml":
        if tomllib is None:
            raise ValueError("TOML needs Python 3.11 or newer")
        return tomllib.loads(text)
    if kind in ("ini", "cfg", "conf"):
        cp = configparser.ConfigParser(interpolation=None)
        cp.optionxform = str
        cp.read_string(text)
        data = {s: dict(cp[s]) for s in cp.sections()}
        if cp.defaults():
            data["DEFAULT"] = dict(cp.defaults())
        return data
    raise ValueError(f"unknown format {kind!r}; use --format json, toml or ini")


def flatten(value, prefix="", out=None):
    """Turn nested data into {dotted.path: leaf}. Lists are indexed."""
    out = {} if out is None else out
    if isinstance(value, dict) and value:
        for key, child in value.items():
            name = str(key)
            if "." in name or "[" in name:
                name = json.dumps(name)
            flatten(child, f"{prefix}.{name}" if prefix else name, out)
    elif isinstance(value, list) and value:
        for index, child in enumerate(value):
            flatten(child, f"{prefix}[{index}]", out)
    else:
        out[prefix or "(root)"] = value
    return out


def show(value):
    return json.dumps(value, default=str, ensure_ascii=False)


def diff(old, new):
    changes = []
    for path in old.keys() | new.keys():
        if path not in new:
            changes.append((path, "removed", old[path], None))
        elif path not in old:
            changes.append((path, "added", None, new[path]))
        elif type(old[path]) is not type(new[path]) or old[path] != new[path]:
            changes.append((path, "changed", old[path], new[path]))
    return sorted(changes, key=lambda c: c[0])


def main():
    ap = argparse.ArgumentParser(prog="confdiff.py", description="Report changes between two config versions.")
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--format", choices=["json", "toml", "ini"])
    ap.add_argument("--ignore", action="append", default=[], metavar="REGEX", help="skip matching paths")
    ap.add_argument("--show-secrets", action="store_true")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args()
    try:
        old, new = (flatten(load(p, args.format)) for p in (args.old, args.new))
        ignored = [re.compile(p) for p in args.ignore]
    except (OSError, ValueError, configparser.Error, re.error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    changes = [c for c in diff(old, new) if not any(r.search(c[0]) for r in ignored)]
    if not args.show_secrets:
        hide = lambda v: None if v is None else "***"
        changes = [(p, k, hide(a), hide(b)) if SECRET.search(p) else (p, k, a, b) for p, k, a, b in changes]
    if args.json:
        rows = []
        for path, kind, before, after in changes:
            row = {"path": path, "change": kind}
            if kind != "added":
                row["old"] = before
            if kind != "removed":
                row["new"] = after
            rows.append(row)
        print(json.dumps(rows, indent=2, default=str))
    else:
        for path, kind, before, after in changes:
            if kind == "added":
                print(f"+ {path} = {show(after)}")
            elif kind == "removed":
                print(f"- {path} = {show(before)}")
            else:
                print(f"~ {path}: {show(before)} -> {show(after)}")
        counts = {k: sum(c[1] == k for c in changes) for k in ("added", "removed", "changed")}
        print(", ".join(f"{n} {k}" for k, n in counts.items()))
    return 1 if changes else 0


if __name__ == "__main__":
    sys.exit(main())
