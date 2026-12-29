"""Additional headwear masks on the original, hash-pinned mesh islands."""
import numpy as np
import wraith


def lowest(xyz, triangles):
    labels = wraith.islands(xyz, triangles)
    low = np.full(len(xyz), np.inf)
    np.minimum.at(low, labels, xyz[triangles, 2].min(1))
    return low[labels]


def sinclair(xyz, triangles, lod):
    # The porcelain head reaches 95.4, but its island starts below 81.
    # Only the disconnected top hat is entirely above the collar.
    return lowest(xyz, triangles) > 90.9


def doorman(xyz, triangles, lod):
    # Uniform cap, buttons and matching chin strap on the body draw.
    # Face, hair and both head presets use separate draws.
    return lowest(xyz, triangles) > 89


def mo(xyz, triangles, lod):
    # The isolated flat cap mesh has one draw and one connected component.
    return np.ones(len(triangles), dtype=bool)


def crown_points(xyz, triangles, lod):
    """Only the five separate metal spires above Rat King's head."""
    labels = wraith.islands(xyz, triangles)
    high = np.full(len(xyz), -np.inf)
    np.maximum.at(high, labels, xyz[triangles, 2].max(1))
    # Keep connected gear outside the crown even if it reaches this height.
    inside = np.ones(len(xyz), dtype=bool)
    zone = ((xyz[:, 0] > 44) & (xyz[:, 0] < 57) & (abs(xyz[:, 1]) < 7)
            & (xyz[:, 2] > 89))
    np.logical_and.at(inside, labels, zone[triangles].all(1))
    return (high[labels] > 110) & inside[labels]


RULES = {
    'models/heroes_wip/ratking/ratking.vmdl_c': (
        '9c8828f6290ae66a1f0fe5a144d0337d2864020f7c0cf3b8401c9560c47547e6',
        'ratking_model', 2, crown_points, (
            '9752cac9e24f8fb0aec85fa084e032886749b57e6f0ad2e5d00ad2707cecf6a2',
            '9cdd32dab1c2585c688de816edbe502056be14976692322597fc797efb4ba780',
            '1f5c84350a3503a63ad1886b5fcb7d2ef58b9a6ecbb70577df48afe838278ea9',
            '87ee01382ce383120bf47769bed902aad147ff10f18b67aab8f719edf1744bc3',
        )),
    'models/heroes_staging/magician_v2/magician.vmdl_c': (
        '9bca0225e786e667d8a3189483f1f0057983a6cb29afd249617306d6f13c9936',
        'magician_body', 0, sinclair, (
            'b92ca1f1f48c55647e85d6fc113e2d485d7f5d48250f37a89f75d92e58892389',
            '1e840a8f0095dd8f6de4b25fa3821278f763162b533fc231ac2536ec6824c38d',
            'b3837a4fea7aadce80382ff304d6d88982055c69a082503b3774fd789be63c8a',
            '6d112198157b8e8b7476222804371189fa57d9ef8884975d0a8a72f01bf41fc1',
        )),
    'models/heroes_wip/doorman_v2/doorman.vmdl_c': (
        '14c1d02946f40d74107904ec1edc5b6b3a128e25b334424f07914e78f9c7b396',
        'doorman', 1, doorman, (
            'b1704be1db71003a21513f83a3800b9930edeaeaf55466c87726c831b9e44657',
            '36330d5f5ed94f6184da5425ffe748111342568578d41c4d67d0585ac8ee73bd',
            '025609853b3a133813ec1f1ef88fbe97e68ad80511f2d79537108bab6c4cb7e3',
            '1fe5dddeee5cfd87a89562014c4101407c0d5fc318d3c76e958881cbbbc6ec29',
        )),
    'models/heroes_staging/digger/digger.vmdl_c': (
        '1f93d66141af2b7839c98eb459f4fb5df28544216aa9a151a0d995a54a560261',
        'hat', 0, mo, (
            '6e27de25a7d95e44b32b15823f742bc787b50cdcb82fc983b152922ca8db3a89',
            '62f686ac0d73903c06b86406ad339ea61dc01a9e84d89c3328c6bc6acd9abe8a',
            'fac8f2e3e5f5a8ffdc3140e8e2e8dd4e9406e660b9b87bc0c17d1ca3b2bf3af3',
            'fac8f2e3e5f5a8ffdc3140e8e2e8dd4e9406e660b9b87bc0c17d1ca3b2bf3af3',
        )),
}
