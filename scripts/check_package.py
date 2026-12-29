"""Verify local Markdown links, evidence pointers and serialized reports."""

import json
import re
import subprocess
from pathlib import Path


def main():
    files = subprocess.check_output(
        ["git", "-c", f"safe.directory={Path.cwd().as_posix()}", "ls-files"], text=True
    ).splitlines()
    broken = []
    links = 0
    for name in files:
        file = Path(name)
        if not file.is_file():
            broken.append(name)
            continue
        if file.suffix == ".md":
            s = file.read_text(encoding="utf8")
            for target in re.findall(r"\]\(([^)]+)\)", s):
                if target.startswith(("http:", "https:", "#", "mailto:")):
                    continue
                links += 1
                if not (file.parent / target.split("#")[0]).exists():
                    broken.append((name, target))
        if file.suffix == ".json":
            json.loads(file.read_text(encoding="utf8"))
        if file.suffix == ".jsonl":
            for i, row in enumerate(file.read_text(encoding="utf8").splitlines()):
                if row.strip():
                    try:
                        json.loads(row)
                    except ValueError:
                        broken.append((name, i))
    for line in (
        Path(".project-memory/REQUIREMENTS_MATRIX.md")
        .read_text(encoding="utf8")
        .splitlines()[4:]
    ):
        if line.startswith("|"):
            for evidence in line.split("|")[8].split(" + "):
                if (
                    not Path(evidence).exists()
                    and not (Path("docs/evidence") / evidence).exists()
                ):
                    broken.append(evidence)
    print(len(files), "tracked files,", links, "relative links,", len(broken), "errors")
    if broken:
        raise SystemExit(str(broken))


if __name__ == "__main__":
    main()
