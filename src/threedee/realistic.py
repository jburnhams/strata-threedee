"""The realistic look: handed to Blender in a process of its own, because `bpy` is large, needs exactly Python 3.13 and
keeps global state, so the app does not depend on it. THREEDEE_BLENDER_PYTHON names a Python that has it."""

import io
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image

from threedee import thumbs

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender", "render.py")
ENV = "THREEDEE_BLENDER_PYTHON"
SIZE = 1024
VEIL = 28  # of 255: more than the veil, less than the shadow under a thing


def draw(glb: str, size: int = SIZE) -> bytes:
    """A PNG of the model in the file `glb`. ValueError, saying why, when it cannot be drawn here."""
    python = os.environ.get(ENV, "")
    if not python:
        raise ValueError(f"Realistic pictures need Blender: set {ENV} to a Python that has bpy.")
    forward = thumbs.camera()[2]
    view = [str(float(n)) for n in (*forward, thumbs.MARGIN, thumbs.FOV)]
    with tempfile.TemporaryDirectory() as folder:
        out = os.path.join(folder, "picture.png")
        ran = subprocess.run(  # noqa: S603 - our own script, run by the Python the owner named
            [python, SCRIPT, glb, out, str(size), *view], capture_output=True, text=True, timeout=600, check=False
        )
        if ran.returncode or not os.path.isfile(out):
            last = (ran.stderr.strip() or ran.stdout.strip() or "no message").splitlines()[-1]
            raise ValueError(f"Blender did not draw the picture: {last}")
        with open(out, "rb") as f:
            return _clear(f.read())


def _clear(png: bytes) -> bytes:
    """Blender's shadow floor leaves a faint veil of black over the whole picture: take that much off the black pixels,
    so the ground is properly transparent."""
    with Image.open(io.BytesIO(png)) as im:
        pixels = np.array(im.convert("RGBA"), dtype=np.int32)
    black = pixels[..., :3].max(axis=2) < 8
    pixels[..., 3][black] = np.clip(pixels[..., 3][black] - VEIL, 0, None) * 255 // (255 - VEIL)
    out = io.BytesIO()
    Image.fromarray(pixels.astype(np.uint8), "RGBA").save(out, "PNG")
    return out.getvalue()
