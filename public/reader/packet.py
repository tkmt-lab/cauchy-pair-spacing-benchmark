"""Offline command line interface for the numerical packet."""
import argparse
import csv
import hashlib
import re
import sys
from fractions import Fraction
from pathlib import Path

from calculations import compute, validate_inputs
from schema import check_documents

MODES = {
    "reader": {"reader.tsv"},
    "numbers": {"numbers.tsv", "sections.tsv"},
    "edition": {"edition.tsv"},
}
INPUTS = {"answers.json", "claims.json", "data/cells.tsv", "data/sources.tsv"}
MANIFEST = "data/inputs.tsv"


def compare_names(expected, found, label):
    if set(found) != set(expected):
        missing = sorted(set(expected) - set(found))
        extra = sorted(set(found) - set(expected))
        raise ValueError(f"{label}: missing={missing}, extra={extra}")


def hashes(tree):
    path = tree / MANIFEST
    lines = path.read_text(encoding="utf-8").splitlines()
    if len(lines) < 2 or lines[0] != "path\tsha256":
        raise ValueError("inputs.tsv: expected header and data rows")
    registered = {}
    for i, line in enumerate(lines[1:], 2):
        fields = line.split("\t")
        if len(fields) != 2 or fields[0] not in INPUTS:
            raise ValueError(f"inputs.tsv:{i}: invalid or unregistered input")
        name, digest = fields
        if name in registered or not re.fullmatch("[a-f0-9]{64}", digest):
            raise ValueError(f"inputs.tsv:{i}: duplicate key or invalid digest")
        registered[name] = digest
    compare_names(INPUTS, registered, MANIFEST)
    return registered


def check_inputs(tree):
    if (tree / "data").is_symlink() or not (tree / "data").is_dir():
        raise ValueError("data: expected a directory")
    names = [p.relative_to(tree).as_posix() for p in (tree / "data").iterdir()]
    compare_names({p for p in INPUTS if p.startswith("data/")} | {MANIFEST}, names, "data")
    for name in sorted(INPUTS | {MANIFEST}):
        if (tree / name).is_symlink() or not (tree / name).is_file():
            raise ValueError(f"{name}: expected a regular file")
    registered = hashes(tree)
    answers = check_documents(tree)
    validate_inputs(tree)
    for name, expected in registered.items():
        if hashlib.sha256((tree / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"{name}: input fingerprint differs")
    return answers


def compare_baseline(table, answer):
    rows = table.decode("utf-8").splitlines()
    if not rows or rows[0] != "quantity\tlower\tupper":
        raise ValueError("reader.tsv: invalid columns")
    boxes = {}
    for row in rows[1:]:
        key, lo, hi = row.split("\t")
        if key in boxes:
            raise ValueError("reader.tsv: duplicate quantity")
        boxes[key] = (Fraction(lo), Fraction(hi))
    compare_names({"d_min", "I_min", "I_at_d=0", "I_at_d=1", "I_at_d=2"}, boxes, "reader.tsv")
    for key, source, factor in (("d", "d_min", 1), ("distance", "d_min", 2), ("V", "I_min", 1)):
        lo, hi = boxes[source]
        box = answer[key]
        if (not isinstance(box, dict) or box.get("kind") != "interval"
                or box["closed"] != [True, True] or box["unit"] != ("tau^-2" if key == "V" else "tau")):
            raise ValueError(f"MODEL-BOX.{key}: expected a closed enclosure in physical units")
        if (Fraction(box["lo"]), Fraction(box["hi"])) != (factor * lo, factor * hi):
            raise ValueError(f"MODEL-BOX.{key}: fails rational endpoint calculation")


def results(tree, modes, answers):
    tables = {}
    for mode in modes:
        part = compute(tree, mode)
        compare_names(MODES[mode], part, mode)
        for name, data in part.items():
            if not isinstance(data, bytes) or len(data.splitlines()) < 2:
                raise ValueError(f"{name}: empty table")
        if mode == "reader":
            compare_baseline(part["reader.tsv"], answers["MODEL-BOX"])
        tables.update(part)
    return tables


def deliver(out, tables, verify):
    if not verify:
        out.mkdir(exist_ok=True)
        if any(out.iterdir()):
            raise ValueError("generation requires an empty output directory")
        created = []
        try:
            for name, data in tables.items():
                path = out / name
                with path.open("xb") as handle:
                    created.append(path)
                    handle.write(data)
        except OSError:
            for path in created:
                path.unlink(missing_ok=True)
            raise
    if not out.is_dir():
        raise ValueError("output directory is missing")
    compare_names(tables, [p.name for p in out.iterdir()], "output")
    for name, data in sorted(tables.items()):
        path = out / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"{name}: expected a regular output file")
        if path.read_bytes() != data:
            raise ValueError(f"{name}: differs from recalculation")
    for name, data in sorted(tables.items()):
        print(f"{name}\t{len(data)}\t{hashlib.sha256(data).hexdigest()}")


def main(all_tables=False):
    parser = argparse.ArgumentParser(description=__doc__)
    if not all_tables:
        parser.add_argument("mode", choices=MODES)
    parser.add_argument("--tree", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    try:
        if args.out.is_symlink() or args.tree.is_symlink():
            raise ValueError("tree and output must be direct directory paths")
        tree = args.tree.resolve(strict=True)
        out = args.out.resolve()
        if tree.is_relative_to(out) or out.is_relative_to(tree):
            raise ValueError("tree and output directories must be separate")
        answers = check_inputs(tree)
        tables = results(tree, MODES if all_tables else [args.mode], answers)
        deliver(out, tables, args.verify_only)
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, csv.Error) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0
