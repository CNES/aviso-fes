# Copyright (c) 2026 CNES
#
# All rights reserved. Use of this source code is governed by a
# BSD-style license that can be found in the LICENSE file.
import concurrent.futures
import datetime
import pathlib
import random
import threading
import time

import netCDF4
import numpy
import pytest

from pyfes import core

from .. import is_free_threaded


DATASET_DIR = pathlib.Path(__file__).parent.parent.parent / 'dataset'
FES_TIDE_TIME_SERIES = DATASET_DIR / 'fes_tide_time_series.nc'


def test_constructor() -> None:
    wt = core.wave_table_factory(core.DARWIN)
    assert len(wt) == 105
    assert len(wt.waves()) == 105
    with pytest.raises(
        ValueError,
        match='unknown constituent name: __M2__',
    ):
        wt['__M2__']

    constituent_list = ('M2', 'S2', 'N2', 'K1', 'O1', 'Q1')
    wt = core.wave_table_factory(core.DARWIN, constituent_list)
    assert len(wt) == 6
    assert sorted(x.name for x in wt.waves()) == sorted(constituent_list)
    assert sorted(wt.constituents) == sorted(constituent_list)
    assert sorted(item.name for item in wt.waves()) == sorted(
        wt[item].name for item in constituent_list
    )
    assert 'Q1' in wt
    assert 'XX' not in wt


def test_wave() -> None:
    aa = core.AstronomicAngle()
    aa.update(datetime.datetime(2000, 1, 1))
    wt = core.wave_table_factory(core.DARWIN, ['M2'])
    wave = wt['M2']
    assert wave.frequency() * 24 == pytest.approx(12.140833182614747, 1e-6)
    assert wave.type == core.SHORT_PERIOD


def test_select_waves_for_analysis() -> None:
    wt = core.wave_table_factory(core.DARWIN)
    # For a 15-day record: M₂ and S₂ should both be selected
    # (their separation period is ~14.77 days < 15 days)
    selected_waves = wt.select_waves_for_analysis(15 * 86400)
    assert 'M2' in selected_waves
    assert 'S2' in selected_waves
    # For a 14-day record: only one of M2/S2 should survive
    selected_waves = wt.select_waves_for_analysis(14 * 86400)
    m2_selected = 'M2' in selected_waves
    s2_selected = 'S2' in selected_waves
    assert m2_selected != s2_selected, (
        'M2 and S2 should not both be selected for a 14-day record'
    )
    # For a 30-day record: K1 and P1 should not both be selected
    # (separation requires ~182 days)
    selected_waves = wt.select_waves_for_analysis(30 * 86400)
    k1_selected = 'K1' in selected_waves
    p1_selected = 'P1' in selected_waves
    assert k1_selected != p1_selected, (
        'K1 and P1 should not both be selected for a 30-day record'
    )
    # Long-period waves (e.g., Mm, Mf) should be rejected for records shorter
    # than their periods
    mm_period = wt['Mm'].period
    selected_waves = wt.select_waves_for_analysis(int(mm_period * 3600))
    assert 'Mm' not in selected_waves, (
        'Mm should not be selected for records shorter than its period'
    )
    selected_waves = wt.select_waves_for_analysis(int(mm_period * 3600 + 1))
    assert 'Mm' in selected_waves, (
        'Mm should be selected for records longer than its period'
    )


def test_harmonic_analysis() -> None:
    with netCDF4.Dataset(FES_TIDE_TIME_SERIES) as dataset:
        time = dataset['time'][:].astype('datetime64[us]')
        h = dataset['ocean'][:] * 1e-2

    wt = core.wave_table_factory(
        core.DARWIN,
        [
            'Mm',
            'Mf',
            'Mtm',
            'MSqm',
            '2Q1',
            'Sigma1',
            'Q1',
            'Rho1',
            'O1',
            'MP1',
            'M11',
            'M12',
            'M13',
            'Chi1',
            'Pi1',
            'P1',
            'S1',
            'K1',
            'Psi1',
            'Phi1',
            'Theta1',
            'J1',
            'OO1',
            'MNS2',
            'Eps2',
            '2N2',
            'Mu2',
            '2MS2',
            'N2',
            'Nu2',
            'M2',
            'MKS2',
            'Lambda2',
            'L2',
            '2MN2',
            'T2',
            'S2',
            'R2',
            'K2',
            'MSN2',
            'Eta2',
            '2SM2',
            'MO3',
            '2MK3',
            'M3',
            'MK3',
            'N4',
            'MN4',
            'M4',
            'SN4',
            'MS4',
            'MK4',
            'S4',
            'SK4',
            'R4',
            '2MN6',
            'M6',
            'MSN6',
            '2MS6',
            '2MK6',
            '2SM6',
            'MSK6',
            'S6',
            'M8',
            'MSf',
            'Ssa',
            'Sa',
        ],
    )
    f, vu = wt.compute_nodal_modulations(time)
    w = wt.harmonic_analysis(h, f, vu)
    delta = h - wt.tide_from_tide_series(time, w)

    assert delta.mean(), pytest.approx(0, rel=1e-16)
    assert delta.std(), pytest.approx(0, rel=1e-12)


@pytest.mark.parametrize('mean', [0.0, 50.0])
def test_harmonic_analysis_with_mean(mean) -> None:
    """A non-zero mean of the sea level does not bias the constituents."""
    time = numpy.arange(
        numpy.datetime64('2020-01-01'),
        numpy.datetime64('2021-01-01'),
        numpy.timedelta64(1, 'h'),
    ).astype('datetime64[us]')
    names = ['Sa', 'Ssa', 'Mm', 'Mf', 'Q1', 'O1', 'K1', 'N2', 'M2', 'S2']
    wt = core.wave_table_factory(core.DARWIN, names)
    f, vu = wt.compute_nodal_modulations(time)
    expected = numpy.array(
        [
            (10.0 + 5.0 * ix) * numpy.exp(1j * numpy.radians(30.0 + 40.0 * ix))
            for ix in range(len(names))
        ]
    )
    h = mean + numpy.sum(
        f
        * (
            expected.real[:, numpy.newaxis] * numpy.cos(vu)
            + expected.imag[:, numpy.newaxis] * numpy.sin(vu)
        ),
        axis=0,
    )
    w = wt.harmonic_analysis(h, f, vu)
    numpy.testing.assert_allclose(w, expected, atol=1e-8)


def test_harmonic_analysis_with_empty_table() -> None:
    time = numpy.arange(
        numpy.datetime64('2018-01-01'),
        numpy.datetime64('2018-03-01'),
        3600,
        dtype='datetime64[s]',
    )
    h = numpy.random.default_rng().random(time.shape[0])

    wt = core.wave_table_factory(
        core.DARWIN, ['M2', 'S2', 'N2', 'K1', 'O1', 'Q1']
    )
    w = wt.harmonic_analysis(h, *wt.compute_nodal_modulations(time))
    assert numpy.all(~numpy.isnan(wt.tide_from_tide_series(time, w)))

    wt = core.wave_table_factory(core.DARWIN)
    w = wt.harmonic_analysis(h, *wt.compute_nodal_modulations(time))
    assert numpy.all(~numpy.isnan(wt.tide_from_tide_series(time, w)))


@pytest.mark.parametrize('engine', [core.DARWIN, core.DOODSON])
@pytest.mark.parametrize('num_threads', [0, 1, 4])
def test_tide_from_mapping(engine, num_threads) -> None:
    """The mapping holds the tide, sum of the waves, at each grid point."""
    wt = core.wave_table_factory(engine, ['O1', 'K1', 'N2', 'M2', 'S2'])
    date = numpy.datetime64('2020-03-04T05:06:07', 'us')
    rng = numpy.random.default_rng(0)
    shape = (len(wt), 1000)
    wave = rng.normal(size=shape) + 1j * rng.normal(size=shape)
    f, vu = wt.compute_nodal_modulations(numpy.array([date]))
    expected = numpy.sum(
        f * (wave.real * numpy.cos(vu) + wave.imag * numpy.sin(vu)), axis=0
    )

    # The memory released by the previous call is reused by the next one: the
    # result must not depend on its content.
    for _ in range(5):
        tide = wt.tide_from_mapping(date.item(), wave, num_threads=num_threads)
        assert tide.shape == (shape[1],)
        numpy.testing.assert_allclose(tide, expected, atol=1e-12)
        tide[:] = numpy.nan
        del tide

    numpy.testing.assert_allclose(
        wt.tide_from_tide_series(numpy.array([date]), wave[:, 0]),
        expected[0],
        atol=1e-12,
    )


def benchmark_wave_table_operations():
    """Benchmark operations that should be GIL-free."""

    def compute_nodal_modulations(dates):
        wave_table = core.wave_table_factory(core.DARWIN)
        return wave_table.compute_nodal_modulations(dates)

    # Setup test data
    n_dates = 1000
    dates = numpy.array(
        [
            numpy.datetime64('2024-01-01T00:00:00') + numpy.timedelta64(i, 'h')
            for i in range(n_dates)
        ]
    )
    # Single-threaded benchmark
    start = time.time()
    _ = compute_nodal_modulations(dates)
    single_time = time.time() - start

    # Multi-threaded benchmark
    start = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        futures = [
            executor.submit(compute_nodal_modulations, dates[i::4])
            for i in range(4)
        ]
        _ = [f.result() for f in futures]
    multi_time = time.time() - start

    speedup = single_time / multi_time
    print(f'Single-threaded: {single_time:.3f}s')
    print(f'Multi-threaded: {multi_time:.3f}s')
    print(f'Speedup: {speedup:.2f}x')

    return speedup


def test_performance_improvement() -> None:
    """Test that free-threading provides performance benefits."""
    if not is_free_threaded():
        pytest.skip('Free-threading not available')

    speedup = benchmark_wave_table_operations()
    assert speedup > 1


def test_concurrent_wave_table_access() -> None:
    """Stress test concurrent access to wave tables."""
    errors = []
    results = []

    def worker(worker_id) -> None:
        rng = numpy.random.default_rng(seed=worker_id)
        try:
            # Create independent wave table
            wave_table = core.wave_table_factory(
                core.DARWIN, ['S1', 'S2', 'M2', 'K1', 'O1']
            )

            # Perform various operations
            for _ in range(50):
                # Random operations
                operation = random.choice(
                    ['keys', 'values', 'harmonic_analysis']
                )

                if operation == 'keys':
                    keys = wave_table.constituents
                    assert len(keys) > 0

                elif operation == 'values':
                    values = wave_table.waves()
                    assert len(values) > 0

                elif operation == 'harmonic_analysis':
                    dates = rng.integers(0, int(1e6), 10).astype(
                        'datetime64[us]'
                    )
                    f, vu = wave_table.compute_nodal_modulations(dates)
                    h = rng.random((10,))
                    result = wave_table.harmonic_analysis(h, f, vu)
                    assert result.shape == (5,)

                # Small delay to increase chance of race conditions
                time.sleep(0.001)

            results.append(f'Worker {worker_id} completed successfully')

        except Exception as e:
            errors.append(f'Worker {worker_id} failed: {e!s}')

    # Run many concurrent workers
    num_workers = 16
    threads = []

    for i in range(num_workers):
        thread = threading.Thread(target=worker, args=(i,))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

    # Check results
    assert len(errors) == 0, f'Errors occurred: {errors}'
    assert len(results) == num_workers, (
        f'Expected {num_workers} results, got {len(results)}'
    )
