"""Regenerate the fixed-point, publication-number, finite-section and reference tables."""
import csv
import io
import re
from fractions import Fraction
from urllib.parse import urlsplit

from equal_width import endpoint_results
from sections import WIDTHS, reproduce


# Computations use the unit HWHM. Input pairs for ratios are signed displacements
# or losses at h and h/2. They are finite numerical samples.
LENGTH = "HWHM"
INFO = "HWHM^-2"
# quantity -> (method, decimal places, unit, lower and upper operand limits)
SPECS = {
    "equal-d": ("enclosure", 9, LENGTH, 0, 2),
    "equal-distance": ("enclosure", 9, LENGTH, 0, 4),
    "equal-V": ("enclosure", 9, INFO, 0, 1),
    "equal-I0": ("exact", 0, INFO, 0, 1),
    "equal-I1": ("exact", 0, INFO, 0, 1),
    "symmetric-d": ("enclosure", 12, LENGTH, 0, 2),
    "sensitivity": ("upper_bound", 8, LENGTH + "/q", 0, 1),
    "moving-V-left": ("enclosure", 12, INFO + "/s", -1, 0),
    "moving-V-right": ("enclosure", 12, INFO + "/s", 0, 1),
    "moving-d-left": ("enclosure", 12, LENGTH + "/s", -1, 0),
    "moving-d-right": ("enclosure", 12, LENGTH + "/s", 0, 1),
    "width-ends-d": ("enclosure", 15, LENGTH, 0, 2),
    "width-ends-V": ("enclosure", 14, INFO, 0, 1),
    "collision-gap-positive": ("enclosure", 12, INFO, -1, 0),
    "collision-gap-negative": ("enclosure", 12, INFO, 0, 1),
    "width-cover-d": ("enclosure", 6, LENGTH, 0, 2),
    "width-cover-V": ("enclosure", 9, INFO, 0, 1),
    "section-d": ("quadrature", 15, LENGTH, 0, 2),
    "section-V": ("quadrature", 15, INFO, 0, 1),
    "shift-ratio": ("finite_ratio", 8, "1", -2, 0),
    "loss-ratio": ("finite_ratio", 8, "1", 0, 1),
}
RADII = ("1/100", "1/200", "1/400")


def read_table(path, header):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.reader(stream, delimiter="\t", strict=True))
    if len(rows) < 2 or rows[0] != header.split():
        raise ValueError(f"{path.name}: missing header or data")
    for i, row in enumerate(rows[1:], 2):
        if len(row) != len(rows[0]) or any(not x or not x.isprintable() for x in row):
            raise ValueError(f"{path.name}:{i}: invalid field")
    return rows[1:]


def parameters(kind):
    if kind == "quadrature":
        return tuple(str(Fraction(e)) for e in WIDTHS)
    if kind == "finite_ratio":
        return RADII
    return ("-",)


def rational(raw):
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?", raw):
        raise ValueError(f"invalid rational operand: {raw}")
    return Fraction(raw)


def read_cells(tree):
    cells = {}
    expected = {(key, p) for key, (kind, *_) in SPECS.items() for p in parameters(kind)}
    for quantity, parameter, left, right in read_table(
        tree / "data/cells.tsv", "quantity parameter operand_a operand_b"
    ):
        key = quantity, parameter
        if key not in expected or key in cells:
            raise ValueError(f"cells.tsv: unregistered or duplicate cell {key}")
        kind, digits, unit, lo, hi = SPECS[quantity]
        pair = kind in {"enclosure", "finite_ratio"}
        if pair == (right == "-"):
            raise ValueError(f"cells.tsv: wrong arity for {key}")
        operands = tuple(map(rational, (left, right) if pair else (left,)))
        if any(v < lo or v > hi for v in operands):
            raise ValueError(f"cells.tsv: {key} outside [{lo}, {hi}]")
        if kind == "enclosure" and operands[0] > operands[1]:
            raise ValueError(f"cells.tsv: reversed endpoints for {key}")
        if kind == "finite_ratio" and 0 in operands:
            raise ValueError(f"cells.tsv: zero displacement or loss at positive radius for {key}")
        if kind == "upper_bound" and (operands[0] * 10**digits).denominator != 1:
            raise ValueError(f"cells.tsv: inexact decimal upper bound for {key}")
        cells[key] = operands
    if cells.keys() != expected:
        raise ValueError(f"cells.tsv: missing cells {sorted(expected - cells.keys())}")
    return cells


def read_references(tree):
    records = {}
    editions = {"著者稿", "刊行本文", "会議版", "公開抄録"}
    allowed = set(range(1, 21))
    for number, title, version, equations, urls in read_table(
        tree / "data/sources.tsv", "number title version equations urls"
    ):
        if not re.fullmatch(r"[1-9][0-9]*", number):
            raise ValueError("sources.tsv: invalid reference number")
        number = int(number)
        if number not in allowed or number in records or version not in editions:
            raise ValueError(f"sources.tsv: duplicate or unregistered reference/version at {number}")
        refs = [] if equations == "-" else equations.split()
        if len(set(refs)) != len(refs) or any(not re.fullmatch(r"[1-9][0-9]*(?:\.[0-9]+)?", eq) for eq in refs):
            raise ValueError(f"sources.tsv: invalid equation list at {number}")
        for url in urls.split():
            parts = urlsplit(url)
            if parts.scheme != "https" or not parts.netloc or not parts.path:
                raise ValueError(f"sources.tsv: invalid reference URL at {number}")
        records[number] = (number, title, version, len(refs), equations, urls)
    if records.keys() != allowed:
        raise ValueError("sources.tsv: incomplete reference table")
    return records


def validate_inputs(tree):
    read_cells(tree)
    read_references(tree)


def tsv(header, rows):
    stream = io.StringIO()
    writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
    writer.writerow(header.split())
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def decimal(integer, places):
    whole, part = divmod(abs(integer), 10**places)
    return ("-" if integer < 0 else "") + f"{whole}.{part:0{places}d}"


def rounded(value, places):
    return decimal(round(value * 10**places), places)


def display(kind, digits, values):
    a = values[0]
    if kind == "exact":
        return str(a)
    if kind == "finite_ratio":
        return rounded(abs(a / values[1]), digits)
    if kind == "enclosure":
        lo = (a * 10**digits) // 1
        hi = -((-values[1] * 10**digits) // 1)
        return f"[{decimal(lo, digits)}, {decimal(hi, digits)}]"
    return rounded(a, digits)


def number_rows(cells):
    rows = []
    for quantity, (kind, digits, unit, *_) in SPECS.items():
        for parameter in parameters(kind):
            values = cells[quantity, parameter]
            rows.append((quantity, parameter, kind, unit, display(kind, digits, values)))
    a, b = cells["equal-d", "-"]
    if rounded(a, 4) != rounded(b, 4):
        raise ValueError("equal-d endpoints do not have the same four-place display")
    rows.append(("equal-d-abstract", "-", "rounded", LENGTH, rounded(a, 4)))
    for eps in WIDTHS:
        e = str(Fraction(eps))
        rows.append(("epsilon", e, "exact", "1", e))
    for radius in RADII:
        rows.append(("h", radius, "exact", "1", radius))
        rows.append(("h/2", radius, "exact", "1", str(Fraction(radius) / 2)))
    return rows


def check_section_displays(data, cells):
    # Check every high-precision minimizing candidate (including the central tie).
    seen = set()
    for row in csv.DictReader(io.StringIO(data.decode("utf-8")), delimiter="\t"):
        if row["digits"] == "52" and row["minimum"] == "1":
            eps = row["epsilon"]
            seen.add(eps)
            for quantity, field in (("section-d", "d"), ("section-V", "maximum")):
                if rounded(Fraction(row[field]), 15) != rounded(cells[quantity, eps][0], 15):
                    raise ValueError(f"sections.tsv: computed {quantity} disagrees at epsilon={eps}")
    if seen != {str(Fraction(e)) for e in WIDTHS}:
        raise ValueError("sections.tsv: missing a high-precision minimizing candidate")


def compute(tree, mode):
    if mode == "reader":
        return {"reader.tsv": endpoint_results().encode("utf-8")}
    if mode == "numbers":
        cells = read_cells(tree)
        sections = reproduce()
        check_section_displays(sections, cells)
        return {
            "numbers.tsv": tsv("quantity parameter kind unit display", number_rows(cells)),
            "sections.tsv": sections,
        }
    if mode == "edition":
        refs = read_references(tree)
        return {"edition.tsv": tsv("reference title version equation_count equations urls",
                                   (refs[k] for k in sorted(refs)))}
    raise ValueError(f"unknown calculation: {mode}")
