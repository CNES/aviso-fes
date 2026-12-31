# Copyright (c) 2026 CNES
#
# All rights reserved. Use of this source code is governed by a
# BSD-style license that can be found in the LICENSE file.
import pathlib

import numpy
import pytest

from pyfes import core, evaluate_tide
import pyfes.config as config_handler


DATASET = pathlib.Path(__file__).parent / 'dataset'


def test_evalute_tide_lgp2(tmp_path) -> None:
    """Test the evaluation of the tide using LPG2 mesh."""
    config = f"""
tide:
    lgp:
        path: {DATASET / 'fes_2014.nc'}
        codes: lgp2
        amplitude: "{{constituent}}_amp"
        phase: "{{constituent}}_phase"
        type: lgp2
        constituents:
            - 2N2
            - K1
            - K2
            - M2
            - N2
            - O1
            - P1
            - Q1
            - S1
            - S2
"""
    config_path = str(tmp_path / 'config.yaml')
    with open(config_path, 'w', encoding='utf-8') as stream:
        stream.write(config)
    handler = config_handler.load(config_path)

    dates = numpy.empty((24,), dtype='M8[ms]')
    lons = numpy.empty((24,), dtype=numpy.float64)
    lats = numpy.empty((24,), dtype=numpy.float64)

    for hour in range(24):
        dates[hour] = numpy.datetime64(f'1983-01-01T{hour:02d}:00:00')
        lons[hour] = -7.688
        lats[hour] = 59.195
    tide, _, _ = evaluate_tide(
        handler.models['tide'],
        dates,
        lons,
        lats,
        settings=handler.settings,
    )
    assert tide.shape == (24,)


@pytest.mark.parametrize(
    ('model', 'codes_per_triangle'),
    [
        (core.tidal_model.LGP1Complex64, 3),
        (core.tidal_model.LGP1Complex128, 3),
        (core.tidal_model.LGP2Complex64, 6),
        (core.tidal_model.LGP2Complex128, 6),
    ],
)
def test_lgp_without_index(model, codes_per_triangle) -> None:
    """Test that a missing index raises an exception instead of crashing."""
    codes = numpy.zeros((2, codes_per_triangle), dtype=numpy.int32)
    with pytest.raises(ValueError, match='index must not be null'):
        model(index=None, codes=codes)
