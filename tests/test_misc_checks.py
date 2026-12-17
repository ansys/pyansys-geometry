# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import warnings

import numpy as np
from pint import Quantity
import pytest

from ansys.geometry.core.connection.backend import BackendType
from ansys.geometry.core.errors import GeometryRuntimeError
from ansys.geometry.core.math import Point3D, UnitVector3D
from ansys.geometry.core.misc import (
    UNITS,
    RayfireOptions,
    TessellationOptions,
    auxiliary,
    check_is_float_int,
    check_ndarray_is_float_int,
    check_ndarray_is_non_zero,
    check_ndarray_is_not_none,
    check_pint_unit_compatibility,
    check_type,
    check_type_equivalence,
    deprecated_argument,
    kwargs_passed_not_accepted,
    min_backend_version,
    not_supported_on_headless,
)
from ansys.geometry.core.misc.checks import _build_deprecation_message
from ansys.geometry.core.misc.measurements import Angle, Distance
from ansys.geometry.core.misc.options import (
    AnalysisType,
    FMDExportOptions,
    PMDBAttachWeightClass,
    PMDBExportOptions,
    PMDBImportParameterType,
    PMDBMixedPartExportType,
    PMDBPlugInFacetQuality,
    PMDBTargetApplication,
)


def test_tessellation_options():
    # Testing tessellation options with Real values
    tessellation_options = TessellationOptions(
        surface_deviation=0.01,
        angle_deviation=0.1,
        curve_deviation=0.005,
        max_aspect_ratio=2.0,
        max_edge_length=5.0,
        watertight=True,
    )
    assert isinstance(tessellation_options.surface_deviation, Distance)
    assert isinstance(tessellation_options.angle_deviation, Angle)
    assert isinstance(tessellation_options.curve_deviation, Distance)
    assert isinstance(tessellation_options.max_edge_length, Distance)
    assert tessellation_options.surface_deviation.value.m_as("m") == 0.01
    assert tessellation_options.angle_deviation.value.m_as("rad") == 0.1
    assert tessellation_options.curve_deviation.value.m_as("m") == 0.005
    assert tessellation_options.max_aspect_ratio == 2.0
    assert tessellation_options.max_edge_length.value.m_as("m") == 5.0
    assert tessellation_options.watertight is True

    # Testing tessellation options with Distance and Angle objects
    tessellation_options_with_measurements = TessellationOptions(
        surface_deviation=Distance(0.02, UNITS.meter),
        angle_deviation=Angle(0.2, UNITS.radian),
        curve_deviation=Distance(0.01, UNITS.meter),
        max_aspect_ratio=3.0,
        max_edge_length=Distance(10.0, UNITS.meter),
        watertight=False,
    )
    assert isinstance(tessellation_options_with_measurements.surface_deviation, Distance)
    assert isinstance(tessellation_options_with_measurements.angle_deviation, Angle)
    assert isinstance(tessellation_options_with_measurements.curve_deviation, Distance)
    assert isinstance(tessellation_options_with_measurements.max_edge_length, Distance)
    assert tessellation_options_with_measurements.surface_deviation.value.m_as(UNITS.m) == 0.02
    assert tessellation_options_with_measurements.angle_deviation.value.m_as(UNITS.rad) == 0.2
    assert tessellation_options_with_measurements.curve_deviation.value.m_as(UNITS.m) == 0.01
    assert tessellation_options_with_measurements.max_aspect_ratio == 3.0
    assert tessellation_options_with_measurements.max_edge_length.value.m_as(UNITS.m) == 10.0
    assert tessellation_options_with_measurements.watertight is False

    # Testing tessellation options with Quantity objects
    tessellation_options_with_quantities = TessellationOptions(
        surface_deviation=Quantity(0.03, UNITS.meter),
        angle_deviation=Quantity(0.3, UNITS.radian),
        curve_deviation=Quantity(0.015, UNITS.meter),
        max_aspect_ratio=4.0,
        max_edge_length=Quantity(15.0, UNITS.meter),
        watertight=True,
    )
    assert isinstance(tessellation_options_with_quantities.surface_deviation, Distance)
    assert isinstance(tessellation_options_with_quantities.angle_deviation, Angle)
    assert isinstance(tessellation_options_with_quantities.curve_deviation, Distance)
    assert isinstance(tessellation_options_with_quantities.max_edge_length, Distance)
    assert tessellation_options_with_quantities.surface_deviation.value.m_as(UNITS.m) == 0.03
    assert tessellation_options_with_quantities.angle_deviation.value.m_as(UNITS.rad) == 0.3
    assert tessellation_options_with_quantities.curve_deviation.value.m_as(UNITS.m) == 0.015
    assert tessellation_options_with_quantities.max_aspect_ratio == 4.0
    assert tessellation_options_with_quantities.max_edge_length.value.m_as(UNITS.m) == 15.0
    assert tessellation_options_with_quantities.watertight is True

    # Testing tessellation options with unit conversions (Distance and Angle)
    tessellation_options_with_conversions = TessellationOptions(
        surface_deviation=Distance(10, UNITS.millimeter),  # 10mm = 0.01m
        angle_deviation=Angle(180, UNITS.degree),  # 180 degrees = π radians
        curve_deviation=Distance(2, UNITS.millimeter),  # 2mm = 0.002m
        max_edge_length=Distance(5, UNITS.centimeter),  # 5cm = 0.05m
    )
    import math

    assert isinstance(tessellation_options_with_conversions.surface_deviation, Distance)
    assert isinstance(tessellation_options_with_conversions.angle_deviation, Angle)
    assert isinstance(tessellation_options_with_conversions.curve_deviation, Distance)
    assert isinstance(tessellation_options_with_conversions.max_edge_length, Distance)
    assert (
        abs(tessellation_options_with_conversions.surface_deviation.value.m_as(UNITS.m) - 0.01)
        < 1e-9
    )
    assert (
        abs(tessellation_options_with_conversions.angle_deviation.value.m_as(UNITS.rad) - math.pi)
        < 1e-9
    )
    assert (
        abs(tessellation_options_with_conversions.curve_deviation.value.m_as(UNITS.m) - 0.002)
        < 1e-9
    )
    assert (
        abs(tessellation_options_with_conversions.max_edge_length.value.m_as(UNITS.m) - 0.05) < 1e-9
    )

    # Testing tessellation options with unit conversions (Quantity)
    tessellation_options_with_qty_conversions = TessellationOptions(
        surface_deviation=Quantity(20, UNITS.millimeter),  # 20mm = 0.02m
        angle_deviation=Quantity(90, UNITS.degree),  # 90 degrees = π/2 radians
        curve_deviation=Quantity(4, UNITS.millimeter),  # 4mm = 0.004m
        max_edge_length=Quantity(10, UNITS.centimeter),  # 10cm = 0.1m
    )
    assert isinstance(tessellation_options_with_qty_conversions.surface_deviation, Distance)
    assert isinstance(tessellation_options_with_qty_conversions.angle_deviation, Angle)
    assert isinstance(tessellation_options_with_qty_conversions.curve_deviation, Distance)
    assert isinstance(tessellation_options_with_qty_conversions.max_edge_length, Distance)
    assert (
        abs(tessellation_options_with_qty_conversions.surface_deviation.value.m_as(UNITS.m) - 0.02)
        < 1e-9
    )
    assert (
        abs(
            tessellation_options_with_qty_conversions.angle_deviation.value.m_as(UNITS.rad)
            - math.pi / 2
        )
        < 1e-9
    )
    assert (
        abs(tessellation_options_with_qty_conversions.curve_deviation.value.m_as(UNITS.m) - 0.004)
        < 1e-9
    )
    assert (
        abs(tessellation_options_with_qty_conversions.max_edge_length.value.m_as(UNITS.m) - 0.1)
        < 1e-9
    )


def test_fmd_export_options():
    """Test FMDExportOptions properties with Real, Distance/Angle, and Quantity inputs."""
    import math

    # --- Real values (assumed meters / radians) ---
    opts = FMDExportOptions(
        deviation=0.001,
        angle=0.5,
        aspect_ratio=-2,
        max_edge_length=0.05,
    )
    assert isinstance(opts.deviation, Distance)
    assert isinstance(opts.angle, Angle)
    assert opts.deviation.value.m_as("m") == 0.001
    assert opts.angle.value.m_as("rad") == 0.5
    assert opts.aspect_ratio == -2
    assert isinstance(opts.max_edge_length, Distance)
    assert opts.max_edge_length.value.m_as("m") == 0.05

    # --- Distance / Angle objects ---
    opts_meas = FMDExportOptions(
        deviation=Distance(0.75, UNITS.millimeter),
        angle=Angle(8.0, UNITS.degree),
        aspect_ratio=-3,
        max_edge_length=Distance(2.0, UNITS.centimeter),
    )
    assert isinstance(opts_meas.deviation, Distance)
    assert isinstance(opts_meas.angle, Angle)
    assert abs(opts_meas.deviation.value.m_as("m") - 0.00075) < 1e-12
    assert abs(opts_meas.angle.value.m_as("rad") - math.radians(8.0)) < 1e-12
    assert opts_meas.aspect_ratio == -3
    assert abs(opts_meas.max_edge_length.value.m_as("m") - 0.02) < 1e-12

    # --- Quantity objects ---
    opts_qty = FMDExportOptions(
        deviation=Quantity(1.0, UNITS.millimeter),
        angle=Quantity(25.0, UNITS.degree),
        aspect_ratio=0,
        max_edge_length=Quantity(10.0, UNITS.centimeter),
    )
    assert isinstance(opts_qty.deviation, Distance)
    assert isinstance(opts_qty.angle, Angle)
    assert abs(opts_qty.deviation.value.m_as("m") - 0.001) < 1e-12
    assert abs(opts_qty.angle.value.m_as("rad") - math.radians(25.0)) < 1e-12
    assert opts_qty.aspect_ratio == 0
    assert abs(opts_qty.max_edge_length.value.m_as("m") - 0.1) < 1e-12


def test_fmd_export_options_invalid():
    """Test that FMDExportOptions raises ValueError for out-of-range deviation and angle."""
    with pytest.raises(ValueError, match="deviation must be between"):
        FMDExportOptions(deviation=0.00001, angle=0.5)

    with pytest.raises(ValueError, match="deviation must be between"):
        FMDExportOptions(deviation=0.003, angle=0.5)

    with pytest.raises(ValueError, match="angle must be between"):
        FMDExportOptions(deviation=0.001, angle=0.0001)  # ~0.006 degrees

    with pytest.raises(ValueError, match="angle must be between"):
        FMDExportOptions(deviation=0.001, angle=1.0)  # ~57.3 degrees


def test_misc_checks():
    # Testing backend_version_decorator for log warning
    @min_backend_version(25, 2, 0)
    def fake_temp_operation(obj):
        print("Performing operation...")

    invalid_object = {"key": "value"}
    fake_temp_operation(invalid_object)


def test_check_auxiliary():
    """Test the auxiliary functions for checking color conversion."""
    with pytest.raises(ValueError, match="RGB values in the 0-1 range must be floats."):
        auxiliary.convert_color_to_hex(tuple([0, 1, 0]))
    with pytest.raises(ValueError, match="RGB values in the 0-255 range must be integers."):
        auxiliary.convert_color_to_hex(tuple([1.1, 1.1, 1.1, 1.1]))
    with pytest.raises(ValueError, match="RGB tuple contains mixed ranges or invalid values."):
        auxiliary.convert_color_to_hex(tuple([256, 11, 1.1]))
    with pytest.raises(ValueError, match="Invalid color value:."):
        auxiliary.convert_color_to_hex((125, 128))


def test_check_type():
    """Test that the __eq__ check is working properly.

    Both objects must be of the same type to be compared.
    """
    a_2d = Point3D([1, 2, 0])

    check_type(a_2d, Point3D)

    with pytest.raises(TypeError, match="Provided type"):
        check_type(a_2d, int)

    with pytest.raises(TypeError, match="Provided type"):
        check_type(a_2d, (int, float))


def test_check_type_equivalence():
    """Test that the __eq__ check is working properly.

    Both objects must be of the same type to be compared.
    """
    a_2d = Point3D([1, 2, 0])
    b_2d = Point3D([3, 4, 0])

    # Check that a_2d and 3 are not the same
    with pytest.raises(TypeError, match="Provided type"):
        check_type_equivalence(3, a_2d)

    check_type_equivalence(a_2d, b_2d)


def test_check_pint_unit_compatibility():
    """Test that the :class:`pint.Unit` compatibility check is working
    properly.

    Both objects must be of the same dimensionality to be compared.
    """
    length_1 = UNITS.meter
    length_2 = UNITS.mm
    time_1 = UNITS.sec

    # Check that length_1 and time_1 are not of the same dimensionality
    with pytest.raises(TypeError, match="The pint.Unit provided as an input should be a"):
        check_pint_unit_compatibility(length_1, time_1)

    # Check that length_1 and length_2 are not of the same dimensionality
    check_pint_unit_compatibility(length_1, length_2)


def test_check_ndarray_is_float_int():
    """Test that :class:`numpy.ndarray <numpy.ndarray>` object contains
    ``float`` or ``int`` values only.

    The object provided must be a :class:`numpy.ndarray
    <numpy.ndarray>`.
    """
    # Create several arrays
    arr_strs = np.asarray(["a", "b", "c"])
    arr_num = np.asarray([1, 2, 3])
    arr_num_with_strs = np.asarray([1, 2, "a"])

    with pytest.raises(
        TypeError, match="The numpy.ndarray should contain float or integer values."
    ):
        check_ndarray_is_float_int(arr_strs)

    with pytest.raises(
        TypeError, match="The numpy.ndarray 'arr_strs' should contain float or integer values."
    ):
        check_ndarray_is_float_int(arr_strs, "arr_strs")

    with pytest.raises(
        TypeError, match="The numpy.ndarray should contain float or integer values."
    ):
        check_ndarray_is_float_int(arr_num_with_strs)

    # This raises no error
    check_ndarray_is_float_int(arr_num)


def test_check_is_float_int():
    """Test that the input object is a ``float`` or ``int``."""
    # Create several inputs
    str = "a"
    num_int = 1
    num_float = 1.5345
    num_complex = 1 + 2j

    with pytest.raises(TypeError, match="The parameter should have a float or integer value."):
        check_is_float_int(str)

    with pytest.raises(
        TypeError, match="The parameter 'str' should have a float or integer value."
    ):
        check_is_float_int(str, "str")

    with pytest.raises(
        TypeError, match="The parameter 'num_complex' should have a float or integer value."
    ):
        check_is_float_int(num_complex, "num_complex")

    # This raises no error
    check_is_float_int(num_int)
    check_is_float_int(num_float)


def test_check_ndarray_is_non_zero():
    # Create several arrays
    arr_strs = np.asarray(["a", "b", "c"])
    arr_num = np.asarray([1, 2, 3])
    arr_1d = np.asarray([0, 0, 0])
    arr_2d = np.asarray([[0, 0, 0], [0, 0, 0], [0, 0, 0]])

    with pytest.raises(
        ValueError, match="The numpy.ndarray should not be a numpy.ndarray of zeros."
    ):
        check_ndarray_is_non_zero(arr_1d)

    with pytest.raises(
        ValueError, match="The numpy.ndarray 'arr_1d' should not be a numpy.ndarray of zeros."
    ):
        check_ndarray_is_non_zero(arr_1d, "arr_1d")

    with pytest.raises(
        ValueError, match="The numpy.ndarray should not be a numpy.ndarray of zeros."
    ):
        check_ndarray_is_non_zero(arr_2d)

    # This raises no error
    check_ndarray_is_non_zero(arr_num)
    check_ndarray_is_non_zero(arr_strs)


def test_check_ndarray_is_not_none():
    # Create several arrays
    arr_strs = np.asarray(["a", "b", "c"])
    arr_num = np.asarray([1, 2, 3])
    arr_1d = np.asarray([None, None, None])
    arr_2d = np.asarray([[None, None, None], [None, None, None], [None, None, None]])

    with pytest.raises(
        ValueError, match="The numpy.ndarray should not have 'None' for all parameter values."
    ):
        check_ndarray_is_not_none(arr_1d)

    with pytest.raises(
        ValueError,
        match="The numpy.ndarray 'arr_1d' should not have 'None' for all parameter values.",
    ):
        check_ndarray_is_not_none(arr_1d, "arr_1d")

    with pytest.raises(
        ValueError, match="The numpy.ndarray should not have 'None' for all parameter values."
    ):
        check_ndarray_is_not_none(arr_2d)

    # This raises no error
    check_ndarray_is_not_none(arr_num)
    check_ndarray_is_not_none(arr_strs)


def test_min_version_backend():
    """Test the minimum backend version checker decorator."""

    class MockClient:
        def __init__(self):
            self.backend_version = "24.1.0"

    class MockObject:
        def __init__(self):
            self._grpc_client = MockClient()

    mock_object = MockObject()

    # Ensure that lower and matching versions do not raise an error
    @min_backend_version(24, 0, 0)
    def case_lower(mock_object):
        return True

    assert case_lower(mock_object)

    @min_backend_version(24, 1, 0)
    def case_match(mock_object):
        return True

    assert case_match(mock_object)

    # Higher version than backend should raise an error
    @min_backend_version(24, 2, 0)
    def case_higher(mock_object):
        return True

    with pytest.raises(
        GeometryRuntimeError,
        match="The method 'case_higher' requires a minimum Ansys release version of 24.2.0, but the current version used is 24.1.0.",  # noqa: E501
    ):
        case_higher(mock_object)

    # If client is not initialized, an error should be raised
    mock_object._grpc_client = None

    @min_backend_version(24, 1, 0)
    def case_no_client(mock_object):
        return True

    with pytest.raises(
        GeometryRuntimeError,
        match="The client is not available. You must initialize the client first.",
    ):
        case_no_client(mock_object)

    # If the client has no backend version, an error should be raised
    mock_object._grpc_client = MockClient()
    mock_object._grpc_client.backend_version = "0.0.0"

    @min_backend_version(24, 2, 0)
    def case_no_version(mock_object):
        return True

    with pytest.raises(
        GeometryRuntimeError,
        match="The method 'case_no_version' requires a minimum Ansys release version of 24.2.0, but the current version used is 24.1.0 or lower.",  # noqa: E501
    ):
        case_no_version(mock_object)


@pytest.mark.parametrize(
    "backend_type",
    [BackendType.CORE_WINDOWS, BackendType.CORE_LINUX, BackendType.DISCOVERY_HEADLESS],
)
def test_not_supported_on_headless_rejects_core_backends(backend_type):
    """Test that the decorator rejects the headless backend types."""

    class MockClient:
        def __init__(self):
            self.backend_type = backend_type

    class MockObject:
        def __init__(self):
            self._grpc_client = MockClient()

    @not_supported_on_headless
    def mock_method(mock_object):
        return "called"

    with pytest.raises(
        GeometryRuntimeError,
        match="The backend does not support the method 'mock_method' when using headless backends.",
    ):
        mock_method(MockObject())


@pytest.mark.parametrize(
    "backend_type",
    [BackendType.DISCOVERY, BackendType.LINUX_SERVICE, BackendType.SPACECLAIM],
)
def test_not_supported_on_headless_allows_other_backends(backend_type):
    """Test that non-headless backends can run the decorated method."""

    class MockClient:
        def __init__(self):
            self.backend_type = backend_type

    class MockObject:
        def __init__(self):
            self._grpc_client = MockClient()

    @not_supported_on_headless
    def mock_method(mock_object):
        return "called"

    assert mock_method(MockObject()) == "called"


@pytest.mark.parametrize(
    "metadata,expected_suffix",
    [
        ({}, ""),
        ({"alternative": "new_method"}, " Use 'new_method' instead."),
        ({"info": "This is some extra info."}, " This is some extra info."),
        ({"version": "1.0.0"}, " This method was deprecated in version 1.0.0."),
        ({"remove": "2.0.0"}, " This method will be removed in version 2.0.0."),
        (
            {
                "alternative": "new_method",
                "info": "This is some extra info.",
                "version": "1.0.0",
                "remove": "2.0.0",
            },
            " Use 'new_method' instead. This is some extra info."
            " This method was deprecated in version 1.0.0."
            " This method will be removed in version 2.0.0.",
        ),
        ({"alternative": "", "info": "", "version": "", "remove": ""}, ""),
    ],
)
def test_build_deprecation_message(metadata, expected_suffix):
    """Preserve the custom warning format for all optional metadata."""
    assert _build_deprecation_message("old_method", **metadata) == (
        "The method 'old_method' is deprecated." + expected_suffix
    )


def test_deprecated_argument_decorator():
    """Test the deprecated argument decorator."""

    class MockObject:
        def __init__(self):
            self._grpc_client = None

        @staticmethod
        @deprecated_argument("dep_arg")
        def deprecated_argument_no_input(dep_arg: str = None):
            return True

        @staticmethod
        @deprecated_argument("dep_arg", info="This is some extra info.")
        def deprecated_argument_with_info(dep_arg: str = None):
            return True

        @staticmethod
        @deprecated_argument(
            "dep_arg",
            info="This is some extra info.",
            alternative="alt_arg",
            version="1.0.0",
            remove="2.0.0",
        )
        def deprecated_argument_with_info_and_alternate_and_versions(
            dep_arg: str = None, alt_arg: str = None
        ):
            return True

    mock_object = MockObject()

    # Ensure that the argument is deprecated
    with pytest.deprecated_call(
        match="The argument 'dep_arg' in 'deprecated_argument_no_input' is deprecated."
    ):
        mock_object.deprecated_argument_no_input(dep_arg="test")

    with pytest.deprecated_call(
        match="The argument 'dep_arg' in 'deprecated_argument_with_info' is deprecated."
        " This is some extra info."
    ):
        mock_object.deprecated_argument_with_info(dep_arg="test")

    with pytest.deprecated_call(
        match="The argument 'dep_arg' in 'deprecated_argument_with_info_and_alternate_and_versions'"
        " is deprecated. Use 'alt_arg' instead. This is some extra info."
        " This argument was deprecated in version 1.0.0."
        " This argument will be removed in version 2.0.0."
    ):
        mock_object.deprecated_argument_with_info_and_alternate_and_versions(dep_arg="test")

    # Check that if we use the alternative argument, no warning is raised
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        mock_object.deprecated_argument_with_info_and_alternate_and_versions(alt_arg="test")


def test_kwargs_passed_not_accepted():
    """Test the kwargs_passed_not_accepted decorator."""

    @kwargs_passed_not_accepted
    def my_method(arg1, arg2, **kwargs):
        """A method that accepts no keyword arguments."""
        return arg1 + arg2

    # Call the method without kwargs - should not raise an error
    assert my_method(1, 2) == 3
    assert my_method(arg1=1, arg2=2) == 3

    # Call the method with kwargs - should raise an error
    with pytest.raises(
        TypeError,
        match="The following keyword arguments are not accepted in the"
        " method 'my_method': unexpected_arg, another_one.",
    ):
        my_method(1, 2, unexpected_arg=3, another_one="test")

    with pytest.raises(
        TypeError,
        match="The following keyword arguments are not accepted in the method 'my_method': arg3.",
    ):
        my_method(arg1=1, arg2=2, arg3=3)


def test_kwargs_passed_not_accepted_decorator_order():
    """Test the kwargs_passed_not_accepted decorator."""

    @deprecated_argument("arg3")
    @kwargs_passed_not_accepted
    def my_method(arg1, arg2, **kwargs):
        """A method that accepts no keyword arguments."""
        return arg1 + arg2

    # Call the method without kwargs - should not raise an error
    assert my_method(1, 2) == 3
    assert my_method(arg1=1, arg2=2) == 3

    # Call the method with kwargs - should raise an error
    with pytest.raises(
        TypeError,
        match="The following keyword arguments are not accepted in the"
        " method 'my_method': unexpected_arg, another_one.",
    ):
        my_method(1, 2, unexpected_arg=3, another_one="test")

    with pytest.raises(
        TypeError,
        match="The following keyword arguments are not accepted in the method 'my_method': arg3.",
    ):
        my_method(arg1=1, arg2=2, arg3=3)

    @kwargs_passed_not_accepted
    @deprecated_argument("arg3")
    def my_method_diff_order(arg1, arg2, **kwargs):
        """A method that accepts no keyword arguments."""
        return arg1 + arg2

    # Call the method without kwargs - should not raise an error
    assert my_method_diff_order(1, 2) == 3
    assert my_method_diff_order(arg1=1, arg2=2) == 3

    # Call the method with kwargs - should raise an error
    with pytest.raises(
        TypeError,
        match="The following keyword arguments are not accepted in the "
        "method 'my_method_diff_order': unexpected_arg, another_one.",
    ):
        my_method_diff_order(1, 2, unexpected_arg=3, another_one="test")

    with pytest.raises(
        TypeError,
        match="The following keyword arguments are not accepted in the "
        "method 'my_method_diff_order': arg3.",
    ):
        my_method_diff_order(arg1=1, arg2=2, arg3=3)


def test_rayfire_options():
    """Test the RayfireOptions class."""
    rayfire_options = RayfireOptions(
        radius=1.0,
        direction=UnitVector3D([1, 3, 5]),
        max_distance=15,
        min_distance=2,
        tight_tolerance=True,
        pick_back_faces=False,
        max_hits=15,
        request_params=True,
        request_secondary=False,
    )

    assert rayfire_options.radius == Distance(1.0)
    assert rayfire_options.direction == UnitVector3D([1, 3, 5])
    assert rayfire_options.max_distance == Distance(15)
    assert rayfire_options.min_distance == Distance(2)
    assert rayfire_options.tight_tolerance is True
    assert rayfire_options.pick_back_faces is False
    assert rayfire_options.max_hits == 15
    assert rayfire_options.request_params is True
    assert rayfire_options.request_secondary is False

    # Quantity and Distance inputs are accepted as-is
    rayfire_options = RayfireOptions(
        radius=Distance(2, UNITS.mm),
        direction=UnitVector3D([0, 0, 1]),
        max_distance=Quantity(1, UNITS.m),
        min_distance=Distance(0),
    )

    assert rayfire_options.radius == Distance(2, UNITS.mm)
    assert rayfire_options.max_distance == Distance(Quantity(1, UNITS.m))
    assert rayfire_options.min_distance == Distance(0)
    assert rayfire_options.tight_tolerance is False
    assert rayfire_options.pick_back_faces is False
    assert rayfire_options.max_hits == 0
    assert rayfire_options.request_params is False
    assert rayfire_options.request_secondary is False


def test_pmdb_export_options_defaults():
    """Test that PMDBExportOptions defaults are set correctly."""
    opts = PMDBExportOptions()

    assert opts.parameter_prefixes == ""
    assert opts.cad_attribute_prefixes == ""
    assert opts.named_selection_prefixes == ""
    assert opts.analysis_type is AnalysisType.THREE_D
    assert opts.mixed_part_export_type is PMDBMixedPartExportType.ALL
    assert opts.attach_flattened_assembly is True
    assert opts.use_cad_mass_properties is True
    assert opts.plane_prefixes == ""
    assert opts.coordinate_system_prefixes == ""
    assert opts.advanced_geom_processing is False
    assert opts.angular_deviation.value.m_as(UNITS.rad) == 0.0
    assert opts.attach_weight_class is PMDBAttachWeightClass.HEAVYWEIGHT
    assert opts.cad_associativity is False
    assert opts.cad_attribute_transfer is True
    assert opts.do_smart_update is False
    assert opts.geometry_deviation.value.m_as(UNITS.m) == 0.0
    assert opts.process_coordinate_sys is True
    assert opts.process_planes is True
    assert opts.import_using_instances is True
    assert opts.process_work_points is True
    assert opts.is_selective_update is False
    assert opts.material_properties is True
    assert opts.granta_material_properties is False
    assert opts.max_facet_size.value.m_as(UNITS.m) == 0.0
    assert opts.named_selection is True
    assert opts.parameter_processing_type is PMDBImportParameterType.ALL
    assert opts.plug_in_facet_quality is PMDBPlugInFacetQuality.SOURCE
    assert opts.process_enclosure_and_symmetry is True
    assert opts.reader_save_part is False
    assert opts.target_application is PMDBTargetApplication.PARTMGR
    assert opts.temp_directory is None
    assert opts.process_physics_definition is True
    assert opts.process_solid_bodies is True
    assert opts.process_surface_bodies is True
    assert opts.process_line_bodies is True


def test_pmdb_export_options_custom_values():
    """Test that PMDBExportOptions accepts and stores non-default values correctly."""
    opts = PMDBExportOptions(
        parameter_prefixes="DS_",
        cad_attribute_prefixes="attr_",
        named_selection_prefixes="ns_",
        analysis_type=AnalysisType.TWO_D,
        mixed_part_export_type=PMDBMixedPartExportType.SOLID_SHEET,
        attach_flattened_assembly=True,
        use_cad_mass_properties=True,
        plane_prefixes="pl_",
        coordinate_system_prefixes="cs_",
        advanced_geom_processing=True,
        angular_deviation=1.5,
        attach_weight_class=PMDBAttachWeightClass.LIGHTWEIGHT,
        cad_associativity=True,
        cad_attribute_transfer=True,
        do_smart_update=True,
        geometry_deviation=0.001,
        process_coordinate_sys=True,
        process_planes=True,
        import_using_instances=True,
        process_work_points=True,
        is_selective_update=True,
        material_properties=True,
        granta_material_properties=True,
        max_facet_size=0.5,
        named_selection=True,
        parameter_processing_type=PMDBImportParameterType.ALL,
        plug_in_facet_quality=PMDBPlugInFacetQuality.FINE,
        process_enclosure_and_symmetry=True,
        reader_save_part=True,
        target_application=PMDBTargetApplication.FLUENTMESHING,
        temp_directory="/tmp/pmdb",
        process_physics_definition=True,
        process_solid_bodies=True,
        process_surface_bodies=True,
        process_line_bodies=True,
    )

    assert opts.parameter_prefixes == "DS_"
    assert opts.cad_attribute_prefixes == "attr_"
    assert opts.named_selection_prefixes == "ns_"
    assert opts.analysis_type is AnalysisType.TWO_D
    assert opts.mixed_part_export_type is PMDBMixedPartExportType.SOLID_SHEET
    assert opts.attach_flattened_assembly is True
    assert opts.use_cad_mass_properties is True
    assert opts.plane_prefixes == "pl_"
    assert opts.coordinate_system_prefixes == "cs_"
    assert opts.advanced_geom_processing is True
    assert opts.angular_deviation.value.m_as(UNITS.rad) == 1.5
    assert opts.attach_weight_class is PMDBAttachWeightClass.LIGHTWEIGHT
    assert opts.cad_associativity is True
    assert opts.cad_attribute_transfer is True
    assert opts.do_smart_update is True
    assert opts.geometry_deviation.value.m_as(UNITS.m) == 0.001
    assert opts.process_coordinate_sys is True
    assert opts.process_planes is True
    assert opts.import_using_instances is True
    assert opts.process_work_points is True
    assert opts.is_selective_update is True
    assert opts.material_properties is True
    assert opts.granta_material_properties is True
    assert opts.max_facet_size.value.m_as(UNITS.m) == 0.5
    assert opts.named_selection is True
    assert opts.parameter_processing_type is PMDBImportParameterType.ALL
    assert opts.plug_in_facet_quality is PMDBPlugInFacetQuality.USER_DEFINED
    assert opts.process_enclosure_and_symmetry is True
    assert opts.reader_save_part is True
    assert opts.target_application is PMDBTargetApplication.FLUENTMESHING
    assert opts.temp_directory == "/tmp/pmdb"
    assert opts.process_physics_definition is True
    assert opts.process_solid_bodies is True
    assert opts.process_surface_bodies is True
    assert opts.process_line_bodies is True


def test_pmdb_export_options_measurements():
    """Test that PMDBExportOptions measurement fields accept Real, Quantity and measurements."""
    # Quantity inputs
    opts = PMDBExportOptions(
        angular_deviation=Quantity(5.0, UNITS.degrees),
        geometry_deviation=Quantity(1.0, UNITS.mm),
        max_facet_size=Quantity(10.0, UNITS.mm),
    )
    assert isinstance(opts.angular_deviation, Angle)
    assert isinstance(opts.geometry_deviation, Distance)
    assert isinstance(opts.max_facet_size, Distance)
    assert opts.angular_deviation.value.m_as(UNITS.degrees) == pytest.approx(5.0)
    assert opts.geometry_deviation.value.m_as(UNITS.m) == pytest.approx(0.001)
    assert opts.max_facet_size.value.m_as(UNITS.m) == pytest.approx(0.01)

    # Measurement inputs are kept as-is
    angle = Angle(0.2, UNITS.radian)
    distance = Distance(2.0, UNITS.cm)
    opts = PMDBExportOptions(
        angular_deviation=angle, geometry_deviation=distance, max_facet_size=distance
    )
    assert opts.angular_deviation is angle
    assert opts.geometry_deviation is distance
    assert opts.max_facet_size is distance
    # Invalid dimensions or types are rejected
    with pytest.raises(TypeError):
        PMDBExportOptions(angular_deviation=Quantity(1.0, UNITS.m))
    with pytest.raises(TypeError):
        PMDBExportOptions(geometry_deviation=Quantity(1.0, UNITS.degrees))
    with pytest.raises(TypeError):
        PMDBExportOptions(max_facet_size="1.0")


@pytest.mark.parametrize(
    "field, value",
    [
        ("angular_deviation", Quantity(5, UNITS.degrees)),
        ("geometry_deviation", Quantity(1, UNITS.mm)),
        ("max_facet_size", Quantity(2, UNITS.mm)),
    ],
)
@pytest.mark.parametrize("quality", list(PMDBPlugInFacetQuality))
def test_pmdb_export_options_automatic_facet_quality(field, value, quality):
    """Test automatic facet quality, zero controls, and valid and invalid field edits."""
    opts = PMDBExportOptions(**{field: value}, plug_in_facet_quality=quality)
    assert opts.plug_in_facet_quality is PMDBPlugInFacetQuality.USER_DEFINED

    opts = PMDBExportOptions(plug_in_facet_quality=quality)
    setattr(opts, field, value)
    expected_type = Angle if field == "angular_deviation" else Distance
    assert isinstance(getattr(opts, field), expected_type)
    assert opts.plug_in_facet_quality is PMDBPlugInFacetQuality.USER_DEFINED
    opts.plug_in_facet_quality = quality
    assert opts.plug_in_facet_quality is PMDBPlugInFacetQuality.USER_DEFINED

    setattr(opts, field, 0.0)
    assert opts.plug_in_facet_quality is PMDBPlugInFacetQuality.USER_DEFINED
    opts.plug_in_facet_quality = quality
    assert opts.plug_in_facet_quality is quality

    opts = PMDBExportOptions(
        angular_deviation=Quantity(0, UNITS.degrees),
        geometry_deviation=Distance(0, UNITS.mm),
        max_facet_size=0,
        plug_in_facet_quality=quality,
    )
    assert opts.plug_in_facet_quality is quality

    opts.angular_deviation = 0.0
    opts.geometry_deviation = Quantity(0, UNITS.mm)
    opts.max_facet_size = Distance(0, UNITS.meter)
    assert opts.plug_in_facet_quality is quality

    opts = PMDBExportOptions(angular_deviation=0.1, geometry_deviation=0.001)
    opts.angular_deviation = 0
    opts.plug_in_facet_quality = PMDBPlugInFacetQuality.FINE
    assert opts.plug_in_facet_quality is PMDBPlugInFacetQuality.USER_DEFINED


def test_pmdb_export_options_enum_values():
    """Test all enum classes used by PMDBExportOptions have expected members and values."""
    # AnalysisType
    assert AnalysisType.THREE_D.value == 0
    assert AnalysisType.TWO_D.value == 1

    # PMDBMixedPartExportType — spot-check key members
    assert PMDBMixedPartExportType.NONE.value == 0
    assert PMDBMixedPartExportType.SOLID.value == 1
    assert PMDBMixedPartExportType.SOLID_SHEET.value == 5
    assert PMDBMixedPartExportType.ALL.value == 15
    assert len(PMDBMixedPartExportType) == 16

    # PMDBAttachWeightClass
    assert PMDBAttachWeightClass.HEAVYWEIGHT.value == 0
    assert PMDBAttachWeightClass.FEATHERWEIGHT.value == 3
    assert len(PMDBAttachWeightClass) == 4

    # PMDBImportParameterType
    assert PMDBImportParameterType.NONE.value == 0
    assert PMDBImportParameterType.INDEPENDENT.value == 1
    assert PMDBImportParameterType.ALL.value == 2
    assert len(PMDBImportParameterType) == 3

    # PMDBPlugInFacetQuality
    assert PMDBPlugInFacetQuality.NONE.value == 0
    assert PMDBPlugInFacetQuality.USER_DEFINED.value == 7
    assert len(PMDBPlugInFacetQuality) == 8

    # PMDBTargetApplication
    assert PMDBTargetApplication.PARTMGR.value == 0
    assert PMDBTargetApplication.SPACECLAIM.value == 4
    assert len(PMDBTargetApplication) == 5
