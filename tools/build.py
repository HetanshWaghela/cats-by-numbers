"""Build every generated file, or check that the saved copies are current."""

import argparse
from pathlib import Path

from .casebook import HOSTED, page
from .figures import FIGURES

ROOT = Path(__file__).resolve().parents[1]


def outputs():
    """Return the text of each generated file by its path from the repository root."""
    figures = {f"figures/{name}.svg": make() for name, make in FIGURES.items()}
    # GitHub Pages serves docs. The empty marker tells it to skip Jekyll.
    hosted = {"docs/index.html": page(HOSTED), "docs/.nojekyll": ""}
    return {**figures, "casebook.html": page(), **hosted}


def stale(files, root=ROOT):
    """List files that are missing, out of date, or not made by this build."""
    old = [
        name
        for name, text in files.items()
        if not (root / name).is_file() or (root / name).read_bytes() != text.encode()
    ]
    extra = [
        path.relative_to(root).as_posix()
        for folder in ("figures", "docs")
        for path in sorted((root / folder).glob("*"))
        if path.relative_to(root).as_posix() not in files
    ]
    return old + extra


def write(files, root=ROOT):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(text.encode())


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -m tools.build", description=__doc__)
    parser.add_argument("--check", action="store_true", help="report stale files and exit")
    args = parser.parse_args(argv)
    files = outputs()
    if not args.check:
        write(files)
    problems = stale(files)
    for name in problems:
        print(f"stale  {name}")
    if not problems:
        size = sum(len(text.encode()) for text in files.values())
        print(f"{len(files)} generated files are current ({size / 1000:,.0f} kB)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
