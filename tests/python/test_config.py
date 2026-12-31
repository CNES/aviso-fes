# Copyright (c) 2026 CNES
#
# All rights reserved. Use of this source code is governed by a
# BSD-style license that can be found in the LICENSE file.
import pathlib
import shutil

import numpy
import pytest
import yaml

import pyfes


DATASET = pathlib.Path(__file__).parent / 'dataset'


def test_config_cartesian(tmp_path) -> None:
    """Test the configuration of the cartesian tide."""
    settings = f"""
radial:
    cartesian:
        paths:
            M2: {DATASET / 'M2_tide.nc'}
            K1: {DATASET / 'K1_tide.nc'}
            O1: {DATASET / 'O1_tide.nc'}
            P1: {DATASET / 'P1_tide.nc'}
            Q1: {DATASET / 'Q1_tide.nc'}
            S1: {DATASET / 'S1_tide.nc'}
        dynamic:
            - A5
"""
    settings_path = str(tmp_path / 'config.yaml')
    with open(settings_path, 'w', encoding='utf-8') as stream:
        stream.write(settings)
    config = pyfes.config.load(settings_path)
    assert 'radial' in config.models
    assert isinstance(config.settings, pyfes.FESSettings)


def test_config_lgp2(tmp_path) -> None:
    """Test the configuration of the lgp2 tide."""
    settings = f"""
tide:
    lgp:
        path: {DATASET / 'fes_2014.nc'}
        codes: lgp2
        amplitude: "{{constituent}}_amp"
        phase: "{{constituent}}_phase"
        type: lgp2
        constituents:
            - M2
            - K1
            - O1
            - P1
            - Q1
            - S1
        dynamic:
            - A5
"""
    settings_path = str(tmp_path / 'config.yaml')
    with open(settings_path, 'w', encoding='utf-8') as stream:
        stream.write(settings)
    config = pyfes.config.load(settings_path)
    assert 'tide' in config.models
    assert isinstance(config.settings, pyfes.FESSettings)


@pytest.mark.parametrize(
    ('lgp_type', 'expected'),
    [
        ('lgp1', pyfes.core.tidal_model.LGP1Complex64),
        ('lgp2', pyfes.core.tidal_model.LGP2Complex64),
    ],
)
def test_config_lgp_type(lgp_type, expected) -> None:
    """Test that the ``type`` key selects the LGP discretization."""
    config = pyfes.config.LGP(path='model.nc', type=lgp_type)
    assert config._lgp_class(numpy.dtype(numpy.complex64)) is expected


def test_config_lgp_unknown_type() -> None:
    """Test that an unknown LGP type is rejected."""
    with pytest.raises(ValueError, match='Unknown LGP type'):
        pyfes.config.LGP(path='model.nc', type='LGP1')


def test_config_path_holding_a_dollar(tmp_path, monkeypatch) -> None:
    """Test a model path expanded from a variable holding a dollar sign."""
    directory = tmp_path / 'fes$2022'
    directory.mkdir()
    shutil.copy(DATASET / 'fes_2014.nc', directory)
    monkeypatch.setenv('FES_TEST_DIR', str(directory))
    settings = """
tide:
    lgp:
        path: ${FES_TEST_DIR}/fes_2014.nc
        codes: lgp2
        amplitude: "{constituent}_amp"
        phase: "{constituent}_phase"
        type: lgp2
        constituents:
            - M2
        dynamic:
            - A5
"""
    settings_path = str(tmp_path / 'config.yaml')
    with open(settings_path, 'w', encoding='utf-8') as stream:
        stream.write(settings)
    config = pyfes.config.load(settings_path)
    assert 'tide' in config.models


def test_config_expand_more_variables_than_the_depth(monkeypatch) -> None:
    """Test a value holding more variables than the interpolation depth."""
    indices = range(pyfes.config.MAX_INTERPOLATION_DEPTH + 1)
    for index in indices:
        monkeypatch.setenv(f'FES_TEST_{index}', str(index))
    rawval = '/'.join(f'${{FES_TEST_{index}}}' for index in indices)
    assert pyfes.config._expand(rawval) == '/'.join(
        str(index) for index in indices
    )


def test_config_expand_nested_variables(monkeypatch) -> None:
    """Test a variable referencing another variable."""
    monkeypatch.setenv('FES_TEST_ROOT', '/data')
    monkeypatch.setenv('FES_TEST_MODEL', '${FES_TEST_ROOT}/fes2022')
    assert (
        pyfes.config._expand('${FES_TEST_MODEL}/M2_tide.nc')
        == '/data/fes2022/M2_tide.nc'
    )


def test_config_expand_nesting_up_to_the_depth(monkeypatch) -> None:
    """Test variables nested as deep as, then deeper than, the depth."""
    depth = pyfes.config.MAX_INTERPOLATION_DEPTH
    for index in range(depth):
        monkeypatch.setenv(f'FES_TEST_{index}', f'${{FES_TEST_{index + 1}}}')
    monkeypatch.setenv(f'FES_TEST_{depth}', 'leaf')
    assert pyfes.config._expand('${FES_TEST_1}') == 'leaf'
    with pytest.raises(pyfes.config.InterpolationDepthError):
        pyfes.config._expand('${FES_TEST_0}')


def test_config_expand_self_referencing_variable(monkeypatch) -> None:
    """Test a variable defining itself."""
    monkeypatch.setenv('FES_TEST_LOOP', '${FES_TEST_LOOP}')
    with pytest.raises(pyfes.config.InterpolationDepthError):
        pyfes.config._expand('${FES_TEST_LOOP}')


def test_config_expand_undefined_variable(monkeypatch) -> None:
    """Test a variable missing from the environment."""
    monkeypatch.delenv('FES_TEST_UNDEFINED', raising=False)
    with pytest.raises(pyfes.config.InterpolationError):
        pyfes.config._expand('${FES_TEST_UNDEFINED}')


def test_config_rejects_python_tags(tmp_path) -> None:
    """Test that a configuration file cannot construct Python objects."""
    settings_path = tmp_path / 'config.yaml'
    settings_path.write_text(
        'tide: !!python/object/apply:os.getcwd []\n', encoding='utf-8'
    )
    with pytest.raises(yaml.constructor.ConstructorError):
        pyfes.config.parse(settings_path)


def test_config_expand_too_long(monkeypatch) -> None:
    """Test the limit on the length of an interpolated value."""
    limit = pyfes.config.MAX_INTERPOLATION_LENGTH
    monkeypatch.setenv('FES_TEST_VALUE', 'x' * limit)
    assert pyfes.config._expand('${FES_TEST_VALUE}') == 'x' * limit
    with pytest.raises(pyfes.config.InterpolationLengthError):
        pyfes.config._expand('${FES_TEST_VALUE}/')
    # A string without any reference to a variable is not limited.
    rawval = '$' * (limit + 1)
    assert pyfes.config._expand(rawval) == rawval


def test_config_expand_exponential_nesting(monkeypatch) -> None:
    """Test nested variables whose expansion grows exponentially."""
    depth = pyfes.config.MAX_INTERPOLATION_DEPTH
    for index in range(depth - 1):
        monkeypatch.setenv(
            f'FES_TEST_{index}', f'${{FES_TEST_{index + 1}}}' * 100
        )
    monkeypatch.setenv(f'FES_TEST_{depth - 1}', 'leaf')
    with pytest.raises(pyfes.config.InterpolationLengthError):
        pyfes.config._expand('${FES_TEST_0}')


def test_config_parse_expands_aliases_once(tmp_path, monkeypatch) -> None:
    """Test that the aliases of a string share a single expanded value."""
    monkeypatch.setenv('FES_TEST_ROOT', '/data')
    settings_path = tmp_path / 'config.yaml'
    settings_path.write_text(
        'a: &path ${FES_TEST_ROOT}/fes\nb: [*path, *path]\nc: 1\n',
        encoding='utf-8',
    )
    settings = pyfes.config.parse(settings_path)
    assert settings == {'a': '/data/fes', 'b': ['/data/fes'] * 2, 'c': 1}
    assert settings['a'] is settings['b'][0] is settings['b'][1]


def test_config_parse_nested_aliases(tmp_path) -> None:
    """Test that nested aliases are not traversed several times."""
    depth = 60
    lines = ['l0: &l0 [leaf]']
    lines += [
        f'l{index}: &l{index} [*l{index - 1}, *l{index - 1}]'
        for index in range(1, depth)
    ]
    settings_path = tmp_path / 'config.yaml'
    settings_path.write_text('\n'.join(lines), encoding='utf-8')
    # Without sharing, the last level would hold 2**59 strings.
    item = pyfes.config.parse(settings_path)[f'l{depth - 1}']
    for _ in range(depth - 1):
        assert item[0] is item[1]
        item = item[0]
    assert item == ['leaf']


def test_config_parse_recursive_alias(tmp_path) -> None:
    """Test a sequence holding itself."""
    settings_path = tmp_path / 'config.yaml'
    settings_path.write_text('a: &a [*a]\n', encoding='utf-8')
    item = pyfes.config.parse(settings_path)['a']
    assert item[0] is item
