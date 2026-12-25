from manifold3d import Manifold

box = Manifold.cube([2, 2, 2], True) - Manifold.cylinder(3, 0.5, circular_segments=32, center=True)
assert 6 < box.volume() < 7, box.volume()
assert len(box.to_mesh().tri_verts) > 12
