"""`python -m modelkit model.py --out DIR `: run a model's program, check it, and write `model.glb`, a lighter
`lite.glb` for a browser, `look.png` (four views, or `--views`) and `report.json`. The program is Python and runs with this process's rights: run one you did not write in a sandbox.

A model file defines `build() -> Model` and may define `tests(t: Tests)`."""

import argparse
import json
import runpy
import sys
import traceback
from pathlib import Path
from typing import Any

from modelkit import glb
from modelkit.lite import lighten
from modelkit.look import SHEET, View, sheet, views_from
from modelkit.model import Model
from modelkit.testing import Tests, built_in


def run(source: Path, out: Path, views: list[View] | None = None) -> dict[str, Any]:
    out.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {"ok": False, "problems": [], "failed_tests": [], "facts": {}}
    try:
        names = runpy.run_path(str(source))
        model = names["build"]()
        if not isinstance(model, Model):
            raise TypeError("build() must return a Model")
        t = Tests(model)
        if "tests" in names:
            names["tests"](t)
        report["problems"] = built_in(t)
        report["failed_tests"] = [f"{n}: {d}" if d else n for n, ok, d in t.results if not ok]
        if model.parts and all(p.visuals for p in model.parts.values()):
            (out / "model.glb").write_bytes(glb.export(model))
            whole = [p.mesh for p in model.parts.values()]
            low = [float(min(m.bounds[0][i] for m in whole)) for i in range(3)]
            high = [float(max(m.bounds[1][i] for m in whole)) for i in range(3)]
            report["facts"] = {
                "size_m": [round(h - lo, 3) for lo, h in zip(low, high, strict=True)],
                "triangles": sum(len(m.faces) for m in whole),
                "mass_kg": round(sum(p.mass for p in model.parts.values()), 3),
                "parts": {
                    n: {"mass_kg": p.mass, "shapes": [v.name for v in p.visuals]} for n, p in model.parts.items()
                },
                "joints": {
                    n: f"{j.kind} {j.parent}->{j.child} [{j.lower:.3f}, {j.upper:.3f}]" for n, j in model.joints.items()
                },
                "tests": len(t.results),
            }
            (out / "look.png").write_bytes(sheet(model, views or SHEET))
            (out / "lite.glb").write_bytes(glb.export(lighten(model)))  # last: it changes the model
    except Exception:  # whatever the model's program raised is its author's to read
        report["problems"] = [traceback.format_exc(limit=4)]
    report["ok"] = not report["problems"] and not report["failed_tests"] and bool(report["facts"])
    (out / "report.json").write_text(json.dumps(report, indent=1), "utf-8")
    return report


def main() -> None:
    ap = argparse.ArgumentParser(prog="modelkit")
    ap.add_argument("source", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--views", type=json.loads, help='the views of look.png, as [{"azimuth": 90, "mode": "parts"}]')
    args = ap.parse_args()
    report = run(args.source, args.out, views_from(args.views) if args.views else None)
    print(json.dumps(report, indent=1))
    sys.exit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
