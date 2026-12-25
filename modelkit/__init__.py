"""The model kit: a model is a Python program of named parts, joints and tests; `python -m modelkit model.py --out DIR`
builds it into a GLB with physics, checks it, and reports. The approach is USDCraft's (program, compile, checks,
repair; NVIDIA, Apache-2.0, https://github.com/NVlabs/USDCraft); the code is ours, over the libraries theirs uses
(CadQuery, trimesh, manifold3d, python-fcl, OpenUSD). See README.md beside this file."""

from modelkit.model import Material, Model, Part
from modelkit.shapes import (
    box,
    capsule,
    cylinder,
    difference,
    extrude,
    from_cadquery,
    intersection,
    lathe,
    sphere,
    torus,
    tube,
    union,
)
from modelkit.testing import Tests

__all__ = [
    "Material",
    "Model",
    "Part",
    "Tests",
    "box",
    "capsule",
    "cylinder",
    "difference",
    "extrude",
    "from_cadquery",
    "intersection",
    "lathe",
    "sphere",
    "torus",
    "tube",
    "union",
]
