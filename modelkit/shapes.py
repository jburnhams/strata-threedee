"""Solids a model is made of, as triangle meshes. Metres, Z up, centred on the origin unless said."""

import itertools
from typing import Any

import manifold3d
import numpy as np
import trimesh

Mesh = trimesh.Trimesh
Vec = tuple[float, float, float]


def box(size: Vec, bevel: float = 0.0) -> Mesh:
    """A box of full extents `size`; `bevel` rounds its edges by that radius."""
    if bevel <= 0:
        return trimesh.creation.box(extents=size)
    r = min(bevel, min(size) / 2 * 0.99)
    corner = trimesh.creation.icosphere(subdivisions=2, radius=r).vertices
    half = np.array(size) / 2 - r
    signs = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])
    return trimesh.PointCloud(np.concatenate([corner + s * half for s in signs])).convex_hull


def cylinder(radius: float, length: float, sections: int = 32) -> Mesh:
    """A cylinder along Z."""
    return trimesh.creation.cylinder(radius=radius, height=length, sections=sections)


def sphere(radius: float) -> Mesh:
    return trimesh.creation.icosphere(subdivisions=3, radius=radius)


def capsule(radius: float, length: float) -> Mesh:
    """A rod along Z with round ends; `length` is between the centres of the ends."""
    m = trimesh.creation.capsule(radius=radius, height=length, count=[24, 24])
    m.apply_translation(-m.bounds.mean(axis=0))
    return m


def torus(major: float, minor: float) -> Mesh:
    """A ring in the XY plane."""
    return trimesh.creation.torus(major_radius=major, minor_radius=minor, major_sections=48, minor_sections=16)


def lathe(profile: list[tuple[float, float]], sections: int = 48) -> Mesh:
    """(radius, z) points turned about Z. Start and end on radius 0 to close it."""
    return trimesh.creation.revolve(np.array(profile, dtype=float), sections=sections)


def extrude(outline: list[tuple[float, float]], height: float) -> Mesh:
    """A flat outline in XY, pushed up from z=0 by `height`."""
    ring = np.array(outline, dtype=float)
    x, y = ring[:, 0], ring[:, 1]
    if float(x @ np.roll(y, -1) - y @ np.roll(x, -1)) < 0:  # clockwise would be read as a hole and give nothing
        ring = ring[::-1]
    cross = manifold3d.CrossSection([ring])
    return _from_manifold(manifold3d.Manifold.extrude(cross, height))


def tube(points: list[Vec], radius: float, sections: int = 16) -> Mesh:
    """A round rod through `points`, with round joins and ends (handles, frames, spouts)."""
    pieces: list[Mesh] = []
    for a, b in itertools.pairwise(points):
        pieces.append(trimesh.creation.cylinder(radius=radius, segment=[a, b], sections=sections))
    for p in points:
        ball = trimesh.creation.icosphere(subdivisions=2, radius=radius)
        ball.apply_translation(p)
        pieces.append(ball)
    return union(*pieces)


def _to_manifold(mesh: Mesh) -> Any:
    solid = manifold3d.Manifold(
        manifold3d.Mesh(np.array(mesh.vertices, dtype=np.float32), np.array(mesh.faces, dtype=np.uint32))
    )
    if solid.status() != manifold3d.Error.NoError:
        raise ValueError(f"not a closed solid, so it cannot be cut or joined: {solid.status()}")
    return solid


def _from_manifold(solid: Any) -> Mesh:
    m = solid.to_mesh()
    return trimesh.Trimesh(np.array(m.vert_properties)[:, :3], np.array(m.tri_verts), process=True)


def union(*meshes: Mesh) -> Mesh:
    out = _to_manifold(meshes[0])
    for m in meshes[1:]:
        out = out + _to_manifold(m)
    return _from_manifold(out)


def difference(base: Mesh, *cuts: Mesh) -> Mesh:
    out = _to_manifold(base)
    for m in cuts:
        out = out - _to_manifold(m)
    return _from_manifold(out)


def intersection(a: Mesh, b: Mesh) -> Mesh:
    return _from_manifold(_to_manifold(a) ^ _to_manifold(b))


def from_cadquery(shape: Any, tolerance: float = 0.0005) -> Mesh:
    """A CadQuery Workplane or Shape, meshed: fillets, shells and lofts come from there."""
    solid = shape.val() if hasattr(shape, "val") else shape
    points, faces = solid.tessellate(tolerance, 0.2)
    return trimesh.Trimesh([p.toTuple() for p in points], faces, process=True)


def place(mesh: Mesh, at: Vec = (0, 0, 0), rpy: Vec = (0, 0, 0)) -> Mesh:
    out = mesh.copy()
    out.apply_transform(trimesh.transformations.euler_matrix(*rpy, axes="sxyz"))
    out.apply_translation(at)
    return out
