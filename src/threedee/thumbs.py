"""A still of a model, drawn in numpy: a few hundred triangles at a couple of hundred pixels needs no GPU, no browser
and no Blender, so a fresh checkout has pictures the moment a pack is imported, on every platform CI runs.

It is a thumbnail, not the renderer: one fixed three-quarter view, a sky-and-sun light, no shadows and no reflections.
Pictures to publish (named views, any size) are Blender's job (docs/implementation-plan.md, step 2). The view is the
one strata-react's `ModelViewer` opens on, so the still a viewer shows while it loads does not jump.

The background is transparent: a picture of an object shows just the object."""

# numpy types several functions (`where`, `stack`, `norm`) as partly unknown; every array here is annotated instead.
# pyright: reportUnknownMemberType=false

import io
import math

import numpy as np
from numpy.typing import NDArray
from PIL import Image
from strata_python.model3d.gltf import Floats, Glb, Surface

VERSION = 1  # in the cached file's name: raise it when the drawing changes, and old stills are left behind
SIZE = 320
SMOOTH = 2  # drawn this many times larger, then reduced: the cheapest anti-aliasing there is
FOV = 30.0  # degrees; ModelViewer's
YAW, PITCH = 150.0, -20.0  # ModelViewer's opening camera: from the front, a little to the side and above
MARGIN = 1.08


def _camera() -> tuple[Floats, Floats, Floats]:
    y, p = math.radians(YAW), math.radians(PITCH)
    forward = np.array([-math.cos(p) * math.sin(y), math.sin(p), math.cos(p) * math.cos(y)])
    right = np.array([-math.cos(y), 0.0, -math.sin(y)])
    return right, np.cross(right, forward), forward


def _linear(srgb: Floats) -> Floats:
    return np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)


def _srgb(linear: Floats) -> Floats:
    c = np.clip(linear, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def _texture(model: Glb, index: int) -> Floats:
    with Image.open(io.BytesIO(model.image(index))) as im:
        pixels = np.asarray(im.convert("RGBA"), dtype=np.float64) / 255
    pixels[..., :3] = _linear(pixels[..., :3])
    return pixels


def _light(normals: Floats, towards: Floats) -> Floats:
    """How bright each face is: sky from above, a sun over the viewer's shoulder. No face is
    ever black, and white facing the sun is 0.9 (243 of 255), as in `ModelViewer`, so colours look as painted."""
    sun = np.array([0.35, 0.8, 0.5])
    sun /= np.linalg.norm(sun)
    facing = np.where(np.einsum("ij,ij->i", normals, towards) < 0, -1.0, 1.0)[:, None]  # a back face seen through a gap
    n = normals * facing
    return 0.38 + 0.08 * n[:, 1] + 0.55 * np.clip(n @ sun, 0, None)


def draw(model: Glb, size: int = SIZE) -> bytes:
    """The model as a square PNG on a transparent ground."""
    everything = np.concatenate([s.points[s.faces].reshape(-1, 3) for s in model.surfaces if len(s.faces)])
    middle = (everything.min(axis=0) + everything.max(axis=0)) / 2
    radius = float(np.linalg.norm(everything - middle, axis=1).max()) or 1.0
    right, up, forward = _camera()
    distance = MARGIN * radius / math.sin(math.radians(FOV) / 2)
    side = size * SMOOTH
    scale = side / 2 / math.tan(math.radians(FOV) / 2)
    depth = np.zeros((side, side))  # one over the distance: 0 is infinitely far, larger is nearer
    picture = np.zeros((side, side, 4))
    textures: dict[int, Floats] = {}
    for s in model.surfaces:
        if s.texture is not None and s.texture not in textures:
            textures[s.texture] = _texture(model, s.texture)
        seen = s.points - middle
        z = seen @ forward + distance
        screen = np.stack([side / 2 + scale * (seen @ right) / z, side / 2 - scale * (seen @ up) / z], axis=1)
        texture = textures[s.texture] if s.texture is not None else None
        _fill(s, seen + forward * distance, screen, z, texture, depth, picture)
    drawn = picture[..., 3:] > 0
    picture[..., :3] = np.where(drawn, _srgb(picture[..., :3]), 0)
    # Averaged with the colour weighted by its cover, so an edge does not pick up the empty ground's black.
    blocks = picture.reshape(size, SMOOTH, size, SMOOTH, 4)
    cover = blocks[..., 3:].mean(axis=(1, 3))
    colour = (blocks[..., :3] * blocks[..., 3:]).mean(axis=(1, 3)) / np.where(cover > 0, cover, 1)
    out = io.BytesIO()
    Image.fromarray((np.concatenate([colour, cover], axis=2) * 255 + 0.5).astype(np.uint8), "RGBA").save(out, "PNG")
    return out.getvalue()


def _fill(
    s: Surface,
    from_eye: Floats,
    screen: Floats,
    z: Floats,
    texture: Floats | None,
    depth: Floats,
    picture: Floats,
) -> None:
    """Draws one surface into `picture`, nearest first by `depth`. One triangle at a time: they are few and small."""
    corners = from_eye[s.faces]
    normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    length = np.linalg.norm(normals, axis=1)
    normals /= np.where(length > 0, length, 1)[:, None]
    light = _light(normals, -corners[:, 0])
    base = np.array(s.base, dtype=np.float64)
    side = depth.shape[0]
    for i in range(len(s.faces)):
        face: NDArray[np.int64] = s.faces[i]
        flat: list[list[float]] = screen[face].tolist()  # plain floats: numpy is slow at one number at a time
        a, b, c = flat
        over_z: Floats = 1 / z[face]
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        # On screen y grows downwards, so a face towards the eye has a negative area.
        if area == 0 or (area > 0 and not s.double_sided):
            continue
        x0, y0 = (max(math.floor(min(a[k], b[k], c[k])), 0) for k in (0, 1))
        x1, y1 = (min(math.ceil(max(a[k], b[k], c[k])), side) for k in (0, 1))
        if x0 >= x1 or y0 >= y1:
            continue
        px: Floats = np.arange(x0, x1, dtype=np.float64)[None, :] + 0.5
        py: Floats = np.arange(y0, y1, dtype=np.float64)[:, None] + 0.5
        wa: Floats = ((b[0] - px) * (c[1] - py) - (b[1] - py) * (c[0] - px)) / area
        wb: Floats = ((c[0] - px) * (a[1] - py) - (c[1] - py) * (a[0] - px)) / area
        # Weights over depth are what stays straight in perspective: 1/z and anything divided by z.
        shares: Floats = np.stack([wa, wb, 1 - wa - wb], axis=2)
        near: Floats = shares @ over_z
        here = depth[y0:y1, x0:x1]
        inside: NDArray[np.bool_] = (shares >= 0).all(axis=2) & (near > here)
        if not inside.any():
            continue
        weights: Floats = shares[inside] * over_z / near[inside][:, None]
        colour: Floats = np.tile(base, (len(weights), 1))
        if texture is not None and s.uv is not None:
            uv: Floats = weights @ s.uv[face]
            high, wide = texture.shape[:2]
            colour *= texture[
                np.floor(uv[:, 1] * high).astype(int) % high, np.floor(uv[:, 0] * wide).astype(int) % wide
            ]
        if s.colours is not None:
            colour[:, :3] *= weights @ s.colours[face]
        colour[:, :3] *= light[i]
        colour[:, 3] = 1.0  # see-through materials are drawn solid: a thumbnail has no sorting to blend them right
        here[inside] = near[inside]
        picture[y0:y1, x0:x1][inside] = colour
