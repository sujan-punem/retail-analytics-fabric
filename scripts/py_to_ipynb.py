"""Convert the '# %%' cell-marked .py notebooks into .ipynb files you can import into Fabric.
Run: python scripts/py_to_ipynb.py
"""
import json
from pathlib import Path

NB = Path(__file__).resolve().parents[1] / "notebooks"


def convert(src: Path):
    cells, cur, kind = [], [], None

    def flush():
        if kind is None:
            return
        lines = cur[:]
        while lines and not lines[-1].strip():
            lines.pop()
        if kind == "markdown":
            lines = [l[2:] if l.startswith("# ") else l.lstrip("#") for l in lines]
        src_lines = [l + "\n" for l in lines]
        if src_lines:
            src_lines[-1] = src_lines[-1].rstrip("\n")
        cell = {"cell_type": kind, "metadata": {}, "source": src_lines}
        if kind == "code":
            cell.update({"execution_count": None, "outputs": []})
        cells.append(cell)

    for line in src.read_text(encoding="utf-8").splitlines():
        if line.startswith("# %%"):
            flush()
            kind, cur = ("markdown" if "[markdown]" in line else "code"), []
        else:
            cur.append(line)
    flush()

    nb = {"nbformat": 4, "nbformat_minor": 5, "cells": cells,
          "metadata": {"kernelspec": {"name": "synapse_pyspark", "display_name": "Synapse PySpark",
                                      "language": "python"},
                       "language_info": {"name": "python"}}}
    out = src.with_suffix(".ipynb")
    out.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{src.name} -> {out.name} ({len(cells)} cells)")


for f in sorted(NB.glob("*.py")):
    convert(f)
