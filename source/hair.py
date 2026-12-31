"""Whole hair and accessory pieces hidden by fitted hats at every mesh detail."""
import numpy as np

import wraith


def _rear_islands(xyz, ix, limit, floor=None):
    """Select entire connected rear pieces. Never cut through the scalp."""
    labels = wraith.islands(xyz, ix)
    rear = xyz[:, 0] < limit
    if floor is not None:
        rear &= xyz[:, 2] > floor
    inside = np.ones(len(xyz), dtype=bool)
    np.logical_and.at(inside, labels, rear[ix].all(axis=1))
    return inside[labels]


def celeste_charms(xyz, ix, lod):
    # Four ponytail ornaments, preserving the clips fastened to her head.
    return _rear_islands(xyz, ix, -8)


def celeste_tail(xyz, ix, lod):
    # All 17 locks end behind X = -4.47. The scalp reaches forward.
    return _rear_islands(xyz, ix, -4)


def celeste_bow(xyz, ix, lod):
    # Bow and trailing ribbons. Exclude earrings, collar and jacket.
    return _rear_islands(xyz, ix, -3.5, 73)


def paige_tail(xyz, ix, lod):
    # Preserve fringe, side locks and the shell that closes the scalp.
    return _rear_islands(xyz, ix, -4)


def paige_tie(xyz, ix, lod):
    # Keep the glasses and bridge in this draw.
    return _rear_islands(xyz, ix, -3)


def bebop_cable(xyz, ix, lod):
    """Only the loop above the rear housing moves with headCable_jiggle."""
    labels = wraith.islands(xyz, ix)
    # The tip identifies the whole cable, including its rigid ends. Leave
    # the smaller hinge beneath it and the rest of the head draw intact.
    tips = np.unique(labels[xyz[ix, 2].max(axis=1) > 105.85])
    if len(tips) != 1:
        raise ValueError('Expected one Bebop head cable')
    mask = labels == tips[0]
    loop = xyz[ix[mask]]
    if (loop[:, :, 0].min() < -2.8 or loop[:, :, 0].max() > 2.1
            or np.abs(loop[:, :, 1]).max() > 1.3 or loop[:, :, 2].min() < 100.3):
        raise ValueError('Bebop cable extends outside the rear housing')
    return mask


def geist_pin(xyz, ix, lod):
    # The nine islands of the green comb sit high on the right temple.
    # Select whole pieces of the clothes draw only. Earrings hang below.
    labels = wraith.islands(xyz, ix)
    low = np.full(len(xyz), np.inf)
    side = np.full(len(xyz), -np.inf)
    np.minimum.at(low, labels, xyz[ix, 2].min(1))
    np.maximum.at(side, labels, xyz[ix, 1].max(1))
    return (low[labels] > 93.5) & (side[labels] < -3.25)


# Each index buffer maps draw numbers to selectors and pins the full output
# at every level. Paige shares one buffer across all six draws of the head.
TRIMS = {
    'models/heroes_staging/bebop/bebop.vmdl_c': (
        '4a28bec1814c68ece29700a58ffc196919d8a7c95f83bc6ef37963d435e9b30a',
        'body', {
            4: ({4: bebop_cable}, (
                '08f7aa2b5b3ec41163b9050c694de2f2e0bdce16e1f2078866dce92bab3c23f1',
                '57dcbf5c97c5e04f4d265378ae86efc05e7180e3c62d02ee27d18cf31b0bdd59',
                '505d5e215d2b6917dfbaac1ff11cc919b1e8efa2cad92681c9572a7817d98349',
            )),
        }),
    'models/heroes_wip/geist/geist.vmdl_c': (
        '2ba25ecd98ec6503c46e1aab3de9b895ba2fce8055cb205c27355b42c74de1b7',
        'ghost', {
            3: ({3: geist_pin}, (
                '891935c37cae5cf07e346eeec5cfd4d102f7fe6697d39bd579538abaf6b50322',
                'e6ea4de959be6d5e89bb579e051dfb72b7602e30047c1ee86d1ae15c26ba7ff9',
                '4683a251b6e4df4e8f886599657d4bf38873631b9a66cdef8373ec8c2e8a0ea3',
            )),
        }),
    'models/heroes_wip/bookworm/bookworm.vmdl_c': (
        '1180b0d8bbe6a0a8690ae3419f0960c88076769d4dbfe608497993db84b8b45d',
        'head', {
            0: ({0: paige_tie, 2: paige_tail}, (
                '48690452244488964c732a47234e15aeb2513bd93d4cdf1697940a0581d1e6e0',
                '7ae2737b5288c4a8f115c4cad689e645c744de054591f13c634d945db4318483',
                'f2390eb35520f76e84b900917d3f823a1ac18e20dc8ad5a6f66ed1e05bc59623',
                'f92c800386611288b766b27135d3002c6a44b45f268d15dc505ebc9e3115a62d',
            )),
        }),
    'models/heroes_wip/unicorn/unicorn.vmdl_c': (
        '35a2761c06acbe5a276e4592916364566e59b348a9f53499cfb73b6357fd7f27',
        'unicorn_body', {
            3: ({3: celeste_charms}, (
                '8fa1763358549bc931c641e8d72b4512107c877e1fd045b3fd20476ae25a8174',
                'a24a35936bf69c85523e7e44ddb8564a284dec11e0647172e4759b64d5add3f6',
                'e63f084615db211529313874e4ee603859efdb5cd48d3ced9f5cb790c8cf4d6e',
                '4550bd8c88c062d1ba9c8e4fb4328d26df358ff94e05feddf46449e301f0536c',
            )),
            4: ({4: celeste_tail}, (
                '684fc7b5c9cd28938327a93609f5fb43539a8bb87a588f324fe9a4d2d77487d5',
                '80b281dfb8adff31c40a1ef61af0ea0facd82241232845e3671bb08e64f2ccbc',
                '3e5fcf33202c8f86a24907dfdbcfe144e8a147503c6a83c95b5aa21e4fc63412',
                '33bb20dcd4c3e72cb3a683cf059e8a1010fed2d3a0fb2a21133cdd7c507a0806',
            )),
            5: ({5: celeste_bow}, (
                '430fe60cfa06ebc5fc9b36239c70b2658d6089a33b3338cbe95b4372ca99c8f3',
                '573d59cdd20aae805aa6ca5a6653ce5dadd595149c2a5b83d67855942079cdcf',
                '264c74efcc60d9f28dc00a18828f281865688aa8e7802636247c7c1dfda88f92',
                'efd1a3a7a5bfff55e7cac4fb1ca170cfcd53c547e02cd82eb5723972676c2bba',
            )),
        }),
}
