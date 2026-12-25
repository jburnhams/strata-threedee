import io
from PIL import Image, ImageDraw

img = Image.new("RGB", (64, 64), (10, 20, 30))
ImageDraw.Draw(img).rectangle([8, 8, 40, 40], fill=(200, 0, 0))
out = io.BytesIO()
img.save(out, "PNG")
assert Image.open(io.BytesIO(out.getvalue())).convert("RGB").getpixel((10, 10)) == (200, 0, 0)
