"""Check the question and answer registries before comparing input fingerprints."""
import json
import re
from decimal import Decimal
from fractions import Fraction


# Identifiers supported by this version of the packet, grouped by design domain.
PROBLEMS = {
    "MODEL-SCORE", "MODEL-FORM", "MODEL-BOX", "MODEL-ORDER", "MODEL-DISTANCE", "ORDER-SQUARE",
    "BAND-DESIGN", "BAND-PURE", "SHIFT-DESIGN", "SHIFT-CUSP",
    "WIDTH-SECTIONS", "WIDTH-CLASS", "WIDTH-RANGE", "WIDTH-FIVE", "WIDTH-MASS",
    "EQUAL-EXCESS", "COMMON-ROOT", "COMMON-LOSS", "SMALL-RADIUS", "ZERO-RADIUS", "RADIUS-PAIRS",
    "POSITION-CONVEXITY", "FIXED-WINDOW", "MIRROR-WINDOW",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    record = {}
    for key, value in pairs:
        require(key not in record, f"JSON: duplicate field {key!r}")
        record[key] = value
    return record


def invalid_constant(value):
    raise ValueError(f"JSON: invalid numeric constant {value}")


def document(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object,
                          parse_constant=invalid_constant)
    except ValueError as exc:
        raise ValueError(f"{path.name}: {exc}") from exc


def fields(obj, keys, label):
    require(isinstance(obj, dict) and set(obj) == set(keys), f"{label}: unexpected or missing fields")


def rational(value, label):
    require(isinstance(value, str) and re.fullmatch(r"-?(0|[1-9]\d*)(/[1-9]\d*)?", value),
            f"{label}: expected a rational number")
    result = Fraction(value)
    require(str(result) == value, f"{label}: rational number is not in reduced form")
    return result


def nonempty_text(value):
    return isinstance(value, str) and bool(value.strip())


def check_value(value, label, units):
    if isinstance(value, dict):
        require(bool(value), f"{label}: empty record")
        if "unit" in value:
            require(nonempty_text(value["unit"]) and value["unit"] in units, f"{label}: unregistered unit")
        if "kind" not in value:
            for key, child in value.items():
                require(nonempty_text(key), f"{label}: empty field name")
                check_value(child, f"{label}.{key}", units)
            return
        kind = value["kind"]
        require(nonempty_text(value.get("unit")), f"{label}: expected unit")
        if kind == "interval":
            fields(value, ("kind", "unit", "lo", "hi", "closed"), label)
            lo = rational(value["lo"], label)
            hi = rational(value["hi"], label)
            closed = value["closed"]
            require(isinstance(closed, list) and len(closed) == 2 and all(type(x) is bool for x in closed),
                    f"{label}: invalid endpoint flags")
            require(lo < hi or (lo == hi and all(closed)), f"{label}: reversed or empty interval")
        elif kind in ("upper_bound", "exact"):
            fields(value, ("kind", "unit", "value"), label)
            rational(value["value"], label)
        elif kind == "rounded":
            fields(value, ("kind", "unit", "display", "places"), label)
            text, places = value["display"], value["places"]
            require(isinstance(text, str) and re.fullmatch(r"-?[0-9]+(\.[0-9]+)?", text),
                    f"{label}: invalid decimal display")
            require(type(places) is int and places >= 0 and Decimal(text).as_tuple().exponent == -places,
                    f"{label}: invalid decimal precision")
        else:
            raise ValueError(f"{label}: unregistered kind {kind!r}")
    elif isinstance(value, list):
        require(bool(value), f"{label}: empty list")
        for index, child in enumerate(value):
            check_value(child, f"{label}[{index}]", units)
    else:
        require(type(value) in (int, bool) or nonempty_text(value), f"{label}: invalid value")


def index_rows(doc, key):
    rows = doc[key]
    require(isinstance(rows, list) and rows, f"{key}: expected at least one row")
    indexed = {}
    for row in rows:
        require(isinstance(row, dict), f"{key}: expected a record")
        name = row.get("id")
        require(nonempty_text(name) and re.fullmatch("[A-Z0-9]+(?:-[A-Z0-9]+)*", name),
                f"{key}: invalid ID")
        require(name not in indexed, f"{key}: duplicate ID {name}")
        indexed[name] = row
    return indexed


# Each finite table is keyed by its physical input parameter.
SAMPLE_TABLES = {
    "WIDTH-FIVE": ("rows", "epsilon", ("epsilon", "d", "V")),
    "RADIUS-PAIRS": ("pairs", "h", ("h", "half_h", "shift_ratio", "loss_ratio")),
    "WIDTH-MASS": ("positive_edge_examples", "p", ("p", "mass")),
}


def check_samples(name, result, inputs):
    collection, parameter, columns = SAMPLE_TABLES[name]
    rows = result[collection]
    domain = inputs[parameter]
    require(isinstance(rows, list) and rows and isinstance(domain, list) and domain,
            f"{name}: empty samples or input grid")
    expected = [rational(x, name) for x in domain]
    require(len(set(expected)) == len(expected), f"{name}: duplicate input parameter")
    seen = set()
    for row in rows:
        fields(row, columns, name)
        x = rational(row[parameter], name)
        require(x in expected and x not in seen, f"{name}: unregistered or duplicate sample {x}")
        seen.add(x)
        if parameter == "h":
            require(x > 0 and rational(row["half_h"], name) == x / 2,
                    f"{name}: invalid half-radius")
    require(seen == set(expected), f"{name}: incomplete sample table")


def check_worst_excess(result):
    label = "EQUAL-EXCESS.result.worst_loss"
    box = result.get("worst_loss")
    require(isinstance(box, dict) and box.get("kind") == "interval"
            and box.get("closed") == [True, True] and box.get("unit") == "tau^-2",
            f"{label}: expected a closed interval in tau^-2")
    lo, hi = Fraction(box["lo"]), Fraction(box["hi"])
    # In units of tau^-2 the maximum is attained at |epsilon| = 1/100.
    # There its value lies strictly between epsilon^2/80000 and epsilon^2/1800.
    # A nonnegative enclosure may extend beyond these bounds but must intersect them.
    edge_squared = Fraction(1, 100) ** 2
    if lo < 0 or hi <= edge_squared / 80000 or lo >= edge_squared / 1800:
        raise ValueError(f"{label}: out of range for the maximum same-width excess")


def check_documents(tree):
    questions = document(tree / "claims.json")
    solutions = document(tree / "answers.json")
    fields(questions, ("format", "model", "claims"), "claims.json")
    fields(solutions, ("format", "answers"), "answers.json")
    for doc in (questions, solutions):
        require(type(doc["format"]) is int and doc["format"] == 1, "unsupported JSON format")
    model = questions["model"]
    require(isinstance(model, dict), "model: missing unit registry")
    units = {"1", "tau", "tau^-2", "tau^-1", "tau/q", "tau/s", "tau^-2/s"}
    fields(model.get("units"), units, "model.units")
    check_value(model, "model", units)
    claims = index_rows(questions, "claims")
    answers = index_rows(solutions, "answers")
    require(set(claims) == PROBLEMS and set(answers) == PROBLEMS,
            "missing or unregistered problem ID in questions or answers")
    for name, claim in claims.items():
        fields(claim, ("id", "section", "inputs", "quantifiers", "claim", "excludes",
                       "command", "reproduces", "outputs"), name)
        for field in ("inputs", "section", "quantifiers", "claim", "excludes", "command", "reproduces"):
            check_value(claim[field], f"{name}.{field}", units)
        outputs = claim["outputs"]
        require(isinstance(outputs, list) and outputs and all(nonempty_text(x) for x in outputs),
                f"{name}: invalid output registry")
        require(len(set(outputs)) == len(outputs), f"{name}: duplicate output key")
        fields(answers[name], ("id", "result"), name)
        result = answers[name]["result"]
        fields(result, outputs, f"{name}.result")
        check_value(result, f"{name}.result", units)
        if name == "EQUAL-EXCESS":
            check_worst_excess(result)
        if name in SAMPLE_TABLES:
            check_samples(name, result, claim["inputs"])
    return {name: row["result"] for name, row in answers.items()}
