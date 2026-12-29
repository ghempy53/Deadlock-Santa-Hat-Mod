"""Estimate projected length of visible intersections in model units.

Use the full body and cap as opaque, two-sided occluders. Sample the
intersection segments from eight directions, including the rear quarter.
This is a geometric proxy, independent of materials and in-game cameras.
"""
import ctypes as ct
import numpy as np

from verify_swing import Tree, check, lib, ptr

lib.exposure.argtypes = [ptr, ptr, ptr, ct.c_int, ptr, ct.c_int, ptr, ptr]
lib.exposure.restype = None


def views(head):
    """Eight horizontal headings around the posed head, 12 degrees up."""
    axes = [2, 0, 1]
    rotation = head[:3, :3][axes][:, axes]
    angles = np.arange(8) * np.pi / 4 + np.arctan2(rotation[1, 0], rotation[0, 0])
    world = np.column_stack((np.cos(angles), np.sin(angles), np.full(8, np.tan(np.radians(12)))))
    local = world @ np.linalg.inv(rotation.T)
    return local / np.linalg.norm(local, axis=1, keepdims=True)


def projected(body, hat, intersecting, directions, selected=None):
    tri = np.ascontiguousarray(intersecting, dtype=np.float64)
    rays = np.ascontiguousarray(directions, dtype=np.float64)
    check(tri.ndim == 3 and tri.shape[1:] == (3, 3), 'Bad cap triangles')
    check(rays.ndim == 2 and rays.shape[1:] == (3,) and
          np.allclose(np.linalg.norm(rays, axis=1), 1), 'Bad view directions')
    result = np.zeros(len(rays), dtype=np.float64)
    if selected is not None:
        selected = np.ascontiguousarray(selected, dtype=np.uint8)
        check(selected.shape == (body.n,), 'Bad body face mask')
    lib.exposure(body.obj, hat.obj, tri.ctypes.data, len(tri),
                 rays.ctypes.data, len(rays), result.ctypes.data,
                 None if selected is None else selected.ctypes.data)
    check(np.isfinite(result).all(), 'Nonfinite projected length')
    return result


def self_check():
    # Horizontal slice through a vertical triangle, one unit of exposed edge.
    cloth = np.array([[[-1., 0., -1.], [1., 0., -1.], [0., 0., 1.]]])
    floor = np.array([[[-3., -3., 0.], [3., -3., 0.], [0., 4., 0.]]])
    screen = 3 * floor + [0., 0., 1.25]
    rays = np.array([[0., 1., 1.], [0., -1., -1.], [1., 1., 1.]])
    rays /= np.linalg.norm(rays, axis=1, keepdims=True)
    values = projected(Tree(floor), Tree(cloth), cloth, rays)
    np.testing.assert_allclose(values, [1., 1., np.sqrt(2./3.)], atol=1e-8)
    for body, cap in ((np.vstack((floor, screen)), cloth), (floor, np.vstack((cloth, screen)))):
        np.testing.assert_allclose(projected(Tree(body), Tree(cap), cloth, rays), [0, 1, 0])
    # Excluding a foreground surface from the count must not reveal crossings behind it.
    body = Tree(np.vstack((floor, screen)))
    np.testing.assert_allclose(projected(body, Tree(cloth), cloth, rays, [1, 0]), [0, 1, 0])
    np.testing.assert_allclose(projected(body, Tree(cloth), cloth, rays, [0, 1]), [0, 0, 0])
