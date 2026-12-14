"""Check the release files, run both generation paths, and compare the tables."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "public"
OUTPUTS = {
    "reader": {"reader.tsv": "330a5546434f943eb4f3e00b9de05a943de1279badb04bb0269de482d14ec9e9"},
    "numbers": {
        "numbers.tsv": "86284802f39fb7c637e2fc6df703ffe62a483b951c9a7e7c2a1d7b614434d9d5",
        "sections.tsv": "a346d77249a2862ce9849ce5f42f8ca55fcbd5844be50902fee10744cffe042f",
    },
    "edition": {"edition.tsv": "96fb9045dc603e7f84e2391ece83f3688114728e36ac0cec0b42a3cb401397f1"},
}


def check_files():
    records = (ROOT / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines()
    listed = set()
    for line in records:
        expected, name = line.split("  ", 1)
        path = ROOT / name
        if (name in listed or not path.resolve().is_relative_to(ROOT)
                or path.is_symlink() or not path.is_file()
                or sha256(path.read_bytes()).hexdigest() != expected):
            raise ValueError(f"Unexpected file or checksum for {name}")
        listed.add(name)
    frozen = {f.relative_to(ROOT).as_posix() for f in PUBLIC.rglob("*") if f.is_file()}
    if len(frozen) != 14 or frozen != {s for s in listed if s.startswith("public/")}:
        raise ValueError("The benchmark requires the original 14 files in public/")
    ids = []
    for name in ("claims", "answers"):
        doc = json.loads((PUBLIC / f"{name}.json").read_bytes())
        ids.append([item["id"] for item in doc[name]])
    if ids[0] != ids[1] or len(ids[0]) != 24 or len(set(ids[0])) != 24:
        raise ValueError("Expected the same 24 distinct IDs in the two files")


def generate(out, *args):
    py = [sys.executable, "-B"] + ["-O"] * sys.flags.optimize
    cmd = [*py, *args, "--tree", ".", "--out", str(out)]
    subprocess.run(cmd, cwd=PUBLIC, check=True)
    subprocess.run([*cmd, "--verify-only"], cwd=PUBLIC, check=True)


def main():
    check_files()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        generate(root / "all", "reader/generate.py")
        for mode, tables in OUTPUTS.items():
            generate(root / mode, "reader/entry.py", mode)
            for name, expected in tables.items():
                data = (root / "all" / name).read_bytes()
                if (root / mode / name).read_bytes() != data or sha256(data).hexdigest() != expected:
                    raise ValueError(f"Unexpected result in {name}")
        print((root / "all" / "reader.tsv").read_text(encoding="utf-8"), end="")
    print("Matched 24 problem and answer IDs and reproduced all four tables.")


if __name__ == "__main__":
    main()
