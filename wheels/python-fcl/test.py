import fcl, numpy as np

a = fcl.CollisionObject(fcl.Box(1, 1, 1), fcl.Transform())
b = fcl.CollisionObject(fcl.Box(1, 1, 1), fcl.Transform(np.array([0.5, 0, 0])))
c = fcl.CollisionObject(fcl.Box(1, 1, 1), fcl.Transform(np.array([3.0, 0, 0])))
assert fcl.collide(a, b, fcl.CollisionRequest(), fcl.CollisionResult()) > 0
assert fcl.collide(a, c, fcl.CollisionRequest(), fcl.CollisionResult()) == 0
assert abs(fcl.distance(a, c, fcl.DistanceRequest(), fcl.DistanceResult()) - 2) < 1e-6
