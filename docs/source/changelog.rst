.. _changelog:

Changelog
#########

Unreleased
==========

Breaking Changes
----------------
* ``WaveTableInterface.tide_from_mapping`` returns the tide at each grid point,
  as documented: a vector holding the sum of the contributions of the waves. It
  returned a matrix (grid points, waves) holding the contribution of each wave.
  Code summing the columns of the former result must drop this sum.

Security
--------
* ``pyfes.config.load`` and ``pyfes.config.parse`` now read the configuration
  file with ``yaml.SafeLoader``. They used ``yaml.Loader``, which accepts the
  ``!!python/*`` tags: a file holding, for example,
  ``!!python/object/apply:os.system [...]`` ran the command with the rights of
  the user as soon as it was loaded. Only the standard YAML types are now
  built. Valid configuration files load as before; a file holding a Python
  tag raises a ``yaml.constructor.ConstructorError``. Users of earlier
  versions should only load configuration files from trusted sources.
* ``WaveTableInterface.tide_from_mapping`` no longer reads uninitialized
  memory. The contributions of the waves were added to an array that was never
  set to zero, so the values returned could be wrong. The threads also updated
  the same astronomical angles concurrently; the nodal corrections are now
  computed once, before the threads start.
* The interpolation of environment variables in a configuration file is now
  bounded. A string holding interpolated variables is limited to 4096
  characters (``pyfes.config.MAX_INTERPOLATION_LENGTH``); beyond, an
  ``InterpolationLengthError`` is raised before the string is built. YAML
  aliases are expanded only once and share their value, so repeating them no
  longer multiplies the memory and the time needed to load the file.
* The LGP tidal models raise a ``ValueError`` when ``index`` is ``None``,
  instead of crashing the interpreter.
* ``evaluate_tide`` raises a ``ValueError`` when ``tidal_model`` is ``None``,
  instead of crashing the interpreter.

Bug Fixes
---------
* Fixed the example ``examples/mitgcm_detiding.py``, which no longer ran: the
  function sent to the Dask workers can be serialized, and the date is given to
  ``tide_from_mapping`` as a ``datetime.datetime``. The maps titled M2 show M2
  instead of the first wave of the table (K1).
* Fixed the ``type`` key of the ``lgp`` configuration: ``type: lgp1`` was
  compared with the enum name ``LGP1`` instead of its value, so every LGP
  model was loaded as LGP2. LGP1 meshes can now be loaded. The example
  configuration ``examples/fes_lpg.yml``, which declared ``lgp1`` for an LGP2
  mesh, now declares ``lgp2``.
* Fixed the nodal corrections of ten minor constituents. The compound waves
  now follow the composition rule (Simon, 2013, eq. 6.55; IHO constituent
  list, Annex B): :math:`f` is the product of the factors of the components
  and :math:`u` the signed sum of their phases.

  - :math:`2MK_6 = 2M_2 + K_2`: :math:`f = f(M_2)^2 f(K_2)` instead of
    :math:`f(M_2)^3 f(K_2)`.
  - :math:`MSK_6 = M_2 + S_2 + K_2`: :math:`u = u(M_2) + u(K_2)` in both
    engines. The Darwin engine used the angle :math:`\nu'` of :math:`K_1`
    instead of :math:`\nu''`; the PERTH engine used
    :math:`u(M_2) - u(K_2)`, as R. Ray's PERTH5 does.
  - :math:`OQ_2 = O_1 + Q_1`: :math:`u = 4\xi - 2\nu` instead of 0.
  - :math:`2NM_6 = 2N_2 + M_2`: :math:`f = f(M_2)^3` instead of
    :math:`f(M_2)^4 f(L_2)`.
  - :math:`ML_4 = M_2 + L_2`: :math:`V` now includes the 180° of
    :math:`L_2` and :math:`u` its term :math:`-R`; its XDO code becomes
    ``DAZYZZB``.
  - :math:`SO_1 = S_2 - O_1`: :math:`u = -2\xi + \nu` instead of
    :math:`-\nu`.
  - :math:`MP_1 = M_2 - P_1`: the nodal corrections of :math:`M_2` instead of
    those of :math:`J_1`, which belonged to the astronomical term now
    modelled by :math:`\tau_1`.
  - :math:`\alpha_2`, :math:`\beta_1` and :math:`\beta_2` (added in 2026.10.0
    with the corrections of :math:`M_2` or :math:`O_1`) now use R. Ray's
    nodal corrections, as in the PERTH engine:
    :math:`f e^{iu} = 1 + 0.226 e^{iN}` for :math:`\beta_1`, and no nodal
    correction for :math:`\alpha_2` and :math:`\beta_2`.

  The Darwin engine was cross-checked against pyTMD and UTide (T_TIDE) over a
  nodal cycle. Predictions with the default FES settings (``SPLINE``
  inference) are unchanged; the ``LINEAR`` and ``FOURIER`` inferences of the
  Darwin engine infer :math:`\alpha_2`, :math:`\beta_1`, :math:`\beta_2` and
  :math:`SO_1`, whose contribution changes by at most 2 mm with FES2022. The
  PERTH engine with GOT5.6 is unaffected.

  .. warning::

      Harmonic constants of these ten constituents obtained with earlier
      versions (by harmonic analysis or in user atlases) are not consistent
      with the new nodal corrections and should be recomputed. For
      :math:`ML_4`, the 180° shift of :math:`V` reverses the sign of the
      constant.

* Fixed the nodal phase of :math:`M_1` in the Darwin engine. The term
  subtracted from :math:`u` was :math:`Q_a`, an amplitude factor converted to
  radians as if it were an angle in degrees (at most 1.1°), instead of the
  phase :math:`Q_u` (Schureman, 1958, eq. 194 and 196), which reaches ±21°:
  :math:`u = -\nu - Q_u`. Against the 7 lines of group 155 of the tidal
  potential (Cartwright-Tayler-Edden), the error over 2000-2056 falls from
  24 % to 1.5 %. The node factor :math:`f(M_1)` is unchanged. Predictions with
  the default FES settings (``SPLINE`` inference), which do not use
  :math:`M_1`, are unchanged, as is the PERTH engine with GOT5.6. The
  ``LINEAR`` and ``FOURIER`` inferences of the Darwin engine do infer
  :math:`M_1`: with FES2022 the prediction changes by up to 58 mm (13 mm at
  the 99th percentile), where the diurnal tide is strongest.

  .. warning::

      Harmonic constants of :math:`M_1` obtained with earlier versions of the
      Darwin engine (by harmonic analysis or in user atlases) are not
      consistent with the new nodal correction and should be recomputed.

Documentation
-------------
* Added a visual identity for FES: a logo (a triangular finite element holding
  water whose free surface is the sum of three tidal constituents), its
  horizontal version with the "FES" wordmark, light, dark and monochrome
  variants, and an SVG favicon that follows the browser colour scheme.
* Applied this identity to the Sphinx documentation without new dependencies:
  ``_static/css/fes.css`` maps the FES palette onto the
  ``pydata-sphinx-theme`` variables for light and dark modes, with system
  fonts only. Every text and link colour meets WCAG AA contrast (ratios are
  listed in the stylesheet). The home page has a logo banner, the navigation
  links to GitHub and conda-forge, and the footer has a slot for the official
  partner logos (see ``_static/partners/README.md``).

Distribution
------------
* Python 3.11 is no longer supported: pyfes now requires Python 3.12 or later
  and wheels are built for CPython 3.12, 3.13, 3.14 and 3.14t.

2026.10.0
=========
* Added the :math:`\tau_1`, :math:`\beta_1`, :math:`\gamma_2`,
  :math:`\alpha_2`, :math:`\beta_2` and :math:`\delta_2` constituents to the
  Darwin engine (105 constituents). Their arguments follow Schureman (1958)
  when listed (:math:`\tau_1`: Ref. A29, listed as :math:`MP_1`;
  :math:`\beta_1`: A21; :math:`\delta_2`: A54). The nodal corrections were
  validated against the PERTH engine over 1990-2030:

  - :math:`\beta_1` uses :math:`f(O_1)`, :math:`2\xi - \nu`; :math:`\alpha_2`
    and :math:`\beta_2` use :math:`f(M_2)`, :math:`2\xi - 2\nu`. They differ
    from PERTH by less than 4.3 % in amplitude and 3.6° in phase.
  - For :math:`\tau_1`, :math:`\gamma_2` and :math:`\delta_2`, Schureman's
    obliquity factors ignore dominant satellite lines of the tidal potential
    (up to 40 % in amplitude and 107° in phase from PERTH), so these waves
    use R. Ray's nodal corrections, identical to the PERTH engine.

  The ``ZERO``, ``LINEAR`` and ``FOURIER`` inference modes now also infer
  these constituents with the Darwin engine.

Build System
------------
* Generate ``include/fes/version.hpp`` with pure CMake (new
  ``cmake/FesVersion.cmake``) derived from the Git tags, so the project can be
  consumed as a Git submodule, via ``add_subdirectory()`` or ``FetchContent``
  without Python or ``setuptools_scm``. Python wheel builds still use
  ``setup.py``/``setuptools_scm`` as before. When consumed from a GitHub source
  archive (``.../archive/...zip``) -- which has no ``.git`` -- the version is
  recovered from ``.git_archival.txt``, whose placeholders are expanded by
  ``git archive`` via the ``export-subst`` attribute.
* Fixed discovery of ``netcdf-cxx4`` for the tide prediction example: rely on
  CMake's standard ``find_path``/``find_library`` search (which honours
  ``CMAKE_PREFIX_PATH``) instead of guessing the prefix from ``CONDA_PREFIX``,
  so the example builds reliably inside conda and mamba/micromamba
  environments.

Bug Fixes
---------
* Fixed the sign of the ``mean_c20`` constant in the long-period equilibrium
  computation (``LongPeriodEquilibrium::lpe_minus_n_waves``): the constant is
  now subtracted (``c20 = Y20 - mean_c20``, i.e. ``Y20 + 0.014432247 / f20``)
  as in the previous implementation, instead of being added. This removes a
  spurious offset of about -24.4 * h20 mm. The normalization by ``f20`` is
  unchanged. Long-period equilibrium values (and the tides derived from them)
  change accordingly.
* Added the missing ``<iterator>`` include (``std::back_inserter``) in the
  Darwin and PERTH wave tables, which broke the build with some standard
  library implementations.
* Fixed the ``ZERO``, ``LINEAR`` and ``FOURIER`` inference modes with the
  Darwin engine (the default of ``FESSettings``). They failed with
  ``IndexError: Constituent ID 'Tau1' not found in the wave table`` because
  the PERTH admittance scheme looked up constituents that the Darwin wave
  table does not define (Tau1, Beta1, Ups1, Gamma2, Alpha2, Beta2, Delta2,
  Node, MSm, MStm, Mqm). These constituents are now skipped, the reference
  frequencies are taken from the PERTH definitions when needed, and the
  equilibrium value of the 18.6-year node tide is used as the long-period
  reference. With ``ZERO``, only the supplied constituents contribute to the
  tide, as documented.
* Fixed environment variable interpolation in ``pyfes.config.load``. A value
  expanding to a string containing ``$`` (e.g. ``/data/fes$2022``), or
  referencing more than 10 variables without nesting, was wrongly rejected
  with ``InterpolationDepthError``. The limit of 10 now applies to the nesting
  depth only (`#60 <https://github.com/CNES/aviso-fes/pull/60>`_).
* Fixed Delta T (TT - UT1), used to convert UTC to TDT by the ``MEEUS`` and
  ``IERS`` astronomic formulae (``IERS`` is the default of the PERTH engine;
  the Schureman formulae used by default with FES atlases are not affected):

  - After its IERS table (2027-01-01T06:00Z), Delta T jumped by 48 s and then
    followed the Morrison & Stephenson (2004) parabola, 48 s to 65 s too high
    over 2027-2040. It now continues the least-squares trend of the last two
    years of IERS data (69.42 s in mid-2028, 69.73 s in mid-2030, 71.28 s in
    mid-2040) and blends into the parabola between 2050 and 2150. Predicted
    tides change by up to 1.1 mm over 2028-2035 where the tidal range
    reaches 7 m, and by 0.17 mm in the open ocean.
  - The polynomial of Espenak & Meeus for 1900-1920 was applied up to 1973
    (-534 s in 1950, -3397 s at the end of 1972). Delta T now follows the
    Espenak & Meeus (2006) polynomials of every era from -500 to 1973 (with
    the parabola before -500), joined smoothly to each other and to the IERS
    data. This also removes a 15 s jump in 1600.
  - The IERS table held yearly means stamped at the start of each year, half
    a year too early (biased by up to 0.57 s). It now holds calendar-month
    means stamped at the mean date of their days, within 7 ms of the daily
    IERS values. Tides computed since 1973 change by up to 10 µm.
  - ``fetch_delta_time`` can now be evaluated at compile time for every epoch
    in C++14 (GCC 11 or later). ``DeltaTEntry`` stores a Modified Julian Date
    (``mjd``) instead of a decimal year (``year``).
  - ``scripts/generate_delta_cpp.py`` generates the monthly table, accepts
    local copies of ``finals.all`` and ``leap-seconds.list``
    (``--finals``, ``--leap-seconds``) and records their SHA-256, so that the
    table can be regenerated identically.
* Fixed the signs of the :math:`T^3` and :math:`T^4` terms of the mean
  elongation of the Moon in the ``MEEUS`` formulae (Meeus, 1998, eq. 47.2).
  The mean longitudes of the Sun and of the solar perigee change by
  3.7e-6 degrees one century away from J2000.

2026.5.2
========

**Note:** Version ``2026.5.2`` is an alias for ``2026.5.1``. The original
``2026.5.1`` release was removed from PyPI due to an incorrect upload and
cannot be republished under the same version number. ``2026.5.2`` is published
with identical code and should be used in place of ``2026.5.1``.

2026.5.1
========

Bug Fixes
---------
* Fixed Darwin wave cloning to preserve the dynamic wave type when copying
  through ``WaveInterface`` pointers. The ``Wave::clone()`` implementation now
  dispatches to a virtual ``clone_impl()`` helper, with overrides for derived
  classes such as ``M1`` and ``L2`` so clones keep their concrete type instead
  of being sliced to ``Wave``.

2026.5.0
========

Performance
-----------
* Optimised the ``evaluate_tide`` hot path: faster wave-table indexing,
  reduced per-call allocations, vectorised LPE arguments, zero-copy numpy
  outputs from the Python bindings, and stack-allocated triangle storage
  for the LGP2 mesh interpolation. Median wall-clock improvements versus
  2026.4.0, measured on Apple Silicon (arm64): ~-25 % on small Cartesian
  batches (10 k-100 k points), ~-5 % on the 1 M-point Cartesian case, and
  ~-20 % to ~-30 % on LGP2 mesh interpolation across the same range.

2026.4.0
========

Distribution
------------
* **Binary wheels on PyPI**: pyfes is now distributed as pre-built wheels for
  Linux (manylinux_2_28 x86_64 and aarch64), macOS (arm64, deployment target
  13.4) and Windows (x86_64), removing the need to compile Boost, Eigen and
  the pybind11 extension locally. ``pip install pyfes`` is enough on all
  supported platforms.
* **Python 3.14 and free-threaded 3.14t support**: wheels are built for
  CPython 3.11, 3.12, 3.13, 3.14 and the free-threaded 3.14t build.
* **Pre-release routing**: PEP 440 pre-release tags (e.g. ``2026.4.0rc1``,
  ``2026.4.0.dev1``) are published to TestPyPI, while plain ``X.Y.Z`` tags
  go to the real PyPI index, both via OIDC Trusted Publishing.

Build System
------------
* Added a ``[tool.cibuildwheel]`` configuration so wheels can be reproduced
  locally with ``pipx run cibuildwheel``.
* Switched the Boost lookup to a CONFIG-mode ``find_package`` with a manual
  ``boost/version.hpp`` fallback, so builds work with CMake 4.x (which
  removed ``FindBoost.cmake``) and with the conda-forge ``libboost-headers``
  package used inside the manylinux container and on Windows.
* Forwarded ``Python3_EXECUTABLE`` to pybind11 and set
  ``Python3_FIND_STRATEGY=LOCATION`` so each cibuildwheel slot links the
  extension against the matching interpreter — fixes a case where the
  manylinux image's system Python was selected and produced a wheel with
  the wrong ABI tag.
* Made the non-editable build path absolute in ``setup.py`` so
  ``CMAKE_LIBRARY_OUTPUT_DIRECTORY`` is resolved correctly when CMake runs
  from the temporary build directory — fixes the free-threaded 3.14t wheels
  that previously shipped without the compiled extension.

Dependencies
------------
* Added ``pyyaml`` to the runtime dependencies (used by ``pyfes.config``).

2026.3.1
========

Build System
------------
* Fixed a build issue with Eigen 5.x by updating the CMake configuration to
  properly detect Eigen versions.

2026.3.0
========

Bug Fixes
---------
* Added case-insensitive NetCDF variable name resolution in the Python
  configuration loader (``src/pyfes/config.py``) to handle constituent
  variables such as ``MSf_amplitude`` vs ``Msf_amplitude`` while preserving
  exact-match preference and ambiguity detection.
* Added case-insensitive NetCDF variable name resolution in the C++ prediction
  example (``examples/prediction.cpp``), with explicit ambiguity checks when
  multiple variables differ only by case.

2026.2.0
========

.. important::

   **Major API Changes**: This release introduces the PERTH/Doodson prediction
   engine and significantly restructures the Python API. Existing code will
   require updates. See the Migration Guide below for details.

New Features
------------
* **Added PERTH/Doodson prediction engine**: Introduced support for the PERTH
  tidal prediction engine, which uses Doodson number classification with group
  modulations. This engine is compatible with GOT (Goddard Ocean Tide) models
  including GOT4.10, GOT5.5, and GOT5.6. The PERTH engine was developed by
  Dr. Richard Ray at NASA GSFC and supports 80 tidal constituents.

* **Dual prediction engine support**: The library now supports two prediction
  engines:

  * **FES/Darwin Engine**: Classical Darwin notation with Schureman nodal
    corrections (99 constituents). Compatible with FES2014 and FES2022 atlases.
  * **PERTH/Doodson Engine**: Doodson number classification with group
    modulations (80 constituents). Compatible with GOT atlases.

* **Automatic UTC to TT conversion**: The ``evaluate_tide()`` function no longer
  requires a ``leap_seconds`` parameter. The library now automatically converts
  UTC dates to Terrestrial Time (TT) using dynamically updated IERS tables that
  include leap second data and Earth rotation parameters (UT1-UTC).

Breaking Changes
----------------

* **Restructured Python API**: The API has been significantly reorganized:

  * ``pyfes.darwin`` and ``pyfes.perth`` submodules have been introduced for
    engine-specific constituents
  * ``pyfes.FESSettings`` for FES/Darwin engine configuration
  * ``pyfes.PerthSettings`` for PERTH/Doodson engine configuration
  * The generic ``pyfes.Settings`` class has been removed

* **Changed** ``pyfes.config.load()`` **return type**: Now returns a
  ``Configuration`` named tuple with ``models`` and ``settings`` attributes
  instead of a plain dictionary.

* **Changed** ``evaluate_tide()`` **signature**: The function signature has been
  simplified. The ``leap_seconds`` parameter has been removed since time
  conversion is now automatic. The ``num_threads`` parameter has been removed
  from the function call and is now configured through the ``settings`` object
  using the ``.with_num_threads()`` method.

  .. code-block:: python

     # Old API
     tide, lp, flags = pyfes.evaluate_tide(
         handler['tide'],
         dates,
         leap_seconds,
         lon,
         lat,
         settings,
         num_threads=0
     )

     # New API
     config = pyfes.config.load('config.yaml')
     tide, lp, flags = pyfes.evaluate_tide(
         config.models['tide'],
         dates,
         lon,
         lat,
         settings=config.settings,
     )

* **Configuration file changes**: Configuration files now support an ``engine``
  parameter to specify which prediction engine to use:

  .. code-block:: yaml

     tide:
       lgp:
         engine: fes  # or 'perth5' for GOT models, default is 'fes'
         path: ${FES_DATA}/ocean_tide.nc
         # ... other parameters

* **Source code reorganization**: Python source code has been moved from
  ``src/pyfes/`` and ``src/core/`` to ``src/python/pyfes/`` and
  ``src/python/core/`` respectively.

Migration Guide
~~~~~~~~~~~~~~~

**For basic tide evaluation:**

.. code-block:: python

   # Old code (2025.9.0)
   import pyfes
   import pyfes.config as config_handler

   config = config_handler.load('config.yaml')
   tide, lp, flags = pyfes.evaluate_tide(
       config['tide'],
       dates,
       leap_secons,
       lon,
       lat,
       settings,
       num_threads=0
   )

   # New code (2026.2.0)
   import pyfes

   config = pyfes.config.load('config.yaml')
   tide, lp, flags = pyfes.evaluate_tide(
       config.models['tide'],
       dates,
       lon,
       lat,
       settings=config.settings,
   )

**For custom runtime settings:**

.. code-block:: python

   # FES/Darwin engine
   settings = (
       pyfes.FESSettings()
       .with_astronomic_formulae(pyfes.Formulae.SCHUREMAN_ORDER_1)
       .with_time_tolerance(3600.0)
       .with_num_threads(0)
   )

   # PERTH/Doodson engine
   settings = (
       pyfes.PerthSettings()
       .with_group_modulations(True)
       .with_inference_type(pyfes.InterpolationType.LINEAR_ADMITTANCE)
       .with_astronomic_formulae(pyfes.Formulae.IERS)
       .with_num_threads(0)
   )

Documentation
-------------
* Added comprehensive prediction engines documentation comparing FES/Darwin and
  PERTH/Doodson engines.
* Added C++ API documentation with examples for both prediction engines.
* Added constituent reference tables with speeds and Doodson numbers.

Bug Fixes
---------
* **Fixed bounding box filtering for vertex interpolation in LGP models**:
  Resolved a bug where vertex interpolation in LGP tidal models didn't properly
  handle bounding box constraints.
* **Fixed Box construction when crossing dateline in LGP mesh triangle
  selection**: Resolved an issue where bounding box construction failed when
  crossing the international dateline.
* **Improved NetCDF reading performance**: Enhanced performance by loading
  selected indices directly rather than loading all elements before subsampling.

Testing
-------
* Added comprehensive test coverage for leap seconds handling.
* Added pickle serialization tests for configuration objects.

Build System
------------
* Reorganized source directory structure for clearer separation of Python
  bindings.

2025.9.0
========

.. important::

   **Git History Rewritten**: The git history has been rewritten to remove git
   LFS files. The test dataset is now hosted on osf.io and downloaded
   automatically during testing. **Existing clones of the repository must be
   deleted and cloned again** to avoid conflicts and ensure proper operation.

New Features
------------
* **Improved LGP extrapolation algorithm**: Previously, extrapolation for points
  outside the LGP mesh only used the single closest vertex. The new algorithm
  now considers multiple vertices within the maximum allowed distance, applying
  inverse distance weighting based on all nearby vertices. This provides
  smoother transitions in extrapolated regions and more accurate results near
  mesh boundaries. The quality flag reflects this change by returning a negative
  value equal to the number of vertices used in the extrapolation (limited to
  -127).
* **Enhanced quality flag reporting**: The quality flag now provides more
  detailed information for extrapolated values. A negative flag (e.g., -3)
  indicates that the value was extrapolated using that number of vertices (e.g.,
  3). This allows for a more precise assessment of data quality in extrapolated
  regions, particularly for LGP meshes. See the Breaking Changes section for
  details on the updated quality flag semantics.
* **Updated documentation**: The API documentation has been updated to reflect
  the new quality flag semantics and the improved LGP extrapolation algorithm.
* Added new tidal constituents: M1, M11, M12, M13, N2P, and L2P, with
  corresponding formulas, classes, and updates to constituent and wave handling.
* Enhanced Wave class to support initialization with Darwin parameters using a
  new Darwin builder pattern.
* Implemented IERS formula for astronomical angle calculations and added related
  tests.
* Added ``arcseconds`` function to convert angles from arcseconds to radians.

Breaking Changes
----------------

* **Removed the Quality enum**: The ``pyfes.Quality`` enum has been removed
  from the public API. Quality flags are now returned as integer values instead
  of enum constants.

  * ``pyfes.Quality.kUndefined`` (0) → ``0``
  * ``pyfes.Quality.kExtrapolated1`` (1) → ``-1`` (negative values indicate
    extrapolation)
  * ``pyfes.Quality.kExtrapolated2`` (2) → ``-2``
  * ``pyfes.Quality.kExtrapolated3`` (3) → ``-3``
  * ``pyfes.Quality.kInterpolated`` (4) → positive values (indicate
    interpolation using N data points)

* **Updated quality flag semantics**: Quality flags returned by interpolation
  functions now use a more intuitive system:

  * ``0``: Value is undefined (no data available)
  * **Positive values**: Value is interpolated using :math:`N` data points
    (where :math:`N` equals the quality flag value)
  * **Negative values**: Value is extrapolated using :math:`\lvert N\rvert`
    data points (where :math:`\lvert N\rvert` equals the absolute value)

* **API signature changes**: Functions that previously returned ``Quality``
  enum values now return ``int8_t`` or ``VectorInt8`` types. This affects:

  * ``evaluate_tide()`` return type changed from ``VectorQuality`` to
    ``VectorInt8``
  * ``AbstractTidalModel.interpolate()`` methods now return ``int`` instead of
    ``Quality``

* **Removed documentation**: The ``pyfes.core.Quality`` class documentation has
  been removed from the API reference.

Migration Guide
~~~~~~~~~~~~~~~

**For quality flag checking in user code:**

.. code-block:: python

   # Old code
   if quality == pyfes.Quality.kUndefined:
       # handle undefined
   elif quality == pyfes.Quality.kInterpolated:
       # handle interpolated
   elif quality in [pyfes.Quality.kExtrapolated1, pyfes.Quality.kExtrapolated2, pyfes.Quality.kExtrapolated3]:
       # handle extrapolated

   # New code
   if quality == 0:
       # handle undefined
   elif quality > 0:
       # handle interpolated (quality = number of data points used)
   elif quality < 0:
       # handle extrapolated (abs(quality) = number of data points used)

**For filtering interpolated vs extrapolated values:**

.. code-block:: python

   # Old code
   interpolated_mask = (quality == pyfes.Quality.kInterpolated)

   # New code
   interpolated_mask = (quality > 0)

Bug Fixes
---------

* Corrected mean_c20 and mean_c30 calculations for mass conservation in long
  period equilibrium.
* Updated expected values in tide tests for improved accuracy.
* Fixed handling of NaN values in Cartesian interpolation by resetting to
  undefined.
* Updated frequency documentation to reflect correct units in ``wave.hpp`` and
  ``wave_table.py``.
* Updated copyright year in LICENSE and corrected license type in ``setup.cfg``.

Documentation
-------------

* Improved documentation for formulae, wave constructors, and frequency units
  for clarity and consistency.

Build System
------------

* Updated pre-commit hook versions for pyupgrade and clang-format.

Testing
-------

* Added tests for new wave constituents and additional assertions for IERS
  astronomical angle calculations.

2025.4.1
========

Bug Fixes
---------
* Fixed bilinear interpolation function to return NaN instead of zero when no
  valid points are found (corrected issue where
  std::numeric_limits<std::complex<double>>::quiet_NaN() was incorrectly
  returning zero).

2025.4.0
========

Documentation
-------------
* Enhanced documentation for WaveTable class in wave_table.py to clarify usage
  and constituent ordering (#45).
* Updated module references in api.rst for type hints.
* Improved documentation comments in box.hpp and triangle.hpp for clarity.
* Updated latest release date link in README to point to the correct repository.

Compatibility
-------------
* Corrected compatibility with older versions of Eigen.

Build System
------------
* Updated flake8 and clang-format versions in pre-commit configuration.

2025.3.0
========

New Features
------------
* Add the keyword argument ``bbox`` to the function ``load_config`` to specify
  the bounding box of the region to load from the tidal model files.

Documentation
-------------
* Add examples for the new ``bbox`` keyword argument in the documentation.

2025.2.0
========

Bug Fixes
---------

* Fix the calculation of the quality flag from LGP models

New Features
------------

* Add evaluate_equilibrium_long_period function to the API
* Remove excluded constituents parameter from Settings class and related
  functions
* Allow dates before January 1st, 1972 to determine the leap seconds between
  TAI/UTC. In this case, a user warning is thrown and the leap seconds are set
  to 0.

Documentation
-------------

* enhance documentation and add examples for the LGP discretization

Miscellaneous
-------------

* Refactor type hinting and improve code clarity with TYPE_CHECKING imports

2025.1.0
========
* enhance Axis class to support circular properties and add circle degrees constant
* fix formatting and update mathematical notation in constituent.rst
* update leap-seconds.txt from https://hpiers.obspm.fr/iers/bul/bulc/ntp/leap-seconds.list
* Fix typo in the docstrings
* bug fix in the definition of the MK4 coefficients: nu' assigned instead of nu''

2024.12.0
=========

Bug Fixes
---------
* Fixed incorrect mapping between waves and their indices in sparse wave tables.

2024.11.1
=========

Build System
------------
* Add custom build backend and update documentation to use build option with
  pip.

Bug Fixes
---------
* Fix incorrect wave identifier mapping in harmonic analysis for sparse tables
  of constituents (`#36 <https://github.com/CNES/aviso-fes/issues/36>`_).

2024.11.0
=========

New Features
------------
* Added GitHub issue templates for bug reports and feature requests to improve
  user support and issue tracking.

Build System
------------
* Updated the pre-commit configuration to use the latest versions of hooks:
    * pre-commit updated from v4.6.0 to v5.0.0.
    * pyupgrade updated from v3.16.0 to v3.19.0.
    * flake8 updated from 7.1.0 to 7.1.1.
    * clang-format updated from v18.1.8 to v19.1.2.
    * mypy updated from v1.10.1 to v1.13.0.
* Disabled docformatter in pre-commit hooks.
* Set CMake policy CMP0167 to NEW for improved compatibility.

Documentation
-------------
* Added detailed introduction and data sections to the documentation.
* Included bibliography and credits in the documentation.
* Added configuration classes to the API reference:
    * pyfes.config.Common
    * pyfes.config.Cartesian
    * pyfes.config.LGP
* Updated examples with additional explanations and warnings regarding the use
  of tidal models.

Miscellaneous
-------------

* Minor updates and improvements to code comments and docstrings.

2024.6.0
========

New Features
------------

* Added support for the LGP discretization in the tidal model.
* Rewrote the library in C++ to enhance performance and maintainability.
* Rewrote the Python bindings to the C++ library using pybind11.
* Rewrote the documentation to reflect the changes in the library.
* Added support for the latest tide atlas files from AVISO and the latest
  tidal model FES 2022.
