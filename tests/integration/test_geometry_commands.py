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

"""Testing of geometry commands."""

from unittest.mock import patch

import numpy as np
from pint import Quantity
import pytest

import ansys.geometry.core as pyansys_geo
from ansys.geometry.core._grpc._version import GeometryApiProtos
from ansys.geometry.core.designer.geometry_commands import (
    DraftSide,
    ExtrudeType,
    FillPatternType,
    GeometryCommands,
    OffsetMode,
    SplitEdgeReference,
    SplitEdgeType,
    SplitFaceParameterType,
    SplitFaceType,
)
from ansys.geometry.core.errors import GeometryRuntimeError
from ansys.geometry.core.math import Plane, Point2D, Point3D, UnitVector3D
from ansys.geometry.core.math.constants import UNITVECTOR3D_Y, UNITVECTOR3D_Z
from ansys.geometry.core.misc import UNITS
from ansys.geometry.core.misc.measurements import Angle, Distance
from ansys.geometry.core.modeler import Modeler
from ansys.geometry.core.shapes.curves.line import Line
from ansys.geometry.core.shapes.surfaces.sphere import Sphere
from ansys.geometry.core.sketch.sketch import Sketch

from .conftest import FILES_DIR, skip_if_linux


def test_chamfer(modeler: Modeler):
    """Test chamfer on edges and faces."""
    design = modeler.create_design("chamfer")

    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert len(body.faces) == 6
    assert len(body.edges) == 12
    assert body.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    modeler.geometry_commands.chamfer(body.edges[0], 0.1)
    assert len(body.faces) == 7
    assert len(body.edges) == 15
    assert body.volume.m == pytest.approx(Quantity(0.995, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    modeler.geometry_commands.chamfer(body.faces[-1], 0.5)
    assert len(body.faces) == 7
    assert len(body.edges) == 15
    assert body.volume.m == pytest.approx(Quantity(0.875, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    # multiple edges
    body2 = design.extrude_sketch("box2", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert len(body2.faces) == 6
    assert len(body2.edges) == 12
    assert body2.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    modeler.geometry_commands.chamfer(body2.edges, 0.1)
    assert len(body2.faces) == 26
    assert len(body2.edges) == 48
    assert body2.volume.m == pytest.approx(
        Quantity(0.945333333333333333, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )


def test_fillet(modeler: Modeler):
    """Test fillet on edge and face."""
    design = modeler.create_design("fillet")

    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert len(body.faces) == 6
    assert len(body.edges) == 12
    assert body.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    modeler.geometry_commands.fillet(body.edges[0], 0.1)
    assert len(body.faces) == 7
    assert len(body.edges) == 15
    assert body.volume.m == pytest.approx(
        Quantity(0.9978539816339744, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )

    modeler.geometry_commands.fillet(body.faces[-1], 0.5)
    assert len(body.faces) == 7
    assert len(body.edges) == 15
    assert body.volume.m == pytest.approx(
        Quantity(0.946349540849362, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )

    # multiple edges
    body2 = design.extrude_sketch("box2", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert len(body2.faces) == 6
    assert len(body2.edges) == 12
    assert body2.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    modeler.geometry_commands.fillet(body2.edges, 0.1)
    assert len(body2.faces) == 26
    assert len(body2.edges) == 48
    assert body2.volume.m == pytest.approx(
        Quantity(0.9755870138909422, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )

    modeler.geometry_commands.fillet(body2.faces, 0.3)
    assert len(body2.faces) == 26
    assert len(body2.edges) == 48
    assert body2.volume.m == pytest.approx(
        Quantity(0.8043893421169303, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )

    modeler.geometry_commands.fillet(body2.faces, 0.05)
    assert len(body2.faces) == 26
    assert len(body2.edges) == 48
    assert body2.volume.m == pytest.approx(
        Quantity(0.9937293491873294, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )


def test_full_fillet(modeler: Modeler):
    """Test full fillet on faces."""
    design = modeler.create_design("full_fillet")

    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert len(body.faces) == 6
    assert len(body.edges) == 12
    assert body.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    modeler.geometry_commands.full_fillet(body.faces[0:3])
    assert len(body.faces) == 6
    assert len(body.edges) == 12
    assert body.volume.m == pytest.approx(
        Quantity(0.8926990816987, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )


def test_extrude_faces_and_offset_relationships(modeler: Modeler):
    """Test extrude faces and offset relationships."""
    design = modeler.create_design("extrude_faces")
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert body.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    # extrude out, double volume
    modeler.geometry_commands.extrude_faces(body.faces[1], 1)
    assert body.volume.m == pytest.approx(Quantity(2, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    # extrude in, cut in half
    modeler.geometry_commands.extrude_faces(
        body.faces[1],
        -1,
        None,
        ExtrudeType.FORCE_CUT,
        OffsetMode.IGNORE_RELATIONSHIPS,
        False,
        False,
        True,
    )
    assert body.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    # setup offset relationship, faces will move together, volume won't change
    body.faces[0].setup_offset_relationship(body.faces[1], True)
    modeler.geometry_commands.extrude_faces(
        body.faces[1],
        1,
        None,
        ExtrudeType.ADD,
        OffsetMode.MOVE_FACES_TOGETHER,
        False,
        False,
        False,
    )
    assert body.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    # move apart, volume should double
    modeler.geometry_commands.extrude_faces(
        body.faces[1],
        0.5,
        None,
        ExtrudeType.ADD,
        OffsetMode.MOVE_FACES_APART,
        False,
        False,
        False,
    )
    assert body.volume.m == pytest.approx(Quantity(2, UNITS.m**3).m, rel=1e-6, abs=1e-8)


def test_extrude_faces_up_to(modeler: Modeler):
    """Test extrude faces up to."""
    design = modeler.create_design("extrude_faces_up_to")
    up_to = design.extrude_sketch("up_to", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    up_to.translate(UnitVector3D([0, 0, 1]), 4)
    assert up_to.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert body.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    # extrude up to other block's face, force independent or else they would merge into one body
    bodies = modeler.geometry_commands.extrude_faces_up_to(
        body.faces[1],
        up_to.faces[0],
        Point3D([0, 0, 0]),
        UnitVector3D([0, 0, 1]),
        ExtrudeType.FORCE_INDEPENDENT,
        OffsetMode.IGNORE_RELATIONSHIPS,
    )
    assert len(bodies) == 0
    assert len(design.bodies) == 2
    assert body.volume.m == pytest.approx(Quantity(4, UNITS.m**3).m, rel=1e-6, abs=1e-8)
    body.parent_component.delete_body(body)

    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert body.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    # extrude up to other block's edge, add so they merge into one body
    bodies = modeler.geometry_commands.extrude_faces_up_to(
        body.faces[1],
        up_to.edges[0],
        Point3D([0, 0, 0]),
        UnitVector3D([0, 0, 1]),
        ExtrudeType.ADD,
    )
    assert len(bodies) == 0
    assert len(design.bodies) == 1
    assert body.volume.m == pytest.approx(Quantity(5, UNITS.m**3).m, rel=1e-6, abs=1e-8)


def test_extrude_edges_and_up_to(modeler: Modeler):
    """Test extrude edges and up to."""
    design = modeler.create_design("extrude_edges")
    upto = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    upto.translate(UnitVector3D([0, 0, 1]), 5)
    assert upto.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    body = design.extrude_sketch("box2", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert body.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    # extrude edge
    created_bodies = modeler.geometry_commands.extrude_edges(
        body.edges[0], 1, body.edges[0].faces[1]
    )
    assert len(created_bodies) == 1
    assert created_bodies[0].is_surface
    assert created_bodies[0].faces[0].area.m == pytest.approx(
        Quantity(1, UNITS.m**2).m, rel=1e-6, abs=1e-8
    )

    # extrude edge up to face
    created_bodies = modeler.geometry_commands.extrude_edges_up_to(
        body.edges[0], upto.faces[0], Point3D([0, 0, 0]), UnitVector3D([0, 0, 1])
    )
    assert len(created_bodies) == 1
    assert created_bodies[0].is_surface
    assert created_bodies[0].faces[0].area.m == pytest.approx(
        Quantity(4, UNITS.m**2).m, rel=1e-6, abs=1e-8
    )

    # extrude multiple edges up to
    created_bodies = modeler.geometry_commands.extrude_edges_up_to(
        body.edges, upto.faces[1], Point3D([0, 0, 0]), UnitVector3D([0, 0, 1])
    )
    assert created_bodies[0].is_surface
    assert created_bodies[0].faces[0].area.m == pytest.approx(
        Quantity(6, UNITS.m**2).m, rel=1e-6, abs=1e-8
    )
    assert created_bodies[0].faces[1].area.m == pytest.approx(
        Quantity(6, UNITS.m**2).m, rel=1e-6, abs=1e-8
    )
    assert created_bodies[0].faces[2].area.m == pytest.approx(
        Quantity(6, UNITS.m**2).m, rel=1e-6, abs=1e-8
    )
    assert created_bodies[0].faces[3].area.m == pytest.approx(
        Quantity(6, UNITS.m**2).m, rel=1e-6, abs=1e-8
    )


def test_rename_body_object(modeler: Modeler):
    """Test renaming body objects."""
    design = modeler.create_design("rename")
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)

    selection = [body]
    result = modeler.geometry_commands.rename_object(selection, "new_name")
    design._update_design_inplace()

    body = design.bodies[0]
    assert result
    assert body.name == "new_name"

    result = modeler.geometry_commands.rename_object(selection, "new_name2")
    design._update_design_inplace()

    body = design.bodies[0]
    assert result
    assert body.name == "new_name2"


def test_rename_component_object(modeler: Modeler):
    """Test renaming component objects."""
    design = modeler.create_design("rename_component")
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)

    selection = [body.parent_component]
    result = modeler.geometry_commands.rename_object(selection, "new_name")
    design._update_design_inplace()

    component = body.parent_component
    assert result
    assert component.name == "new_name"

    result = modeler.geometry_commands.rename_object(selection, "new_name2")
    design._update_design_inplace()

    component = body.parent_component
    assert result
    assert component.name == "new_name2"


def test_linear_pattern(modeler: Modeler):
    """Test linear pattern."""
    design = modeler.create_design("linear_pattern")
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    cutout = design.extrude_sketch("cylinder", Sketch().circle(Point2D([-0.4, -0.4]), 0.05), 1)
    body.subtract(cutout)

    # two dimensional
    success = modeler.geometry_commands.create_linear_pattern(
        body.faces[-1], body.edges[2], 5, 0.2, True, 5, 0.2
    )
    assert success
    assert body.volume.m == pytest.approx(
        Quantity(0.803650459151, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(body.faces) == 31

    # modify linear pattern
    success = modeler.geometry_commands.modify_linear_pattern(body.faces[-1], 8, 0.11, 8, 0.11)
    assert success
    assert body.volume.m == pytest.approx(
        Quantity(0.497345175426, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(body.faces) == 70

    # try keeping some old values
    success = modeler.geometry_commands.modify_linear_pattern(body.faces[-1], 4, 0, 4, 0, 1, 1)
    assert success
    assert body.volume.m == pytest.approx(
        Quantity(0.874336293856, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(body.faces) == 22

    # back to creating - one dimensional
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    cutout = design.extrude_sketch("cylinder", Sketch().circle(Point2D([-0.4, -0.4]), 0.05), 1)
    body.subtract(cutout)

    success = modeler.geometry_commands.create_linear_pattern(body.faces[-1], body.edges[2], 5, 0.2)
    assert success
    assert body.volume.m == pytest.approx(Quantity(0.96073009183, UNITS.m**3).m, rel=1e-6, abs=1e-8)
    assert len(body.faces) == 11

    # intentional failure to create pattern
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    cutout = design.extrude_sketch("cylinder", Sketch().circle(Point2D([-0.4, -0.4]), 0.05), 1)
    body.subtract(cutout)

    success = modeler.geometry_commands.create_linear_pattern(body.faces[-1], body.edges[0], 5, 0.2)
    assert not success
    assert body.volume.m == pytest.approx(
        Quantity(0.992146018366, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(body.faces) == 7

    # input validation test
    with pytest.raises(
        ValueError,
        match="If the pattern is two dimensional, count_y and pitch_y must be provided.",
    ):
        modeler.geometry_commands.create_linear_pattern(body.faces[-1], body.edges[0], 5, 0.2, True)
    with pytest.raises(
        ValueError,
        match="If the pattern is two dimensional, count_y and pitch_y must be provided.",
    ):
        modeler.geometry_commands.create_linear_pattern(
            body.faces[-1], body.edges[0], 5, 0.2, True, 5
        )
    with pytest.raises(
        ValueError,
        match=(
            "You provided count_y and pitch_y. Ensure two_dimensional is True if a "
            "two-dimensional pattern is desired."
        ),
    ):
        modeler.geometry_commands.create_linear_pattern(
            body.faces[-1], body.edges[0], 5, 0.2, False, 5, 0.2
        )


def test_circular_pattern(modeler: Modeler):
    """Test circular pattern."""
    design = modeler.create_design("d1")
    base = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    axis = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 0.01, 0.01), 1)
    base.subtract(axis)
    axis = base.edges[20]

    cutout = design.extrude_sketch("cylinder", Sketch().circle(Point2D([-0.2, 0]), 0.005), 1)
    base.subtract(cutout)

    assert base.volume.m == pytest.approx(
        Quantity(0.999821460184, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(base.faces) == 11

    # full two-dimensional test - creates 3 rings around the center
    success = modeler.geometry_commands.create_circular_pattern(
        base.faces[-1], axis, 12, np.pi * 2, True, 3, 0.05, UnitVector3D([1, 0, 0])
    )
    assert success
    assert base.volume.m == pytest.approx(
        Quantity(0.997072566612, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(base.faces) == 46

    # input validation test
    with pytest.raises(
        ValueError,
        match="If the pattern is two-dimensional, linear_count and linear_pitch must be provided.",
    ):
        modeler.geometry_commands.create_circular_pattern(base.faces[-1], axis, 12, np.pi * 2, True)
    with pytest.raises(
        ValueError,
        match=(
            "You provided linear_count and linear_pitch. Ensure two_dimensional is True if a "
            "two-dimensional pattern is desired."
        ),
    ):
        modeler.geometry_commands.create_circular_pattern(
            base.faces[-1], axis, 12, np.pi * 2, False, 3, 0.05
        )


def test_circular_pattern_about_line(modeler: Modeler):
    """Test circular pattern about line."""
    design = modeler.create_design("d1")
    base = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 20, 20), 20)

    cutout = design.extrude_sketch("cylinder", Sketch().circle(Point2D([-5, -5]), 1), 20)
    base.subtract(cutout)

    assert base.volume.m == pytest.approx(Quantity(7937.1681, UNITS.m**3).m, rel=1e-6, abs=1e-8)
    assert len(base.faces) == 7

    # full two-dimensional test - creates 3 rings around the center
    axis = Line(Point3D([0, 0, 0]), UNITVECTOR3D_Z)
    success = modeler.geometry_commands.create_circular_pattern(base.faces[-1], axis, 8, np.pi * 2)

    assert success
    assert base.volume.m == pytest.approx(Quantity(7497.3452, UNITS.m**3).m, rel=1e-6, abs=1e-8)
    assert len(base.faces) == 14


def test_fill_pattern(modeler: Modeler):
    """Test fill pattern."""
    design = modeler.create_design("d1")

    # grid fill pattern
    base = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    cutout = design.extrude_sketch("cylinder", Sketch().circle(Point2D([-0.4, -0.4]), 0.05), 1)
    base.subtract(cutout)
    assert base.volume.m == pytest.approx(
        Quantity(0.992146018366, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(base.faces) == 7

    success = modeler.geometry_commands.create_fill_pattern(
        base.faces[-1],
        base.edges[2],
        FillPatternType.GRID,
        0.01,
        0.1,
        0.1,
    )
    assert success
    assert base.volume.m == pytest.approx(
        Quantity(0.803650459151, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(base.faces) == 31

    # offset fill pattern
    base = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    cutout = design.extrude_sketch("cylinder", Sketch().circle(Point2D([-0.4, -0.4]), 0.05), 1)
    base.subtract(cutout)
    assert base.volume.m == pytest.approx(
        Quantity(0.992146018366, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(base.faces) == 7

    success = modeler.geometry_commands.create_fill_pattern(
        base.faces[-1],
        base.edges[2],
        FillPatternType.OFFSET,
        0.01,
        0.05,
        0.05,
    )
    assert success
    assert base.volume.m == pytest.approx(
        Quantity(0.670132771373, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(base.faces) == 48

    # skewed fill pattern
    base = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    cutout = design.extrude_sketch("cylinder", Sketch().circle(Point2D([-0.4, -0.4]), 0.05), 1)
    base.subtract(cutout)
    assert base.volume.m == pytest.approx(
        Quantity(0.992146018366, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(base.faces) == 7

    success = modeler.geometry_commands.create_fill_pattern(
        base.faces[-1],
        base.edges[2],
        FillPatternType.SKEWED,
        0.01,
        0.1,
        0.1,
        0.1,
        0.2,
        0.2,
        0.1,
    )
    assert success
    assert base.volume.m == pytest.approx(
        Quantity(0.787942495883, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(base.faces) == 33

    # update fill pattern
    base = design.extrude_sketch("update_fill", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    cutout = design.extrude_sketch("cylinder", Sketch().circle(Point2D([-0.4, -0.4]), 0.05), 1)
    base.subtract(cutout)
    base.translate(UnitVector3D([1, 0, 0]), 5)
    assert base.volume.m == pytest.approx(
        Quantity(0.992146018366, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(base.faces) == 7

    success = modeler.geometry_commands.create_fill_pattern(
        base.faces[-1],
        base.edges[2],
        FillPatternType.GRID,
        0.01,
        0.1,
        0.1,
    )
    assert success
    assert base.volume.m == pytest.approx(
        Quantity(0.803650459151, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(base.faces) == 31

    face = base.faces[3]
    modeler.geometry_commands.extrude_faces(face, 1, face.normal(0, 0))
    success = modeler.geometry_commands.update_fill_pattern(base.faces[-1])
    assert success
    assert base.volume.m == pytest.approx(Quantity(1.60730091830, UNITS.m**3).m, rel=1e-6, abs=1e-8)
    assert len(base.faces) == 56


def test_revolve_faces(modeler: Modeler):
    """Test revolve faces."""
    design = modeler.create_design("revolve_faces")
    base = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    bodies = modeler.geometry_commands.revolve_faces(
        base.faces[2], Line([0.5, 0.5, 0], [0, 0, 1]), np.pi * 3 / 2
    )
    assert len(bodies) == 0
    assert base.volume.m == pytest.approx(Quantity(3.35619449019, UNITS.m**3).m, rel=1e-6, abs=1e-8)
    assert len(base.faces) == 5


def test_revolve_faces_about_edge(modeler: Modeler):
    """Test revolve faces about edge."""
    design = modeler.create_design("revolve_faces_edge")
    base = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    bodies = modeler.geometry_commands.revolve_faces(base.faces[2], base.edges[5], np.pi * 3 / 2)

    assert len(bodies) == 0
    assert base.volume.m == pytest.approx(Quantity(3.35619449019, UNITS.m**3).m, rel=1e-6, abs=1e-8)
    assert len(base.faces) == 5


def test_revolve_faces_with_options(modeler: Modeler):
    """Test revolve faces with options."""
    # Parameters
    pitch = 0.7
    inner_diameter = 4
    width = 7
    height = 3.2

    # Cylinder Creation
    design = modeler.create_design("SquareNut")
    sketch = Sketch()
    sketch.circle(Point2D([0, 0], UNITS.mm), Quantity(inner_diameter / 2, UNITS.mm))
    cylinder0 = design.extrude_sketch("SquareNut", sketch, Quantity(height, UNITS.mm))

    # Create HexNut
    sketch1 = Sketch()
    sketch1.polygon(Point2D([0, 0]), Distance(width / 2, UNITS.mm), 4, Angle(45))
    hex_nut = design.extrude_sketch("HexNut", sketch1, Quantity(height, UNITS.mm), "+", False)

    copy1 = cylinder0.copy(design, "SquareNut")
    copy2 = hex_nut.copy(design, "SquareNut")
    copy2.subtract(copy1, False)
    design.delete_body(design.bodies[0].id)
    design.delete_body(design.bodies[0].id)

    plane2 = Plane(
        Point3D([0, (width) / 2, height], UNITS.mm),
        direction_x=UnitVector3D([0, 1, 0]),
        direction_y=UnitVector3D([0, 0, 1]),
    )
    sketch2 = Sketch(plane2)
    sketch2.segment(Point2D([-2 * pitch, pitch], UNITS.mm), Point2D([3 * pitch, 0], UNITS.mm))
    sketch2.segment(Point2D([3 * pitch, 0], UNITS.mm), Point2D([3 * pitch, -3 * pitch], UNITS.mm))
    sketch2.segment(
        Point2D([3 * pitch, -3 * pitch], UNITS.mm), Point2D([-2 * pitch, pitch], UNITS.mm)
    )
    cut_surface = design.create_surface("Cut", sketch2)

    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(1.16587614e-7, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )

    modeler.geometry_commands.revolve_faces(
        cut_surface.faces,
        Line(Point3D([0, 0, 0], UNITS.mm), UNITVECTOR3D_Z),
        np.pi * 2,
        ExtrudeType.CUT,
    )

    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(1.06173048542e-07, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )


def test_revolve_faces_up_to(modeler: Modeler):
    """Test revolve faces up to."""
    design = modeler.create_design("revolve_faces_up_to")
    base = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    bodies = modeler.geometry_commands.revolve_faces_up_to(
        base.faces[2],
        base.faces[4],
        Line([0.5, 0.5, 0], [0, 0, 1]),
        UnitVector3D([1, 0, 0]),
        ExtrudeType.FORCE_ADD,
    )
    assert len(bodies) == 0
    assert base.volume.m == pytest.approx(Quantity(1.78539816340, UNITS.m**3).m, rel=1e-6, abs=1e-8)
    assert len(base.faces) == 6


def test_revolve_faces_by_helix(modeler: Modeler):
    """Test revolve faces by helix."""
    design = modeler.create_design("revolve_faces_by_helix")
    base = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    modeler.geometry_commands.revolve_faces_by_helix(
        base.faces[2],
        Line([0.0, 0.0, 0], [1, 0, 0]),
        UnitVector3D([1, 0, 0]),
        5,
        1,
        np.pi / 4,
        True,
        True,
    )

    assert len(design.bodies) == 1
    assert len(design.bodies[0].faces) == 15
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(98.0, UNITS.m**3).m, rel=1e-6, abs=3e-4
    )


def test_revolve_faces_by_helix_with_options(modeler: Modeler):
    # Parameters
    pitch = 0.7
    inner_diameter = 4
    width = 7
    height = 3.2

    thread_length = height - pitch / 2

    # Cylinder Creation
    design = modeler.create_design("SquareNut")
    sketch = Sketch()
    sketch.circle(Point2D([0, 0], UNITS.mm), Quantity(inner_diameter / 2, UNITS.mm))
    cylinder0 = design.extrude_sketch("SquareNut", sketch, Quantity(height, UNITS.mm))

    # Create HexNut
    sketch1 = Sketch()
    sketch1.polygon(Point2D([0, 0]), Distance(width / 2, UNITS.mm), 4, Angle(45))
    hex_nut = design.extrude_sketch("HexNut", sketch1, Quantity(height, UNITS.mm), "+", False)

    copy1 = cylinder0.copy(design, "SquareNut")
    copy2 = hex_nut.copy(design, "SquareNut")
    copy2.subtract(copy1, False)
    design.delete_body(design.bodies[0].id)
    design.delete_body(design.bodies[0].id)

    plane2 = Plane(
        Point3D([0, (width) / 2, height], UNITS.mm),
        direction_x=UnitVector3D([0, 1, 0]),
        direction_y=UnitVector3D([0, 0, 1]),
    )
    sketch2 = Sketch(plane2)
    sketch2.segment(Point2D([-2 * pitch, pitch], UNITS.mm), Point2D([3 * pitch, 0], UNITS.mm))
    sketch2.segment(Point2D([3 * pitch, 0], UNITS.mm), Point2D([3 * pitch, -3 * pitch], UNITS.mm))
    sketch2.segment(
        Point2D([3 * pitch, -3 * pitch], UNITS.mm), Point2D([-2 * pitch, pitch], UNITS.mm)
    )
    cut_surface = design.create_surface("Cut", sketch2)

    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(1.16587614e-7, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )

    modeler.geometry_commands.revolve_faces(
        cut_surface.faces,
        Line(Point3D([0, 0, 0], UNITS.mm), UNITVECTOR3D_Z),
        np.pi * 2,
        ExtrudeType.CUT,
    )
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(1.06173048542e-07, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )

    starting_face_count = len(design.bodies[0].faces)
    current_face_count = len(design.bodies[0].faces)
    x = 0
    while starting_face_count == current_face_count:
        if x > 1000:
            break
        modeler.geometry_commands.extrude_faces(design.bodies[0].faces[-1], (0.05) / 1000)
        current_face_count = len(design.bodies[0].faces)
        x += 1

    thread_height = pitch * (3**0.5 / 2)
    thread_plane = Plane(
        Point3D([0, (inner_diameter) / 2, 0], UNITS.mm),
        direction_x=UNITVECTOR3D_Y,
        direction_y=UNITVECTOR3D_Z,
    )
    thread_sketch = Sketch(thread_plane)
    thread_sketch.segment(Point2D([0, 0], UNITS.mm), Point2D([0, pitch / 2], UNITS.mm))
    thread_sketch.segment(
        Point2D([0, pitch / 2], UNITS.mm),
        Point2D([thread_height * (3 / 8), (pitch / 2 - pitch / 8)], UNITS.mm),
    )
    thread_sketch.segment(
        Point2D([thread_height * (3 / 8), (pitch / 2 - pitch / 8)], UNITS.mm),
        Point2D([thread_height * (3 / 8), ((pitch / 4) / 2)], UNITS.mm),
    )
    thread_sketch.segment(
        Point2D([0, 0], UNITS.mm), Point2D([thread_height * (3 / 8), ((pitch / 4) / 2)], UNITS.mm)
    )
    thread_surface = design.create_surface("Thread", thread_sketch)
    dir = UNITVECTOR3D_Z
    axs = UNITVECTOR3D_Z
    modeler.geometry_commands.revolve_faces_by_helix(
        thread_surface.faces[0],
        Line(Point3D([0, 0, 0], UNITS.mm), axs),
        dir,
        2 * thread_length / 1000,
        pitch / 1000,
        0,
        True,
        True,
        ExtrudeType.CUT,
    )

    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(1.06173048542e-07, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )


def test_replace_face(modeler: Modeler):
    """Test replacing a face with another face."""
    design = modeler.create_design("replace_face")
    base = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    cutout = design.extrude_sketch("cylinder", Sketch().circle(Point2D([-0.4, -0.4]), 0.05), 1)
    base.subtract(cutout)

    # replace face with a new face
    new_face = design.extrude_sketch("new_face", Sketch().box(Point2D([0, 0]), 0.1, 0.1), 1)
    success = modeler.geometry_commands.replace_face(base.faces[-1], new_face.faces[0])
    assert success
    assert base.volume.m == pytest.approx(
        Quantity(0.992146018366, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(base.faces) == 7

    # replace face with an existing face
    success = modeler.geometry_commands.replace_face(base.faces[-1], base.faces[0])
    assert success
    assert base.volume.m == pytest.approx(
        Quantity(0.992146018366, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert len(base.faces) == 7


def test_split_body_by_plane(modeler: Modeler):
    """Test split body by plane"""
    design = modeler.create_design("split_body_by_plane")

    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert len(body.faces) == 6
    assert len(body.edges) == 12
    assert body.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    origin = Point3D([0, 0, 0.5])
    plane = Plane(origin, direction_x=[1, 0, 0], direction_y=[0, 1, 0])

    success = modeler.geometry_commands.split_body([body], plane=plane, extendfaces=True)
    assert success
    assert len(design.bodies) == 2
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(0.5, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert design.bodies[1].volume.m == pytest.approx(
        Quantity(0.5, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )

    # Retest with cutter implementation
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    origin = Point3D([0, 0, 0.5])
    plane = Plane(origin, direction_x=[1, 0, 0], direction_y=[0, 1, 0])

    success = modeler.geometry_commands.split_body(bodies=[body], cutter=plane, extendfaces=True)
    assert success
    assert len(design.bodies) == 4
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(0.5, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert design.bodies[1].volume.m == pytest.approx(
        Quantity(0.5, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )


def test_split_body_by_slicer_face(modeler: Modeler):
    """Test split body by slicer face"""
    design = modeler.create_design("split_body_by_slicer_face")

    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert len(body.faces) == 6
    assert len(body.edges) == 12
    assert body.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    body2 = design.extrude_sketch("box2", Sketch().box(Point2D([3, 0]), 1, 1), 0.5)
    assert len(body2.faces) == 6
    assert len(body2.edges) == 12
    assert body2.volume.m == pytest.approx(Quantity(0.5, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    face_to_split = body2.faces[1]

    success = modeler.geometry_commands.split_body(
        [body], slicers=[face_to_split], extendfaces=True
    )
    assert success
    assert len(design.bodies) == 3
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(0.5, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert design.bodies[1].volume.m == pytest.approx(
        Quantity(0.5, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert design.bodies[2].volume.m == pytest.approx(
        Quantity(0.5, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )

    # Retest with cutter implementation
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    body2 = design.extrude_sketch("box2", Sketch().box(Point2D([3, 0]), 1, 1), 0.5)
    face_to_split = body2.faces[1]

    success = modeler.geometry_commands.split_body(
        bodies=[body], cutter=face_to_split, extendfaces=True
    )
    assert success
    assert len(design.bodies) == 6
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(0.5, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert design.bodies[1].volume.m == pytest.approx(
        Quantity(0.5, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert design.bodies[2].volume.m == pytest.approx(
        Quantity(0.5, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )


def test_split_body_by_slicer_edge(modeler: Modeler):
    """Test split body by slicer edge"""
    design = modeler.open_file(FILES_DIR / "Edge_Slice_Test.dsco")

    assert len(design.bodies) == 1
    body = design.bodies[0]
    assert len(body.faces) == 4
    assert len(body.edges) == 3
    assert body.volume.m == pytest.approx(
        Quantity(6.283185307179587e-06, UNITS.m**3).m, rel=1e-5, abs=1e-8
    )

    edge_to_split = body.edges[2]

    success = modeler.geometry_commands.split_body(
        [body], slicers=[edge_to_split], extendfaces=True
    )
    assert success
    assert len(design.bodies) == 2
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(3.1415927e-06, UNITS.m**3).m, rel=1e-5, abs=1e-8
    )
    assert design.bodies[1].volume.m == pytest.approx(
        Quantity(3.1415927e-06, UNITS.m**3).m, rel=1e-5, abs=1e-8
    )

    # Retest with cutter implementation
    design = modeler.open_file(FILES_DIR / "Edge_Slice_Test.dsco")
    body = design.bodies[0]
    edge_to_split = body.edges[2]

    success = modeler.geometry_commands.split_body(
        bodies=[body], cutter=edge_to_split, extendfaces=True
    )
    assert success
    assert len(design.bodies) == 2
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(3.1415927e-06, UNITS.m**3).m, rel=1e-5, abs=1e-8
    )
    assert design.bodies[1].volume.m == pytest.approx(
        Quantity(3.1415927e-06, UNITS.m**3).m, rel=1e-5, abs=1e-8
    )


def test_split_body_by_face(modeler: Modeler):
    """Test split body by face"""
    design = modeler.create_design("split_body_by_face")

    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert len(body.faces) == 6
    assert len(body.edges) == 12
    assert body.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    body2 = design.extrude_sketch("box2", Sketch().box(Point2D([3, 0]), 1, 1), 0.5)
    assert len(body2.faces) == 6
    assert len(body2.edges) == 12
    assert body2.volume.m == pytest.approx(Quantity(0.5, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    face_to_split = body2.faces[1]

    success = modeler.geometry_commands.split_body([body], faces=[face_to_split], extendfaces=True)
    assert success is True

    assert len(design.bodies) == 3

    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(0.5, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert design.bodies[1].volume.m == pytest.approx(
        Quantity(0.5, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    assert design.bodies[2].volume.m == pytest.approx(
        Quantity(0.5, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )


def test_split_body_error_paths(modeler: Modeler):
    """Test that slicers from different bodies are rejected and one type is required."""
    design = modeler.create_design("split_body_mixed_slicers")
    body1 = design.extrude_sketch("box1", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    body2 = design.extrude_sketch("box2", Sketch().box(Point2D([3, 0]), 1, 1), 1)

    with pytest.raises(GeometryRuntimeError, match="Exactly one of 'cutter', 'plane',"):
        modeler.geometry_commands.split_body(bodies=[body1])
    with pytest.raises(GeometryRuntimeError, match="'cutter' must not be an empty list."):
        modeler.geometry_commands.split_body(bodies=[body1], cutter=[])
    with pytest.raises(GeometryRuntimeError, match="'cutter' must be a Plane, Edge, or Face."):
        modeler.geometry_commands.split_body(bodies=[body1], cutter=body1.vertices[0])
    with pytest.raises(GeometryRuntimeError, match="All slicers must belong to the same body"):
        modeler.geometry_commands.split_body(
            bodies=[body1], slicers=[body1.edges[0], body2.edges[0]]
        )
    with pytest.raises(GeometryRuntimeError, match="All faces must belong to the same body"):
        modeler.geometry_commands.split_body(bodies=[body1], faces=[body1.faces[0], body2.faces[0]])


def test_get_round_info(modeler: Modeler):
    """Test getting the round info from a face"""
    design = modeler.create_design("full_fillet")

    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert len(body.faces) == 6
    assert len(body.edges) == 12
    assert body.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    modeler.geometry_commands.fillet(body.edges[0], 0.1)
    assert len(body.faces) == 7
    assert len(body.edges) == 15
    assert body.volume.m == pytest.approx(
        Quantity(0.9978539816339744, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )

    _, radius = modeler.geometry_commands.get_round_info(body.faces[6])
    assert radius == pytest.approx(Quantity(0.1, UNITS.m).m, rel=1e-6, abs=1e-8)


def test_get_empty_round_info(modeler: Modeler):
    """Test getting the round info from a face that does not have any rounding"""
    design = modeler.create_design("full_fillet")

    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert len(body.faces) == 6
    assert len(body.edges) == 12
    assert body.volume.m == pytest.approx(Quantity(1, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    _, radius = modeler.geometry_commands.get_round_info(body.faces[5])
    assert radius == 0.0


def test_linear_pattern_on_imported_geometry_faces(modeler: Modeler):
    """Test create a linear pattern on imported geometry"""
    design = modeler.open_file(FILES_DIR / "LinearPatterns.scdocx")
    assert len(design.bodies) == 1
    assert len(design.bodies[0].faces) == 11
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(7.227e-6, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    success = modeler.geometry_commands.create_linear_pattern(
        [
            design.bodies[0].faces[1],
            design.bodies[0].faces[2],
            design.bodies[0].faces[0],
            design.bodies[0].faces[4],
            design.bodies[0].faces[3],
        ],
        design.bodies[0].edges[12],
        13,
        0.004,
        True,
        7,
        0.007,
    )
    assert len(design.bodies) == 1
    assert len(design.bodies[0].faces) == 266
    assert success
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(1.08992e-5, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )


def test_modify_linear_pattern_on_imported_geometry_faces(modeler: Modeler):
    """Test modifying a linear pattern on an imported geometry"""
    design = modeler.open_file(FILES_DIR / "LinearPatternsModify.scdocx")
    assert len(design.bodies) == 1
    assert len(design.bodies[0].faces) == 266
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(1.08992e-5, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    success = modeler.geometry_commands.modify_linear_pattern(
        [
            design.bodies[0].faces[1],
            design.bodies[0].faces[2],
            design.bodies[0].faces[0],
            design.bodies[0].faces[4],
            design.bodies[0].faces[3],
        ],
        10,
        0.004,
        3,
        0.0105,
        0,
        0,
    )
    assert success
    assert len(design.bodies) == 1
    assert len(design.bodies[0].faces) == 156
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(9.3152e-6, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )


def test_circular_pattern_on_imported_geometry_faces(modeler: Modeler):
    """Test creating a circular pattern out of imported geometry"""
    design = modeler.open_file(FILES_DIR / "Fan_OneBlade_CircularPatter.scdocx")
    assert len(design.bodies) == 1
    assert len(design.bodies[0].faces) == 13
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(0.00019496, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    success = modeler.geometry_commands.create_circular_pattern(
        [
            design.bodies[0].faces[10],
            design.bodies[0].faces[11],
            design.bodies[0].faces[7],
            design.bodies[0].faces[9],
            design.bodies[0].faces[8],
            design.bodies[0].faces[12],
        ],
        design.bodies[0].edges[3],
        8,
        np.pi * 2,
        False,
        None,
        None,
        None,
    )
    assert len(design.bodies) == 1
    assert len(design.bodies[0].faces) == 55
    assert success
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(0.0002373, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )


def test_circular_pattern_on_imported_geometry_faces_modify(modeler: Modeler):
    """Test creating a circular pattern out of imported geometry and modifying it"""
    design = modeler.open_file(FILES_DIR / "Fan_OneBlade_CircularPatter.scdocx")
    assert len(design.bodies) == 1
    assert len(design.bodies[0].faces) == 13
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(0.00019496, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    success = modeler.geometry_commands.create_circular_pattern(
        [
            design.bodies[0].faces[10],
            design.bodies[0].faces[11],
            design.bodies[0].faces[7],
            design.bodies[0].faces[9],
            design.bodies[0].faces[8],
            design.bodies[0].faces[12],
        ],
        design.bodies[0].edges[3],
        8,
        np.pi * 2,
        False,
        None,
        None,
        None,
    )
    assert len(design.bodies) == 1
    assert len(design.bodies[0].faces) == 55
    assert success
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(0.0002373, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    success = modeler.geometry_commands.modify_circular_pattern(
        [design.bodies[0].faces[30]], 12, 0, 0.523598775598
    )
    assert len(design.bodies) == 1
    assert len(design.bodies[0].faces) == 79
    assert success
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(0.0002615594337, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )


def test_fill_pattern_on_imported_geometry_faces(modeler: Modeler):
    """Test create a fill pattern on imported geometry"""
    design = modeler.open_file(FILES_DIR / "FillPattern.scdocx")
    assert len(design.bodies) == 1
    assert len(design.bodies[0].faces) == 12
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(8.267e-6, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    success = modeler.geometry_commands.create_fill_pattern(
        [
            design.bodies[0].faces[3],
            design.bodies[0].faces[4],
            design.bodies[0].faces[2],
            design.bodies[0].faces[5],
            design.bodies[0].faces[1],
            design.bodies[0].faces[0],
        ],
        design.bodies[0].edges[0],
        FillPatternType.GRID,
        0.0005,
        0.00075,
        0.001,
    )
    assert len(design.bodies) == 1
    assert len(design.bodies[0].faces) == 294
    assert success
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(4.40535e-6, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )


def test_update_fill_pattern_on_imported_geometry_faces(modeler: Modeler):
    """Test modify a fill pattern on imported geometry"""
    design = modeler.open_file(FILES_DIR / "FillPatternUpdate.scdocx")
    assert len(design.bodies) == 1
    assert len(design.bodies[0].faces) == 294
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(4.40535e-6, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    face = design.bodies[0].faces[3]
    modeler.geometry_commands.extrude_faces(face, 0.001, face.normal(0, 0))
    assert len(design.bodies) == 1
    assert len(design.bodies[0].faces) == 294
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(5.2270374e-6, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )
    success = modeler.geometry_commands.update_fill_pattern(design.bodies[0].faces[3])
    assert success
    assert len(design.bodies) == 1
    assert len(design.bodies[0].faces) == 342
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(4.70663693e-6, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )


def test_move_translate(modeler: Modeler):
    design = modeler.create_design("move_translate_box")
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)

    # Create a named selection of 2 faces
    ns = design.create_named_selection("ns1", faces=[body.faces[0], body.faces[1]])
    assert len(ns.faces) == 2

    # Verify the original vertices
    expected_vertices = [
        Point3D([-1.0, -1.0, 0.0]),
        Point3D([1.0, -1.0, 0.0]),
        Point3D([-1.0, 1.0, 0.0]),
        Point3D([1.0, 1.0, 0.0]),
    ]

    original_vertices = []
    for edge in body.faces[0].edges:
        original_vertices.extend([edge.start, edge.end])

    assert np.isin(expected_vertices, original_vertices).all()

    # Translate the named selection
    success = modeler.geometry_commands.move_translate(ns, UNITVECTOR3D_Z, Distance(2, UNITS.m))
    assert success

    # Verify the translation
    expected_vertices = [
        Point3D([-1.0, -1.0, 2.0]),
        Point3D([1.0, -1.0, 2.0]),
        Point3D([-1.0, 1.0, 2.0]),
        Point3D([1.0, 1.0, 2.0]),
    ]

    translated_vertices = []
    for edge in body.faces[0].edges:
        translated_vertices.extend([edge.start, edge.end])

    # Check that the faces have been translated
    assert np.isin(expected_vertices, translated_vertices).all()


def test_move_translate_component(modeler: Modeler):
    # Create a design and a component, then add a box to the component
    design = modeler.create_design("MyDesign")
    component = design.add_component("MyComponent")

    # Create a sketch and extrude
    sketch = Sketch().box(Point2D([0, 0]), 1, 1)
    box_body = component.extrude_sketch("BoxBody", sketch, 1)

    # Add the component to a named selection
    ns = design.create_named_selection("ComponentNS", components=[component])

    # Move the component
    success = modeler.geometry_commands.move_translate(
        ns,
        UNITVECTOR3D_Z,
        Distance(2, UNITS.m),
    )
    assert success

    # Check the new location of the box body
    expected_vertices = [
        Point3D([-0.5, -0.5, 2.0]),
        Point3D([0.5, -0.5, 2.0]),
        Point3D([-0.5, 0.5, 2.0]),
        Point3D([0.5, 0.5, 2.0]),
        Point3D([-0.5, -0.5, 3.0]),
        Point3D([0.5, -0.5, 3.0]),
        Point3D([-0.5, 0.5, 3.0]),
        Point3D([0.5, 0.5, 3.0]),
    ]

    translated_vertices = []
    for edge in box_body.edges:
        translated_vertices.extend([edge.start, edge.end])

    # Check that the vertices have been translated
    assert np.isin(expected_vertices, translated_vertices).all()


def test_move_translate_faces_and_edges(modeler: Modeler):
    """Test move_translate with direct face and edge inputs (no NamedSelection)."""
    is_v0 = modeler._grpc_client.services.version == GeometryApiProtos.V0
    is_pre_271 = modeler._grpc_client.backend_version < (27, 1, 0)

    # On v0 or pre-27.1 backends, passing faces/edges must raise ValueError.
    if is_v0 or is_pre_271:
        design = modeler.create_design("move_translate_guard")
        body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)
        with pytest.raises(ValueError, match="27R1"):
            modeler.geometry_commands.move_translate(
                body.faces[0], UNITVECTOR3D_Z, Distance(1, UNITS.m)
            )
        return

    # --- Single face ---
    design = modeler.create_design("move_translate_single_face")
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)

    # Find the bottom face: all vertices at z=0
    bottom_face = next(
        (face for face in body.faces if np.allclose(face.normal(0, 0), -UNITVECTOR3D_Z)), None
    )
    assert bottom_face is not None

    # Translate the bottom face up by 1 m — compresses the box from height 2 to 1
    success = modeler.geometry_commands.move_translate(
        bottom_face, UNITVECTOR3D_Z, Distance(1, UNITS.m)
    )
    assert success

    # The bottom face should now sit at z=1
    new_verts = []
    for edge in bottom_face.edges:
        new_verts.extend([edge.start, edge.end])
    assert all(pytest.approx(v[2], abs=1e-6) == 1.0 for v in new_verts)

    # --- List of faces ---
    design2 = modeler.create_design("move_translate_face_list")
    body2 = design2.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)

    # Find the bottom face and one adjacent side face
    bottom_face2 = next(
        (face for face in body2.faces if np.allclose(face.normal(0, 0), -UNITVECTOR3D_Z)), None
    )
    assert bottom_face2 is not None

    # Translate both faces together
    success = modeler.geometry_commands.move_translate(
        [bottom_face2, body2.faces[1]], UNITVECTOR3D_Z, Distance(1, UNITS.m)
    )
    assert success

    # --- Single edge ---
    design3 = modeler.create_design("move_translate_single_edge")
    body3 = design3.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)

    # Pick an edge on the bottom face
    bottom_edge = body3.faces[0].edges[0]
    success = modeler.geometry_commands.move_translate(
        bottom_edge, UNITVECTOR3D_Z, Distance(1, UNITS.m)
    )
    assert success

    # --- List of edges ---
    design4 = modeler.create_design("move_translate_edge_list")
    body4 = design4.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)

    edges = [body4.faces[0].edges[0], body4.faces[0].edges[1]]
    success = modeler.geometry_commands.move_translate(edges, UNITVECTOR3D_Z, Distance(1, UNITS.m))
    assert success


def test_move_translate_bodies_and_components(modeler: Modeler):
    """Test move_translate with direct body and component inputs (no NamedSelection)."""
    is_v0 = modeler._grpc_client.services.version == GeometryApiProtos.V0
    is_pre_271 = modeler._grpc_client.backend_version < (27, 1, 0)

    # On v0 or pre-27.1 backends, passing bodies/components must raise ValueError.
    if is_v0 or is_pre_271:
        design = modeler.create_design("move_translate_body_guard")
        body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)
        with pytest.raises(ValueError, match="27R1"):
            modeler.geometry_commands.move_translate(body, UNITVECTOR3D_Z, Distance(1, UNITS.m))
        return

    # --- Single body ---
    design = modeler.create_design("move_translate_single_body")
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)

    success = modeler.geometry_commands.move_translate(body, UNITVECTOR3D_Z, Distance(1, UNITS.m))
    assert success

    bottom_face = next(
        (face for face in body.faces if np.allclose(face.normal(0, 0), -UNITVECTOR3D_Z)), None
    )
    assert bottom_face is not None
    translated_vertices = []
    for edge in bottom_face.edges:
        translated_vertices.extend([edge.start, edge.end])
    assert all(pytest.approx(v[2], abs=1e-6) == 1.0 for v in translated_vertices)

    # --- List of bodies ---
    design2 = modeler.create_design("move_translate_body_list")
    body2a = design2.extrude_sketch("box1", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    body2b = design2.extrude_sketch("box2", Sketch().box(Point2D([3, 0]), 1, 1), 1)

    success = modeler.geometry_commands.move_translate(
        [body2a, body2b], UNITVECTOR3D_Z, Distance(2, UNITS.m)
    )
    assert success

    # --- Single component ---
    design3 = modeler.create_design("move_translate_single_component")
    component3 = design3.add_component("MyComponent")
    box3 = component3.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)

    success = modeler.geometry_commands.move_translate(
        component3, UNITVECTOR3D_Z, Distance(2, UNITS.m)
    )
    assert success

    expected_vertices = [
        Point3D([-0.5, -0.5, 2.0]),
        Point3D([0.5, -0.5, 2.0]),
        Point3D([-0.5, 0.5, 2.0]),
        Point3D([0.5, 0.5, 2.0]),
        Point3D([-0.5, -0.5, 3.0]),
        Point3D([0.5, -0.5, 3.0]),
        Point3D([-0.5, 0.5, 3.0]),
        Point3D([0.5, 0.5, 3.0]),
    ]
    translated_vertices = []
    for edge in box3.edges:
        translated_vertices.extend([edge.start, edge.end])
    assert np.isin(expected_vertices, translated_vertices).all()

    # --- List of components ---
    design4 = modeler.create_design("move_translate_component_list")
    comp4a = design4.add_component("CompA")
    comp4b = design4.add_component("CompB")
    comp4a.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    comp4b.extrude_sketch("box", Sketch().box(Point2D([3, 0]), 1, 1), 1)

    success = modeler.geometry_commands.move_translate(
        [comp4a, comp4b], UNITVECTOR3D_Z, Distance(1, UNITS.m)
    )
    assert success


def test_move_rotate(modeler: Modeler):
    design = modeler.create_design("move_rotate_box")
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)

    # Create a named selection of 2 faces
    ns = design.create_named_selection("ns1", bodies=[body])
    assert len(ns.bodies) == 1

    # Verify the original vertices
    expected_vertices = [
        Point3D([-1.0, -1.0, 0.0]),
        Point3D([1.0, -1.0, 0.0]),
        Point3D([-1.0, 1.0, 0.0]),
        Point3D([1.0, 1.0, 0.0]),
        Point3D([-1.0, -1.0, 2.0]),
        Point3D([1.0, -1.0, 2.0]),
        Point3D([-1.0, 1.0, 2.0]),
        Point3D([1.0, 1.0, 2.0]),
    ]

    original_vertices = []
    for edge in body.edges:
        original_vertices.extend([edge.start, edge.end])

    assert np.isin(expected_vertices, original_vertices).all()

    # Rotate the named selection
    success = modeler.geometry_commands.move_rotate(
        ns, Line([0, 1, 2], [1, 0, 0]), Angle(np.pi / 2, UNITS.rad)
    )
    assert success

    # Verify the rotation
    expected_vertices = [
        Point3D([-1.0, 1.0, 0.0]),
        Point3D([1.0, 1.0, 0.0]),
        Point3D([-1.0, 1.0, 2.0]),
        Point3D([1.0, 1.0, 2.0]),
        Point3D([-1.0, 3.0, 0.0]),
        Point3D([1.0, 3.0, 0.0]),
        Point3D([-1.0, 3.0, 2.0]),
        Point3D([1.0, 3.0, 2.0]),
    ]

    rotated_vertices = []
    for edge in body.edges:
        rotated_vertices.extend([edge.start, edge.end])

    # Check that the faces have been rotated
    assert np.isin(expected_vertices, rotated_vertices).all()


def test_offset_face_set_radius(modeler: Modeler):
    """Test offsetting a face with a set radius"""
    design = modeler.create_design("offset_face_set_radius")
    box = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)
    assert len(box.faces) == 6
    assert box.volume.m == pytest.approx(Quantity(8, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    # Add a hole to a box
    hole = design.extrude_sketch("hole", Sketch().circle(Point2D([0, 0]), 0.5), 2)
    box.subtract(hole)
    assert box.volume.m == pytest.approx(Quantity(6.4292, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    # Change radius of hole
    success = modeler.geometry_commands.offset_faces_set_radius(box.faces[6], 0.25)
    assert success

    assert box.volume.m == pytest.approx(Quantity(7.6073, UNITS.m**3).m, rel=1e-6, abs=1e-8)


def test_move_imprint_edges(modeler: Modeler):
    """Test moving imprint edges."""
    design = modeler.create_design("move_imprint_edges")
    box = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)

    # Create a cylinder cutting through the box
    cylinder = design.extrude_sketch("cylinder", Sketch().circle(Point2D([0, 0]), 0.5), 2)

    # Imprint the top edge of the cylindrical hole
    edges = cylinder.faces[1].edges
    trimmed_curves = [edges[0].shape]
    new_edges, new_faces = box.imprint_curves(faces=[box.faces[1]], trimmed_curves=trimmed_curves)

    assert len(new_edges) == 1
    assert len(new_faces) == 1

    # Move the imprinted edge to create new face and edge
    modeler.geometry_commands.move_imprint_edges([edges[0]], UNITVECTOR3D_Y, 0.1)

    # Verify the new edges and faces
    assert len(box.edges) == 13
    assert len(box.faces) == 7


def test_offset_edges(modeler: Modeler):
    """Test offsetting edges of a surface body."""
    design = modeler.create_design("offset_edges")

    # Create rectangular surface
    sketch = Sketch().box(Point2D([0, 0]), 2, 2)
    surface = design.create_surface("surface", sketch)

    assert (
        modeler.measurement_tools.min_distance_between_objects(
            surface.edges[0], surface.edges[2]
        ).distance.value.m
        == 2
    )
    assert len(surface.faces) == 1
    assert len(surface.edges) == 4

    # Offset the imprinted edge to create new face and edge
    modeler.geometry_commands.offset_edges([surface.edges[0], surface.edges[2]], 5)

    # Verify the new edges and faces
    assert (
        modeler.measurement_tools.min_distance_between_objects(
            surface.edges[0], surface.edges[2]
        ).distance.value.m
        == 12
    )
    assert len(surface.faces) == 1
    assert len(surface.edges) == 4


def test_draft_faces(modeler: Modeler):
    """Test drafting faces."""
    design = modeler.create_design("draft_faces")
    box = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)

    assert box.faces[2].area.m == pytest.approx(Quantity(4, UNITS.m**2).m, rel=1e-6, abs=1e-8)

    # Create a face to draft
    faces = box.faces[2:]
    ref_faces = [box.faces[1]]

    # Draft the face
    drafted_faces = modeler.geometry_commands.draft_faces(
        faces, ref_faces, DraftSide.NO_SPLIT, Angle(10, UNITS.deg), ExtrudeType.ADD
    )

    assert len(drafted_faces) == 0
    assert box.faces[2].area.m == pytest.approx(
        Quantity(4.777895, UNITS.m**2).m, rel=1e-6, abs=1e-8
    )


def test_thicken_faces(modeler: Modeler):
    """Test thickening faces."""
    design = modeler.create_design("thicken_faces")
    box = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)

    assert len(box.faces) == 6
    assert box.volume.m == pytest.approx(Quantity(8, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    # Thicken the top face
    success = modeler.geometry_commands.thicken_faces(
        [box.faces[1]], UNITVECTOR3D_Z, 0.1, ExtrudeType.ADD, False, False
    )
    assert success

    assert box.volume.m == pytest.approx(Quantity(8.4, UNITS.m**3).m, rel=1e-6, abs=1e-8)


def test_thicken_surface_body(modeler: Modeler):
    """Test thickening a surface body."""
    design = modeler.create_design("thicken_surface_body")

    # Create rectangular surface
    sketch = Sketch().box(Point2D([0, 0]), 2, 2)
    surface = design.create_surface("surface", sketch)

    assert len(surface.faces) == 1
    assert len(surface.edges) == 4
    assert surface.is_surface

    # Thicken the surface body
    success = modeler.geometry_commands.thicken_faces(
        [surface.faces[0]], UNITVECTOR3D_Z, 0.1, ExtrudeType.ADD, False, False
    )
    assert success

    assert len(design.bodies) == 1
    assert design.bodies[0].volume.m == pytest.approx(
        Quantity(0.4, UNITS.m**3).m, rel=1e-6, abs=1e-8
    )


def test_failures_to_extrude(modeler: Modeler):
    """Add test that covers code for failing to extrude in different ways."""
    # First need to create surface to extrude from
    sketch = Sketch()
    p1 = Point2D([0, 0])
    p2 = Point2D([10, 0])
    p3 = Point2D([10, 5])
    p4 = Point2D([0, 5])
    sketch.segment(p1, p2)
    sketch.segment(p2, p3)
    sketch.segment(p3, p4)
    sketch.segment(p4, p1)
    design = modeler.create_design("SimpleFaceDesign")
    surface = design.create_surface("SimpleFace", sketch)
    grpc_client = modeler.client
    geometry_commands = GeometryCommands(grpc_client, _internal_use=True)

    # Failing to extrude single face
    results = geometry_commands.extrude_faces(
        faces=surface.faces[0],
        distance=10,
        direction=UnitVector3D([1, 0, 0]),
        extrude_type=ExtrudeType.ADD,
        pull_symmetric=False,
    )
    assert results == []
    # Then adding a check to ensure no new faces were made
    assert len(design.bodies[0].faces) == 1
    # For the rest of the failures, we need a 2nd surface so here is creating the circle
    circle_sketch = Sketch()
    circle_sketch.circle(Point2D([20, 20]), 5.0)
    circle_surface = design.create_surface("CircleSurface", circle_sketch)
    # The square surface needs to be rotate to make some of the extrustion not valid
    surface.rotate(Point3D([0, 0, 0]), UnitVector3D([0, 1, 0]), np.pi / 2)
    # Failing to extrude edge
    results = geometry_commands.extrude_edges(
        edges=circle_surface.edges[0],
        distance=10,
        from_face=surface.faces[0],
    )
    assert results == []
    assert len(design.bodies[0].faces) == 1
    assert len(design.bodies[1].faces) == 1
    # Failing to extrude edge up to
    results = geometry_commands.extrude_edges_up_to(
        circle_surface.edges[0],
        surface.faces[0],
        Point3D([0, 0, 0]),
        UnitVector3D([1, 0, 0]),
    )
    assert results == []
    assert len(design.bodies[0].faces) == 1
    assert len(design.bodies[1].faces) == 1
    # Failing to revolve face
    results = geometry_commands.revolve_faces(
        selection=circle_surface.faces[0],
        axis=Line([0, 0, 1], [0, 0, 1]),
        angle=-np.pi * 3 / 2,
    )
    assert results == []
    assert len(design.bodies[0].faces) == 1
    assert len(design.bodies[1].faces) == 1
    # Failing to revolve face up to
    results = modeler.geometry_commands.revolve_faces_up_to(
        circle_surface.faces[0],
        surface.faces[0],
        Line([0.5, 0.5, 0], [0, 0, 1]),
        UnitVector3D([1, 0, 0]),
        ExtrudeType.FORCE_ADD,
    )
    assert results == []
    assert len(design.bodies[0].faces) == 1
    assert len(design.bodies[1].faces) == 1

    # Failing to revolve face by helix
    if modeler._grpc_client.backend_version >= (25, 2, 0):
        modeler.geometry_commands.revolve_faces_by_helix(
            circle_surface.faces[0],
            Line([0.5, 0.5, 0], [0, 0, 1]),
            UnitVector3D([1, 0, 0]),
            5,
            1,
            np.pi / 4,
            True,
            True,
        )

        # TODO: issue with assertion.. to be investigated. Random failures between 1 and 4 for len
        # https://github.com/ansys/pyansys-geometry/issues/3147
        # assert len(design.bodies[1].faces) == 4


def test_offset_faces(modeler: Modeler):
    """Test offsetting faces."""
    design = modeler.create_design("offset_faces")
    box = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)

    assert len(box.faces) == 6
    assert box.volume.m == pytest.approx(Quantity(8, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    # Offset the top face
    modeler.geometry_commands.offset_faces([box.faces[1]], 0.1, UNITVECTOR3D_Z, ExtrudeType.ADD)

    assert box.volume.m == pytest.approx(Quantity(8.4, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    # Test with two boxes
    box2 = design.extrude_sketch("box2", Sketch().box(Point2D([3, 0]), 2, 2), 2)

    assert len(box2.faces) == 6
    assert box2.volume.m == pytest.approx(Quantity(8, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    # Offset the top face of both boxes
    modeler.geometry_commands.offset_faces(
        [box.faces[1], box2.faces[1]], 0.1, UNITVECTOR3D_Z, ExtrudeType.ADD
    )

    assert box.volume.m == pytest.approx(Quantity(8.8, UNITS.m**3).m, rel=1e-6, abs=1e-8)
    assert box2.volume.m == pytest.approx(Quantity(8.4, UNITS.m**3).m, rel=1e-6, abs=1e-8)


def test_revolve_edges(modeler: Modeler):
    """Test revolving edges."""
    design = modeler.create_design("revolve_edges")
    box = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)

    assert len(box.faces) == 6
    assert box.volume.m == pytest.approx(Quantity(8, UNITS.m**3).m, rel=1e-6, abs=1e-8)

    # Revolve one edge of the box
    edge = box.faces[2].edges[0]
    axis = Line(Point3D([0, 0, 0], UNITS.m), UNITVECTOR3D_Z)
    modeler.geometry_commands.revolve_edges(edge, axis, Angle(np.pi / 2, UNITS.rad), True)

    assert len(design.bodies) == 2
    assert design.bodies[0].volume.m == pytest.approx(Quantity(8, UNITS.m**3).m, rel=1e-6, abs=1e-8)
    assert design.bodies[1].is_surface
    assert design.bodies[1].faces[0].area.m == pytest.approx(
        Quantity(8.88576587632, UNITS.m**2).m, rel=1e-6, abs=1e-8
    )


def test_intersect_curve_and_surface(modeler: Modeler):
    """Test intersection of curves and surfaces."""
    curve = Line(Point3D([0, 0, 0]), [1, 0, 0])
    surface = Sphere([0, 0, 0], 1)

    points = modeler.geometry_commands.intersect_curve_and_surface(curve, surface)

    assert len(points) == 2
    assert np.allclose(points[0], Point3D([-1, 0, 0]))
    assert np.allclose(points[1], Point3D([1, 0, 0]))

    # try nurbs surface
    design = modeler.open_file(FILES_DIR / "nurbs_surface.scdocx")
    surface = design.bodies[0].faces[0].shape.geometry
    points = modeler.geometry_commands.intersect_curve_and_surface(
        Line([0.04, 0.07, 0], [0, 0, 1]), surface
    )
    assert len(points) == 1
    assert np.allclose(points[0], Point3D([0.04, 0.07, 0.00029651]))


def test_revolve_points_line_axis(modeler: Modeler):
    """Test revolving design points around a line axis with all supported angle input types.

    Covers: Angle, Quantity, and raw float (radians) as the angle argument.
    """
    from ansys.geometry.core.designer.designcurve import DesignCurve

    design = modeler.create_design("revolve_points_line_axis")
    axis = Line(Point3D([0, 0, 0]), UNITVECTOR3D_Z)

    # Angle type: quarter arc at r=1 → arc length = pi/2
    dp1 = design.add_design_point("point1", Point3D([1, 0, 0], UNITS.m))
    curves1 = modeler.geometry_commands.revolve_points(dp1, axis, Angle(np.pi / 2, UNITS.rad))
    assert len(curves1) == 1
    assert isinstance(curves1[0], DesignCurve)
    assert curves1[0].length.value.m == pytest.approx(np.pi / 2, rel=1e-5, abs=1e-8)

    # Quantity type: 90 deg == pi/2 rad at r=1 → same arc length
    dp2 = design.add_design_point("point2", Point3D([1, 0, 0], UNITS.m))
    curves2 = modeler.geometry_commands.revolve_points(dp2, axis, Quantity(90, UNITS.deg))
    assert len(curves2) == 1
    assert isinstance(curves2[0], DesignCurve)
    assert curves2[0].length.value.m == pytest.approx(np.pi / 2, rel=1e-5, abs=1e-8)

    # Raw float (radians): full circle at r=2 → circumference = 4*pi
    dp3 = design.add_design_point("point3", Point3D([2, 0, 0], UNITS.m))
    curves3 = modeler.geometry_commands.revolve_points(dp3, axis, 2 * np.pi)
    assert len(curves3) == 1
    assert isinstance(curves3[0], DesignCurve)
    assert curves3[0].length.value.m == pytest.approx(4 * np.pi, rel=1e-5, abs=1e-8)


def test_revolve_points_multiple_points(modeler: Modeler):
    """Test revolving multiple design points at once."""
    from ansys.geometry.core.designer.designcurve import DesignCurve

    design = modeler.create_design("revolve_points_multiple")

    # Create multiple design points at different positions
    dp1 = design.add_design_point("point1", Point3D([1, 0, 0], UNITS.m))
    dp2 = design.add_design_point("point2", Point3D([2, 0, 0], UNITS.m))
    dp3 = design.add_design_point("point3", Point3D([1, 0, 1], UNITS.m))

    # Revolve all points around Z axis by pi radians (semicircle)
    axis = Line(Point3D([0, 0, 0]), UNITVECTOR3D_Z)
    curves = modeler.geometry_commands.revolve_points(
        [dp1, dp2, dp3], axis, Angle(np.pi, UNITS.rad)
    )

    # Should create 3 semicircular arcs
    assert len(curves) == 3
    assert all(isinstance(c, DesignCurve) for c in curves)


def test_revolve_points_with_different_axis_origin(modeler: Modeler):
    """Test revolving a design point around an axis not at origin."""
    from ansys.geometry.core.designer.designcurve import DesignCurve

    design = modeler.create_design("revolve_points_offset_axis")

    # Create a design point
    dp = design.add_design_point("point1", Point3D([2, 0, 0], UNITS.m))

    # Revolve around a Z axis centered at (1, 0, 0) - so radius is 1
    axis = Line(Point3D([1, 0, 0]), UNITVECTOR3D_Z)
    curves = modeler.geometry_commands.revolve_points(dp, axis, Angle(np.pi, UNITS.rad))

    # Semicircle arc length = pi * r = pi * 1
    assert len(curves) == 1
    assert isinstance(curves[0], DesignCurve)
    assert curves[0].length.value.m == pytest.approx(np.pi, rel=1e-5, abs=1e-8)


def test_revolve_points_edge_axis(modeler: Modeler):
    """Test revolving a design point using an edge as axis, valid and invalid cases."""
    from ansys.geometry.core.designer.designcurve import DesignCurve
    from ansys.geometry.core.designer.edge import CurveType

    design = modeler.create_design("revolve_points_edge_axis")

    # Create a box to obtain a straight (line-type) edge for the axis
    box = design.extrude_sketch("box", Sketch().box(Point2D([3, 3]), 1, 1), 1)
    dp = design.add_design_point("point1", Point3D([0, 0, 0.5], UNITS.m))

    # Find a vertical (Z-direction) edge to use as the revolve axis
    vertical_edge = None
    for edge in box.edges:
        direction = np.array(edge.end) - np.array(edge.start)
        if np.allclose(direction[:2], [0, 0]) and abs(direction[2]) > 0.5:
            vertical_edge = edge
            break

    assert vertical_edge is not None, "Could not find a vertical edge"

    curves = modeler.geometry_commands.revolve_points(dp, vertical_edge, np.pi / 4)
    assert len(curves) == 1
    assert isinstance(curves[0], DesignCurve)

    # A circular (non-line) edge as axis must raise ValueError
    sketch = Sketch()
    sketch.circle(Point2D([0, 0]), 1)
    cylinder = design.extrude_sketch("cylinder", sketch, 1)
    dp2 = design.add_design_point("point2", Point3D([3, 0, 0.5], UNITS.m))

    circular_edge = None
    for edge in cylinder.edges:
        if edge.curve_type != CurveType.CURVETYPE_LINE:
            circular_edge = edge
            break

    assert circular_edge is not None, "Could not find a circular edge"

    with pytest.raises(ValueError, match="Only edges that are lines"):
        modeler.geometry_commands.revolve_points(dp2, circular_edge, np.pi / 2)


def test_revolve_points_by_helix(modeler: Modeler):
    """Test revolving design points by helix with all supported input types.

    Creates a design point at (1, 0, 0) and revolves it around the Z axis to form
    a helix.  Covers Distance, Quantity, and raw float for height/pitch, and
    Angle, Quantity, and raw float (radians) for taper_angle.
    """
    from ansys.geometry.core.designer.designcurve import DesignCurve

    axis = Line(Point3D([0, 0, 0]), UNITVECTOR3D_Z)

    # --- Distance / Angle types ---
    # r=1m, height=1m, pitch=0.1m → 10 turns; helix arc = 10 * sqrt((2π*1)² + 0.1²)
    expected_helix_length = 10 * np.sqrt((2 * np.pi) ** 2 + 0.1**2)

    design1 = modeler.create_design("revolve_points_by_helix_distance_angle")
    dp1 = design1.add_design_point("point1", Point3D([1, 0, 0], UNITS.m))
    curves1 = modeler.geometry_commands.revolve_points_by_helix(
        dp1,
        axis,
        Distance(1, UNITS.m),
        Distance(0.1, UNITS.m),
        Angle(0, UNITS.deg),
        True,
        False,
    )
    assert len(curves1) == 1
    assert isinstance(curves1[0], DesignCurve)
    # Helix starts at the design point and rises one full height along Z
    assert curves1[0].length.value.m == pytest.approx(expected_helix_length, rel=1e-5)

    # --- Quantity types ---
    design2 = modeler.create_design("revolve_points_by_helix_quantity")
    dp2 = design2.add_design_point("point1", Point3D([1, 0, 0], UNITS.m))
    curves2 = modeler.geometry_commands.revolve_points_by_helix(
        dp2,
        axis,
        Quantity(1, UNITS.m),
        Quantity(0.1, UNITS.m),
        Quantity(0, UNITS.deg),
        True,
        False,
    )
    assert len(curves2) == 1
    assert isinstance(curves2[0], DesignCurve)
    assert curves2[0].length.value.m == pytest.approx(expected_helix_length, rel=1e-5)

    # --- Raw float (SI units: metres for length, radians for angle) ---
    design3 = modeler.create_design("revolve_points_by_helix_float")
    dp3 = design3.add_design_point("point1", Point3D([1, 0, 0], UNITS.m))
    curves3 = modeler.geometry_commands.revolve_points_by_helix(
        dp3,
        axis,
        1.0,
        0.1,
        0.0,
        True,
        False,
    )
    assert len(curves3) == 1
    assert isinstance(curves3[0], DesignCurve)
    assert curves3[0].length.value.m == pytest.approx(expected_helix_length, rel=1e-5)


def test_revolve_points_by_helix_multiple_points(modeler: Modeler):
    """Test revolving multiple design points by helix produces one curve per point."""
    from ansys.geometry.core.designer.designcurve import DesignCurve

    design = modeler.create_design("revolve_points_by_helix_multiple")
    axis = Line(Point3D([0, 0, 0]), UNITVECTOR3D_Z)

    dp1 = design.add_design_point("point1", Point3D([1, 0, 0], UNITS.m))
    dp2 = design.add_design_point("point2", Point3D([2, 0, 0], UNITS.m))

    curves = modeler.geometry_commands.revolve_points_by_helix(
        [dp1, dp2],
        axis,
        Distance(1, UNITS.m),
        Distance(0.1, UNITS.m),
        Angle(0, UNITS.deg),
        True,
        False,
    )
    assert len(curves) == 2
    assert all(isinstance(c, DesignCurve) for c in curves)


def test_revolve_points_by_helix_left_handed(modeler: Modeler):
    """Test that a left-handed helix (right_handed=False) is created successfully."""
    from ansys.geometry.core.designer.designcurve import DesignCurve

    design = modeler.create_design("revolve_points_by_helix_left_handed")
    axis = Line(Point3D([0, 0, 0]), UNITVECTOR3D_Z)
    dp = design.add_design_point("point1", Point3D([1, 0, 0], UNITS.m))

    curves = modeler.geometry_commands.revolve_points_by_helix(
        dp,
        axis,
        Distance(1, UNITS.m),
        Distance(0.1, UNITS.m),
        Angle(0, UNITS.deg),
        False,
        False,
    )
    assert len(curves) == 1
    assert isinstance(curves[0], DesignCurve)


def test_revolve_points_by_helix_pull_symmetric(modeler: Modeler):
    """Test that pull_symmetric=True produces a valid helix curve."""
    from ansys.geometry.core.designer.designcurve import DesignCurve

    design = modeler.create_design("revolve_points_by_helix_symmetric")
    axis = Line(Point3D([0, 0, 0]), UNITVECTOR3D_Z)
    dp = design.add_design_point("point1", Point3D([1, 0, 0], UNITS.m))

    curves = modeler.geometry_commands.revolve_points_by_helix(
        dp,
        axis,
        Distance(1, UNITS.m),
        Distance(0.1, UNITS.m),
        Angle(0, UNITS.deg),
        True,
        True,
    )
    assert len(curves) == 1
    assert isinstance(curves[0], DesignCurve)


def test_sweep_points_basic(modeler: Modeler):
    """Test sweeping a design point along an edge trajectory with all supported distance types.

    Creates a box to obtain a straight edge as the sweep trajectory, places a
    design point at one end of the edge, then sweeps using Distance, Quantity,
    and raw float (metres) to verify all input variants are accepted and produce
    a DesignCurve.
    """
    from ansys.geometry.core.designer.designcurve import DesignCurve

    # box(Point2D([0,0]), 2, 2) → bottom face edge from [-1,-1,0] to [1,-1,0]
    # sweeping 0.5m along that edge: start=[-1,-1,0], end=[-0.5,-1,0]

    # --- Distance type ---
    design1 = modeler.create_design("sweep_points_distance")
    box1 = design1.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)
    edge1 = box1.faces[0].edges[0]
    sx1, sy1, sz1 = edge1.start[0], edge1.start[1], edge1.start[2]
    dp1 = design1.add_design_point("point1", Point3D([sx1, sy1, sz1], UNITS.m))
    curves1 = modeler.geometry_commands.sweep_points(dp1, edge1, Distance(0.5, UNITS.m))
    assert len(curves1) == 1
    assert isinstance(curves1[0], DesignCurve)
    assert curves1[0].length.value.m == pytest.approx(0.5, rel=1e-5)

    # --- Quantity type ---
    design2 = modeler.create_design("sweep_points_quantity")
    box2 = design2.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)
    edge2 = box2.faces[0].edges[0]
    sx2, sy2, sz2 = edge2.start[0], edge2.start[1], edge2.start[2]
    dp2 = design2.add_design_point("point1", Point3D([sx2, sy2, sz2], UNITS.m))
    curves2 = modeler.geometry_commands.sweep_points(dp2, edge2, Quantity(0.5, UNITS.m))
    assert len(curves2) == 1
    assert isinstance(curves2[0], DesignCurve)
    assert curves2[0].length.value.m == pytest.approx(0.5, rel=1e-5)

    # --- Raw float (SI metres) ---
    design3 = modeler.create_design("sweep_points_float")
    box3 = design3.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)
    edge3 = box3.faces[0].edges[0]
    sx3, sy3, sz3 = edge3.start[0], edge3.start[1], edge3.start[2]
    dp3 = design3.add_design_point("point1", Point3D([sx3, sy3, sz3], UNITS.m))
    curves3 = modeler.geometry_commands.sweep_points(dp3, edge3, 0.5)
    assert len(curves3) == 1
    assert isinstance(curves3[0], DesignCurve)
    assert curves3[0].length.value.m == pytest.approx(0.5, rel=1e-5)


def test_sweep_points_multiple_points(modeler: Modeler):
    """Test sweeping multiple design points along an edge trajectory.

    Two points placed at the start and end of the same edge, swept 0.5 m along
    that edge.  The server treats all selection points as a single operation and
    returns exactly one curve.
    """
    from ansys.geometry.core.designer.designcurve import DesignCurve

    design = modeler.create_design("sweep_points_multiple")
    box = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)
    edge = box.faces[0].edges[0]

    esx, easy, esz = edge.start[0], edge.start[1], edge.start[2]
    eex, eey, eez = edge.end[0], edge.end[1], edge.end[2]
    dp1 = design.add_design_point("point1", Point3D([esx, easy, esz], UNITS.m))
    dp2 = design.add_design_point("point2", Point3D([eex, eey, eez], UNITS.m))

    curves = modeler.geometry_commands.sweep_points([dp1, dp2], edge, Distance(0.5, UNITS.m))
    assert len(curves) == 1
    assert isinstance(curves[0], DesignCurve)


def test_sweep_points_design_curve_trajectory(modeler: Modeler):
    """Test sweeping a design point along a DesignCurve trajectory.

    Uses revolve_points to first create a circular arc DesignCurve, then
    uses that curve as the trajectory for sweep_points.
    """
    from ansys.geometry.core.designer.designcurve import DesignCurve

    design = modeler.create_design("sweep_points_design_curve_traj")
    axis = Line(Point3D([0, 0, 0]), UNITVECTOR3D_Z)

    # Create a quarter-arc DesignCurve to act as the trajectory
    traj_dp = design.add_design_point("traj_point", Point3D([1, 0, 0], UNITS.m))
    traj_curves = modeler.geometry_commands.revolve_points(
        traj_dp, axis, Angle(np.pi / 2, UNITS.rad)
    )
    assert len(traj_curves) == 1, "Expected one trajectory curve from revolve_points"
    trajectory = traj_curves[0]

    # Now sweep a new design point along the arc trajectory
    # The point is at (1,0,0); sweeping 0.5m along arc of r=1 moves it by 0.5 rad:
    # end = (cos(0.5), sin(0.5), 0)
    sweep_dp = design.add_design_point("sweep_point", Point3D([1, 0, 0], UNITS.m))
    curves = modeler.geometry_commands.sweep_points(sweep_dp, trajectory, Distance(0.5, UNITS.m))
    assert len(curves) == 1
    assert isinstance(curves[0], DesignCurve)
    assert curves[0].length.value.m == pytest.approx(0.5, rel=1e-5)


def test_sweep_points_multiple_trajectories(modeler: Modeler):
    """Test sweeping a design point along multiple trajectory curves.

    Provides two edges as trajectories and verifies the operation succeeds.
    """
    from ansys.geometry.core.designer.designcurve import DesignCurve

    design = modeler.create_design("sweep_points_multi_traj")
    box = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)

    # Use two different edges from the same face as trajectories
    edge1 = box.faces[0].edges[0]
    edge2 = box.faces[0].edges[1]

    sx, sy, sz = edge1.start[0], edge1.start[1], edge1.start[2]
    dp = design.add_design_point("point1", Point3D([sx, sy, sz], UNITS.m))
    curves = modeler.geometry_commands.sweep_points(dp, [edge1, edge2], Distance(0.5, UNITS.m))
    assert len(curves) == 1
    assert isinstance(curves[0], DesignCurve)


def test_sweep_points_trimmed_curve_trajectories(modeler: Modeler):
    """Test sweeping a design point along TrimmedCurve trajectories.

    Covers three sub-cases:
      1. Scalar TrimmedCurve passed directly.
      2. TrimmedCurve wrapped in a list (list code path).
      3. Mixing TrimmedCurve with an Edge raises ValueError.

    TrimmedCurve trajectories require backend version 27R1 or later; sub-cases
    1 and 2 assert a ValueError with an appropriate message on older backends.
    """
    from ansys.geometry.core.designer.designcurve import DesignCurve
    from ansys.geometry.core.shapes.curves.trimmed_curve import TrimmedCurve
    from ansys.geometry.core.shapes.parameterization import Interval

    is_pre_271 = modeler._grpc_client.backend_version < (27, 1, 0)

    traj_line = Line(Point3D([0, 0, 0]), UnitVector3D([1, 0, 0]))
    tc = TrimmedCurve(
        geometry=traj_line,
        start=Point3D([0, 0, 0]),
        end=Point3D([1, 0, 0]),
        interval=Interval(0, 1),
        length=Quantity(1, UNITS.m),
    )

    # --- scalar TrimmedCurve ---
    design1 = modeler.create_design("sweep_points_tc_scalar")
    dp1 = design1.add_design_point("sweep_pt", Point3D([0, 0, 0], UNITS.m))
    if is_pre_271 or modeler._grpc_client.services.version == GeometryApiProtos.V0:
        with pytest.raises(ValueError, match="not supported when using a backend"):
            modeler.geometry_commands.sweep_points(dp1, tc, Distance(0.5, UNITS.m))
    else:
        curves1 = modeler.geometry_commands.sweep_points(dp1, tc, Distance(0.5, UNITS.m))
        assert len(curves1) == 1
        assert isinstance(curves1[0], DesignCurve)
        assert curves1[0].length.value.m == pytest.approx(0.5, rel=1e-5)
        assert np.allclose(curves1[0].start, Point3D([0, 0, 0]), atol=1e-6)
        assert np.allclose(curves1[0].end, Point3D([0.5, 0, 0]), atol=1e-6)

    # --- list[TrimmedCurve] (same geometry, exercises the list input path) ---
    design2 = modeler.create_design("sweep_points_tc_list")
    dp2 = design2.add_design_point("sweep_pt", Point3D([0, 0, 0], UNITS.m))
    if is_pre_271 or modeler._grpc_client.services.version == GeometryApiProtos.V0:
        with pytest.raises(ValueError, match="not supported when using a backend"):
            modeler.geometry_commands.sweep_points(dp2, [tc], Distance(0.5, UNITS.m))
    else:
        curves2 = modeler.geometry_commands.sweep_points(dp2, [tc], Distance(0.5, UNITS.m))
        assert len(curves2) == 1
        assert isinstance(curves2[0], DesignCurve)
        assert curves2[0].length.value.m == pytest.approx(0.5, rel=1e-5)
        assert np.allclose(curves2[0].start, Point3D([0, 0, 0]), atol=1e-6)
        assert np.allclose(curves2[0].end, Point3D([0.5, 0, 0]), atol=1e-6)

    # --- mixed TrimmedCurve + Edge raises ValueError (always) ---
    design3 = modeler.create_design("sweep_points_tc_mixed_error")
    box = design3.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 2)
    edge = box.faces[0].edges[0]
    sx, sy, sz = edge.start[0], edge.start[1], edge.start[2]
    dp3 = design3.add_design_point("sweep_pt", Point3D([sx, sy, sz], UNITS.m))
    with pytest.raises(ValueError, match="cannot mix TrimmedCurve"):
        modeler.geometry_commands.sweep_points(dp3, [edge, tc], Distance(0.5, UNITS.m))


def test_split_edge_by_proportion(modeler: Modeler):
    """Test splitting edges by proportion, including error cases."""
    design = modeler.create_design("split_edge_proportion")
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    edge = body.edges[0]

    # Error: proportions not provided
    with pytest.raises(
        ValueError, match="Proportion must be provided when splitting by proportions."
    ):
        modeler.geometry_commands.split_edge(edge, SplitEdgeType.BY_PROPORTION)

    # Error: proportion value out of range (boundary values are excluded)
    with pytest.raises(ValueError, match="Proportion should be between 0 and 1."):
        modeler.geometry_commands.split_edge(edge, SplitEdgeType.BY_PROPORTION, proportion=0.0)
    with pytest.raises(ValueError, match="Proportion should be between 0 and 1."):
        modeler.geometry_commands.split_edge(edge, SplitEdgeType.BY_PROPORTION, proportion=1.0)

    # Split a single edge at its midpoint
    assert len(body.edges) == 12
    success = modeler.geometry_commands.split_edge(
        edge, SplitEdgeType.BY_PROPORTION, proportion=0.5
    )
    assert success
    assert body.edges[11].length.m == body.edges[12].length.m == pytest.approx(0.5, rel=1e-6)
    assert len(body.edges) == 13

    # Split a single edge 25/75
    success = modeler.geometry_commands.split_edge(
        body.edges[1], SplitEdgeType.BY_PROPORTION, proportion=0.25
    )
    assert success
    assert body.edges[12].length.m == pytest.approx(0.75, rel=1e-6)
    assert body.edges[13].length.m == pytest.approx(0.25, rel=1e-6)
    assert len(body.edges) == 14


def test_split_edge_by_point(modeler: Modeler):
    """Test splitting edges by point, including error cases."""
    design = modeler.create_design("split_edge_point")
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    edge = body.edges[0]

    # Error: points not provided
    with pytest.raises(ValueError, match="Point must be provided when splitting by points."):
        modeler.geometry_commands.split_edge(edge, SplitEdgeType.BY_POINT)

    # Compute the geometric midpoint of the edge from its start and end vertices
    midpoint = Point3D(
        [
            (edge.start.x.m + edge.end.x.m) / 2,
            (edge.start.y.m + edge.end.y.m) / 2,
            (edge.start.z.m + edge.end.z.m) / 2,
        ]
    )

    assert len(body.edges) == 12
    success = modeler.geometry_commands.split_edge(edge, SplitEdgeType.BY_POINT, point=midpoint)
    assert success
    assert body.edges[11].length.m == body.edges[12].length.m == pytest.approx(0.5, rel=1e-6)
    assert len(body.edges) == 13


def test_split_edge_by_length(modeler: Modeler):
    """Test splitting edges by length, including error cases and reference direction."""
    design = modeler.create_design("split_edge_length")
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    edge = body.edges[0]

    # Error: lengths not provided
    with pytest.raises(ValueError, match="Length must be provided when splitting by lengths."):
        modeler.geometry_commands.split_edge(edge, SplitEdgeType.BY_LENGTH)

    # Split at 0.25 m measured from the start of the edge
    assert len(body.edges) == 12
    success = modeler.geometry_commands.split_edge(
        edge,
        SplitEdgeType.BY_LENGTH,
        length=Distance(0.25),
        reference=SplitEdgeReference.START,
    )
    assert success
    assert body.edges[11].length.m == pytest.approx(0.75, rel=1e-6)
    assert body.edges[12].length.m == pytest.approx(0.25, rel=1e-6)
    assert len(body.edges) == 13

    # Split at 0.25 m measured from the end of the edge (equivalent to 0.75 m from start)
    design2 = modeler.create_design("split_edge_length_end")
    body2 = design2.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    success = modeler.geometry_commands.split_edge(
        body2.edges[0],
        SplitEdgeType.BY_LENGTH,
        length=Distance(0.25),
        reference=SplitEdgeReference.END,
    )
    assert success
    assert body2.edges[11].length.m == pytest.approx(0.25, rel=1e-6)
    assert body2.edges[12].length.m == pytest.approx(0.75, rel=1e-6)
    assert len(body2.edges) == 13


def test_split_face_errors(modeler: Modeler):
    """Test that split_face raises ValueError for missing required arguments."""
    design = modeler.create_design("split_face_errors")
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    face = body.faces[0]

    # BY_PARAMETER requires both split_parameter and parameter_type
    with pytest.raises(
        ValueError,
        match="Split parameter must be provided when splitting by parameter.",
    ):
        modeler.geometry_commands.split_face(face, SplitFaceType.BY_PARAMETER)

    with pytest.raises(
        ValueError,
        match="Split parameter must be provided when splitting by parameter.",
    ):
        modeler.geometry_commands.split_face(
            face,
            SplitFaceType.BY_PARAMETER,
            parameter_type=SplitFaceParameterType.UV,
        )

    # BY_TWO_POINTS requires both split_start and split_end
    with pytest.raises(
        ValueError, match="Split start and end must be provided when splitting by point."
    ):
        modeler.geometry_commands.split_face(
            face, SplitFaceType.BY_TWO_POINTS, split_start=Point3D([-0.5, 0, 1])
        )

    with pytest.raises(
        ValueError, match="Split start and end must be provided when splitting by point."
    ):
        modeler.geometry_commands.split_face(
            face, SplitFaceType.BY_TWO_POINTS, split_end=Point3D([0.5, 0, 1])
        )

    # BY_CURVES requires split_curves
    with pytest.raises(ValueError, match="Split curves must be provided when splitting by curve."):
        modeler.geometry_commands.split_face(face, SplitFaceType.BY_CURVES)

    # BY_CUTTER requires face_cutter
    with pytest.raises(ValueError, match="Face cutter must be provided when splitting by cutter."):
        modeler.geometry_commands.split_face(face, SplitFaceType.BY_CUTTER)


def test_split_face_by_two_points(modeler: Modeler):
    """Test splitting a face into two halves using two points."""
    design = modeler.create_design("split_face_two_points")

    # Box from (-0.5, -0.5, 0) to (0.5, 0.5, 1)
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert len(body.faces) == 6

    # Find the top face: normal points in +Z
    top_face = next(f for f in body.faces if np.allclose(f.normal(0, 0), UNITVECTOR3D_Z))

    # Split from the midpoint of the left edge to the midpoint of the right edge
    success = modeler.geometry_commands.split_face(
        top_face,
        SplitFaceType.BY_TWO_POINTS,
        split_start=Point3D([-0.5, 0, 1]),
        split_end=Point3D([0.5, 0, 1]),
    )
    assert success
    assert body.faces[5].area.m == body.faces[6].area.m == 0.5
    assert len(body.faces) == 7


def test_split_face_by_parameter(modeler: Modeler):
    """Test splitting a face at its UV midpoint using BY_PARAMETER."""
    skip_if_linux(
        modeler,
        test_split_face_by_parameter.__name__,
        "Causes service to crash on Linux",
    )

    design = modeler.create_design("split_face_parameter")
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert len(body.faces) == 6

    # Find the top face: normal points in +Z
    top_face = next(f for f in body.faces if np.allclose(f.normal(0, 0), UNITVECTOR3D_Z))

    # Split at the centre of the top face along the U direction
    success = modeler.geometry_commands.split_face(
        top_face,
        SplitFaceType.BY_PARAMETER,
        split_parameter=Point3D([0, 0, 1]),
        parameter_type=SplitFaceParameterType.UV,
    )

    assert success
    assert (
        body.faces[5].area.m
        == body.faces[6].area.m
        == body.faces[7].area.m
        == body.faces[8].area.m
        == 0.25
    )
    assert len(body.faces) == 9


def test_split_face_by_cutter(modeler: Modeler):
    """Test splitting a face using another face as a cutter."""
    design = modeler.create_design("split_face_cutter")

    # Main body: 2x2x1 box from (-1,-1,0) to (1,1,1)
    body = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 1)
    assert len(body.faces) == 6

    # Find the top face: normal points in +Z
    top_face = next(f for f in body.faces if np.allclose(f.normal(0, 0), UNITVECTOR3D_Z))

    # Cutter: a very thin wall (0.001 x 2) extruded 3 m in Z, centred at x=0
    # Its large YZ-plane faces (area ≈ 2*3 = 6 m²) will cross the top face at x ≈ 0
    cutter_body = design.extrude_sketch("wall", Sketch().box(Point2D([0, 0]), 0.001, 2), 3)
    # Pick the large face (normal ≈ ±X, area ≫ thin-edge faces)
    cutter_face = next(f for f in cutter_body.faces if f.area.m > 4.0)

    success = modeler.geometry_commands.split_face(
        top_face,
        SplitFaceType.BY_CUTTER,
        face_cutter=cutter_face,
    )
    assert success
    assert body.faces[5].area.m == pytest.approx(1.999, rel=1e-6)
    assert body.faces[6].area.m == pytest.approx(2.001, rel=1e-6)
    assert len(body.faces) == 7


def test_project_to_solid_face_onto_face(modeler: Modeler):
    """Test projecting a surface face onto a target face imprints new edges."""
    design = modeler.create_design("project_to_solid_face")

    # Target: 2x2x1 box
    target = design.extrude_sketch("target", Sketch().box(Point2D([0, 0]), 2, 2), 1)
    assert len(target.faces) == 6

    # Source: small 1x1 surface 5 m above the target
    source = design.create_surface(
        "source",
        Sketch(Plane(Point3D([0, 0, 5]))).box(Point2D([0, 0]), 1, 1),
    )
    assert source.is_surface

    top_target = next(f for f in target.faces if np.allclose(f.normal(0, 0), UNITVECTOR3D_Z))

    success = modeler.geometry_commands.project_to_solid(source.faces[0], top_target)
    assert success
    # The 1x1 imprint splits the 2x2 top face into two pieces: 5 sides + 2 top = 7
    assert len(target.faces) == 7
    top_faces = sorted(
        [f for f in target.faces if np.allclose(f.normal(0, 0), UNITVECTOR3D_Z)],
        key=lambda f: f.area.m,
    )
    assert len(top_faces) == 2
    assert top_faces[0].area.m == pytest.approx(1.0, rel=1e-6)  # 1x1 imprint
    assert top_faces[1].area.m == pytest.approx(3.0, rel=1e-6)  # 2x2 - 1x1 remainder


def test_project_to_solid_edge_onto_face(modeler: Modeler):
    """Test projecting an edge spanning the full width of a target face splits it."""
    design = modeler.create_design("project_to_solid_edge")

    # Target: 2x2x0.01 slab
    target = design.extrude_sketch("target", Sketch().box(Point2D([0, 0]), 2, 2), 0.01)
    assert len(target.faces) == 6
    top_target = next(f for f in target.faces if np.allclose(f.normal(0, 0), UNITVECTOR3D_Z))

    # Source: 2x0.1 box suspended above – its 2 m-long bottom edge spans the full
    # width of the target top face, so the projection cleanly splits it in two.
    source = design.extrude_sketch("source", Sketch().box(Point2D([0, 0]), 2, 0.1), 5)
    bottom_face = next(f for f in source.faces if np.allclose(f.normal(0, 0), -UNITVECTOR3D_Z))
    spanning_edge = next(e for e in bottom_face.edges if abs(e.length.m - 2.0) < 0.01)

    success = modeler.geometry_commands.project_to_solid(spanning_edge, top_target)
    assert success
    # The 2 m edge splits the 2x2 top face: 5 sides + 2 top pieces = 7
    assert len(target.faces) == 7
    top_faces = sorted(
        [f for f in target.faces if np.allclose(f.normal(0, 0), UNITVECTOR3D_Z)],
        key=lambda f: f.area.m,
    )
    assert len(top_faces) == 2
    assert top_faces[0].area.m == pytest.approx(1.9, rel=1e-6)  # 2x0.95 (edge at y=+0.05)
    assert top_faces[1].area.m == pytest.approx(2.1, rel=1e-6)  # 2x1.05


def test_project_to_solid_multiple_sources(modeler: Modeler):
    """Test projecting a list of faces onto a list of target faces."""
    design = modeler.create_design("project_to_solid_multi")

    # Target: 4x4x0.01 slab
    target = design.extrude_sketch("target", Sketch().box(Point2D([0, 0]), 4, 4), 0.01)
    top_target = next(f for f in target.faces if np.allclose(f.normal(0, 0), UNITVECTOR3D_Z))

    # Two small surface bodies at different positions above the slab
    src_a = design.create_surface(
        "src_a",
        Sketch(Plane(Point3D([-1, 0, 1]))).box(Point2D([0, 0]), 0.5, 0.5),
    )
    src_b = design.create_surface(
        "src_b",
        Sketch(Plane(Point3D([1, 0, 1]))).box(Point2D([0, 0]), 0.5, 0.5),
    )

    success = modeler.geometry_commands.project_to_solid(
        [src_a.faces[0], src_b.faces[0]], top_target
    )
    assert success
    # Two 0.5x0.5 imprints split the 4x4 top face into 3 pieces: 5 sides + 3 top = 8
    assert len(target.faces) == 8
    top_faces = sorted(
        [f for f in target.faces if np.allclose(f.normal(0, 0), UNITVECTOR3D_Z)],
        key=lambda f: f.area.m,
    )
    assert len(top_faces) == 3
    assert top_faces[0].area.m == pytest.approx(0.25, rel=1e-6)  # first 0.5x0.5 imprint
    assert top_faces[1].area.m == pytest.approx(0.25, rel=1e-6)  # second 0.5x0.5 imprint
    assert top_faces[2].area.m == pytest.approx(15.5, rel=1e-6)  # 4x4 - 2*(0.5x0.5) remainder


def test_sweep_edges_basic(modeler: Modeler):
    """Test sweeping a single edge along an edge trajectory with all distance types.

    Creates a box body (for the trajectory) and a separate 1x1 surface body
    positioned away from the box. Picks one edge from the surface and uses a
    vertical edge from the box as the trajectory. Exercises Distance, Quantity,
    raw float, and no-distance inputs in a single test.
    """

    def _vert_edge(box):
        """Return one vertical (constant-x, constant-y) edge of an extruded box."""
        return next(e for e in box.edges if e.start.x == e.end.x and e.start.y == e.end.y)

    # --- Distance type ---
    design1 = modeler.create_design("sweep_edges_distance")
    box1 = design1.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 1.0)
    surf1 = design1.create_surface("surf", Sketch().box(Point2D([-3, 0]), 1, 1))
    edge1 = surf1.edges[0]
    trajectory1 = _vert_edge(box1)

    bodies1 = modeler.geometry_commands.sweep_edges(edge1, trajectory1, Distance(0.5, UNITS.m))
    assert len(design1.get_all_bodies()) == 2
    assert len(bodies1) == 1
    assert bodies1[0].is_surface
    assert len(bodies1[0].faces) == 2
    areas1 = sorted(f.area.m for f in bodies1[0].faces)
    assert areas1 == pytest.approx([0.5, 1.0], rel=1e-4)

    # --- Quantity type ---
    design2 = modeler.create_design("sweep_edges_quantity")
    box2 = design2.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 1.0)
    surf2 = design2.create_surface("surf", Sketch().box(Point2D([-3, 0]), 1, 1))
    edge2 = surf2.edges[0]
    trajectory2 = _vert_edge(box2)

    bodies2 = modeler.geometry_commands.sweep_edges(edge2, trajectory2, Quantity(0.5, UNITS.m))
    assert len(bodies2) == 1
    assert bodies2[0].is_surface
    assert len(bodies2[0].faces) == 2
    areas2 = sorted(f.area.m for f in bodies2[0].faces)
    assert areas2 == pytest.approx([0.5, 1.0], rel=1e-4)

    # --- Raw float (SI metres) ---
    design3 = modeler.create_design("sweep_edges_float")
    box3 = design3.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 1.0)
    surf3 = design3.create_surface("surf", Sketch().box(Point2D([-3, 0]), 1, 1))
    edge3 = surf3.edges[0]
    trajectory3 = _vert_edge(box3)

    bodies3 = modeler.geometry_commands.sweep_edges(edge3, trajectory3, 0.5)
    assert len(bodies3) == 1
    assert bodies3[0].is_surface
    assert len(bodies3[0].faces) == 2
    areas3 = sorted(f.area.m for f in bodies3[0].faces)
    assert areas3 == pytest.approx([0.5, 1.0], rel=1e-4)

    # --- No distance (full trajectory length = 1 m) ---
    design4 = modeler.create_design("sweep_edges_no_distance")
    box4 = design4.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 1.0)
    surf4 = design4.create_surface("surf", Sketch().box(Point2D([-3, 0]), 1, 1))
    edge4 = surf4.edges[0]
    trajectory4 = _vert_edge(box4)

    bodies4 = modeler.geometry_commands.sweep_edges(edge4, trajectory4)
    assert len(bodies4) == 1
    assert bodies4[0].is_surface
    assert len(bodies4[0].faces) == 2
    areas4 = sorted(f.area.m for f in bodies4[0].faces)
    assert areas4 == pytest.approx([1.0, 1.0], rel=1e-4)


def test_sweep_edges_multiple_edges(modeler: Modeler):
    """Test sweeping multiple edges along a trajectory.

    Creates a box body (for the trajectory) and two separate 1x1 surface bodies
    positioned away from the box. Sweeps one edge from each surface along a
    vertical edge of the box. Expects exactly two result bodies, each with two
    faces: the original 1 m² flat face and the 0.5 m² swept extension.
    """
    design = modeler.create_design("sweep_edges_multi")
    box = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 1.0)
    surf_a = design.create_surface("surf_a", Sketch().box(Point2D([-3, 0]), 1, 1))
    surf_b = design.create_surface("surf_b", Sketch().box(Point2D([-6, 0]), 1, 1))
    edges = [surf_a.edges[0], surf_b.edges[0]]
    trajectory = next(e for e in box.edges if e.start.x == e.end.x and e.start.y == e.end.y)

    bodies = modeler.geometry_commands.sweep_edges(edges, trajectory, Distance(0.5, UNITS.m))
    assert len(bodies) == 2
    for body in bodies:
        assert body.is_surface
        assert len(body.faces) == 2
        areas = sorted(f.area.m for f in body.faces)
        assert areas == pytest.approx([0.5, 1.0], rel=1e-4)


def test_sweep_edges_design_curve_trajectory(modeler: Modeler):
    """Test sweeping an edge along a DesignCurve trajectory.

    Uses revolve_points to create a quarter-arc DesignCurve (radius = 1 m).
    A 0.5 x 0.5 m surface body is created near the arc start point; its top
    edge (edge[3], length = 0.5 m) is swept along the full arc. The swept
    result is a single curved-surface body with one face whose area equals
    the integral of edge-length over the arc (≈ 0.9148 m²).
    """
    from ansys.geometry.core.designer.designcurve import DesignCurve

    design = modeler.create_design("sweep_edges_dc_traj")
    axis = Line(Point3D([0, 0, 0]), UNITVECTOR3D_Z)

    # Create a quarter-arc DesignCurve to act as trajectory
    traj_dp = design.add_design_point("traj_point", Point3D([1, 0, 0], UNITS.m))
    traj_curves = modeler.geometry_commands.revolve_points(
        traj_dp, axis, Angle(np.pi / 2, UNITS.rad)
    )
    assert len(traj_curves) == 1
    trajectory = traj_curves[0]
    assert isinstance(trajectory, DesignCurve)

    # Surface body near the arc start; edge[3] is the 0.5 m top edge at y = 0.25
    surface = design.create_surface("surf", Sketch().box(Point2D([1, 0]), 0.5, 0.5))
    edge = (
        surface.edges[2] if modeler._grpc_client.backend_version > (27, 1, 0) else surface.edges[3]
    )
    assert edge.length.m == pytest.approx(0.5, rel=1e-4)

    bodies = modeler.geometry_commands.sweep_edges(
        edge,
        trajectory,
        trajectory.length,
    )
    assert len(bodies) == 1
    assert bodies[0].is_surface
    assert len(bodies[0].faces) == 1
    assert bodies[0].faces[0].area.m == pytest.approx(0.9148, rel=1e-3)


def test_sweep_edges_multiple_trajectories(modeler: Modeler):
    """Test sweeping an edge along multiple trajectory edges.

    Creates a box body (for the trajectories) and a separate 1x1 surface body.
    Provides two vertical box edges as trajectories and verifies the operation
    produces exactly one result body with two faces: the original 1 m² flat face
    and the 0.5 m² swept extension.
    """
    design = modeler.create_design("sweep_edges_multi_traj")
    box = design.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 1.0)
    surf = design.create_surface("surf", Sketch().box(Point2D([-3, 0]), 1, 1))
    edge = surf.edges[0]
    vert_edges = [e for e in box.edges if e.start.x == e.end.x and e.start.y == e.end.y]
    trajectories = vert_edges[:2]

    bodies = modeler.geometry_commands.sweep_edges(edge, trajectories, Distance(0.5, UNITS.m))
    assert len(bodies) == 1
    assert bodies[0].is_surface
    assert len(bodies[0].faces) == 2
    areas = sorted(f.area.m for f in bodies[0].faces)
    assert areas == pytest.approx([0.5, 1.0], rel=1e-4)


def test_sweep_faces_basic(modeler: Modeler):
    """Test sweeping a single face along an edge trajectory with all distance input types.

    Creates a box body for the trajectory and a separate surface body positioned to the
    left of the box. Sweeps the surface's face along an edge of the box. Exercises
    Distance, Quantity, raw float, and no-distance inputs in a single test.
    """
    # --- Distance type ---
    design1 = modeler.create_design("sweep_faces_distance")
    box1 = design1.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 1.0)
    surf1 = design1.create_surface("surf", Sketch().box(Point2D([-3, 0]), 1, 1))
    face1 = surf1.faces[0]
    trajectory1 = next(e for e in box1.edges if e.start.x == e.end.x and e.start.y == e.end.y)
    bodies1 = modeler.geometry_commands.sweep_faces(face1, trajectory1, Distance(0.5, UNITS.m))
    assert len(bodies1) == 1

    # --- Quantity type ---
    design2 = modeler.create_design("sweep_faces_quantity")
    box2 = design2.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 1.0)
    surf2 = design2.create_surface("surf", Sketch().box(Point2D([-3, 0]), 1, 1))
    face2 = surf2.faces[0]
    trajectory2 = next(e for e in box2.edges if e.start.x == e.end.x and e.start.y == e.end.y)
    bodies2 = modeler.geometry_commands.sweep_faces(face2, trajectory2, Quantity(0.5, UNITS.m))
    assert len(bodies2) == 1

    # --- Raw float (SI metres) ---
    design3 = modeler.create_design("sweep_faces_float")
    box3 = design3.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 1.0)
    surf3 = design3.create_surface("surf", Sketch().box(Point2D([-3, 0]), 1, 1))
    face3 = surf3.faces[0]
    trajectory3 = next(e for e in box3.edges if e.start.x == e.end.x and e.start.y == e.end.y)
    bodies3 = modeler.geometry_commands.sweep_faces(face3, trajectory3, 0.5)
    assert len(bodies3) == 1

    # --- No distance (full trajectory length) ---
    design4 = modeler.create_design("sweep_faces_no_distance")
    box4 = design4.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 1.0)
    surf4 = design4.create_surface("surf", Sketch().box(Point2D([-3, 0]), 1, 1))
    face4 = surf4.faces[0]
    trajectory4 = next(e for e in box4.edges if e.start.x == e.end.x and e.start.y == e.end.y)
    bodies4 = modeler.geometry_commands.sweep_faces(face4, trajectory4)
    assert len(bodies4) == 1


def test_sweep_faces_multiple_faces(modeler: Modeler):
    """Test sweeping multiple faces along a trajectory edge.

    Creates a box body for the trajectory and a separate smaller box to the left as
    the face source. Sweeps two faces from the face-source box along an edge of the
    trajectory box.
    """
    design = modeler.create_design("sweep_faces_multi")
    traj_box = design.extrude_sketch("traj_box", Sketch().box(Point2D([0, 0]), 2, 2), 1.0)
    face1 = design.create_surface("face1", Sketch().box(Point2D([-4, 0]), 1, 1)).faces[0]
    face2 = design.create_surface("face1", Sketch().box(Point2D([-8, 0]), 1, 1)).faces[0]
    faces = [face1, face2]
    trajectory = next(e for e in traj_box.edges if e.start.x == e.end.x and e.start.y == e.end.y)

    bodies = modeler.geometry_commands.sweep_faces(faces, trajectory, Distance(0.5, UNITS.m))
    assert len(bodies) == 2


def test_sweep_faces_design_curve_trajectory(modeler: Modeler):
    """Test sweeping a face along a DesignCurve trajectory.

    Revolves a design point to create a circular arc DesignCurve, then sweeps a face
    from a separate surface body (positioned away from the arc) along that curve.
    """
    from ansys.geometry.core.designer.designcurve import DesignCurve

    design = modeler.create_design("sweep_faces_dc_traj")
    axis = Line(Point3D([0, 0, 0]), UNITVECTOR3D_Y)

    # Create a quarter-arc DesignCurve at radius 3 to act as trajectory
    traj_dp = design.add_design_point("traj_point", Point3D([3, 0, 0], UNITS.m))
    traj_curves = modeler.geometry_commands.revolve_points(
        traj_dp, axis, Angle(np.pi / 2, UNITS.rad)
    )
    assert len(traj_curves) == 1
    trajectory = traj_curves[0]
    assert isinstance(trajectory, DesignCurve)

    # Create a surface body to the left of the arc as the face source
    surf = design.create_surface("surf", Sketch().box(Point2D([-1, 0]), 0.5, 0.5))
    face = surf.faces[0]

    bodies = modeler.geometry_commands.sweep_faces(face, trajectory, Distance(0.5, UNITS.m))
    assert len(bodies) == 1


def test_fill_edge_loops(modeler: Modeler):
    """Test fill_edge_loops with the inner boundary loop of a box face with a cylindrical hole.

    Creates a 2x2x1 box, subtracts a cylinder (radius=0.5) to produce a through-hole,
    then passes the inner loop of the top face to fill_edge_loops. Also exercises the
    list[FaceLoop] input path using the same inner loop.
    """
    from ansys.geometry.core.designer.face import FaceLoopType

    # --- single FaceLoop input ---
    design1 = modeler.create_design("fill_edge_loops_single")
    box1 = design1.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 1)
    hole1 = design1.extrude_sketch("hole", Sketch().circle(Point2D([0, 0]), 0.5), 1)
    box1.subtract(hole1)

    # Top face (z=1 normal) has one outer loop and one inner loop (the hole boundary)
    top_face1 = next(f for f in box1.faces if np.allclose(f.normal(0, 0), UNITVECTOR3D_Z))
    loops1 = top_face1.loops
    inner_loops1 = [lp for lp in loops1 if lp.type == FaceLoopType.INNER_LOOP]
    assert len(inner_loops1) == 1
    inner_loop1 = inner_loops1[0]

    n_bodies_before = len(design1.bodies)
    new_bodies = modeler.geometry_commands.fill_edge_loops(inner_loop1)

    # The fill should succeed and return a list
    assert isinstance(new_bodies, list)
    # A circular cap (pi * 0.5^2 ≈ 0.7854 m²) is created as a new surface body
    assert len(new_bodies) == 1
    assert new_bodies[0].is_surface
    assert new_bodies[0].faces[0].area.m == pytest.approx(np.pi * 0.5**2, rel=1e-5)
    assert len(design1.bodies) == n_bodies_before + 1

    # --- list[FaceLoop] input ---
    design2 = modeler.create_design("fill_edge_loops_list")
    box2 = design2.extrude_sketch("box", Sketch().box(Point2D([0, 0]), 2, 2), 1)
    hole2 = design2.extrude_sketch("hole", Sketch().circle(Point2D([0, 0]), 0.5), 1)
    box2.subtract(hole2)

    top_face2 = next(f for f in box2.faces if np.allclose(f.normal(0, 0), UNITVECTOR3D_Z))
    inner_loops2 = [lp for lp in top_face2.loops if lp.type == FaceLoopType.INNER_LOOP]
    assert len(inner_loops2) == 1

    new_bodies2 = modeler.geometry_commands.fill_edge_loops([inner_loops2[0]])
    assert isinstance(new_bodies2, list)
    assert len(new_bodies2) == 1
    assert new_bodies2[0].is_surface
    assert new_bodies2[0].faces[0].area.m == pytest.approx(np.pi * 0.5**2, rel=1e-5)


def test_fill_faces(modeler: Modeler):
    """Test the fill_faces command by creating a box with a hole and attempting to fill the hole."""
    design = modeler.create_design("Fill Holes")
    box = design.extrude_sketch("Box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    assert len(box.faces) == 6

    hole = design.extrude_sketch("hole", Sketch().circle(Point2D([0, 0]), 0.25), 1)
    box.subtract(hole)

    # Test filling a single face
    assert len(box.faces) == 7
    modeler.geometry_commands.fill(box.faces[-1])
    assert len(box.faces) == 6

    hole2 = design.extrude_sketch("hole", Sketch().circle(Point2D([-0.25, -0.25]), 0.125), 1)
    hole3 = design.extrude_sketch("hole", Sketch().circle(Point2D([0.25, 0.25]), 0.125), 1)
    box.subtract(hole2)
    box.subtract(hole3)

    # Test filling multiple faces
    assert len(box.faces) == 8
    modeler.geometry_commands.fill([box.faces[-2], box.faces[-1]])
    assert len(box.faces) == 6


def test_commands_return_empty_list_on_server_failure(modeler: Modeler):
    """Test commands that return no bodies or curves when the server cannot perform them."""
    design = modeler.create_design("ServerFailures")
    box = design.extrude_sketch("Box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    surface = design.create_surface("Circle", Sketch().circle(Point2D([20, 20]), 1))
    point = design.add_design_point("Point", Point3D([3, 0, 0], UNITS.m))
    axis = Line(Point3D([0, 0, 0]), UNITVECTOR3D_Z)
    commands = modeler.geometry_commands

    # Failures the server reports for these inputs
    assert (
        commands.extrude_edges_up_to(
            box.edges[0], box.faces[0], Point3D([0, 0, 0]), UnitVector3D([1, 0, 0])
        )
        == []
    )
    assert (
        commands.revolve_faces_by_helix(
            surface.faces[0], axis, UnitVector3D([1, 0, 0]), 0, 0, 0, True, True
        )
        == []
    )
    assert commands.revolve_points_by_helix(point, axis, 0, 0, 0, True, True) == []


def test_commands_return_empty_list_on_stubbed_server_failure(modeler: Modeler):
    """Test commands that cannot be made to fail on a real server, stubbing its response."""
    design = modeler.create_design("StubbedServerFailures")
    box = design.extrude_sketch("Box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    point = design.add_design_point("Point", Point3D([3, 0, 0], UNITS.m))
    commands = modeler.geometry_commands
    services = modeler.client.services
    failure = {"success": False}

    with (
        patch.object(services.edges, "fill_edge_loops", return_value=failure),
        patch.object(services.edges, "sweep_edges", return_value=failure),
        patch.object(services.faces, "sweep_faces", return_value=failure),
        patch.object(services.model_tools, "detach_faces", return_value=failure),
        patch.object(services.points, "revolve_points", return_value=failure),
        patch.object(services.points, "sweep_points", return_value=failure),
    ):
        assert commands.fill_edge_loops(box.faces[0].loops[0]) == []
        assert commands.sweep_edges(box.edges[0], box.edges[1]) == []
        assert commands.sweep_faces(box.faces[0], box.edges[1]) == []
        assert commands.detach_faces(box.faces[0]) == []
        assert commands.revolve_points(point, Line(Point3D([0, 0, 0]), UNITVECTOR3D_Z), 1) == []
        assert commands.sweep_points(point, box.edges[0], 1) == []

    assert len(design.bodies) == 1


def test_revolve_faces_with_circular_edge_axis_raises(modeler: Modeler):
    """Test that only straight edges can be used as the axis to revolve faces."""
    design = modeler.create_design("RevolveFacesCircularAxis")
    cylinder = design.extrude_sketch("Cylinder", Sketch().circle(Point2D([0, 0]), 1), 1)
    surface = design.create_surface("Square", Sketch().box(Point2D([5, 0]), 1, 1))

    with pytest.raises(ValueError, match="Only edges that are lines"):
        modeler.geometry_commands.revolve_faces(surface.faces[0], cylinder.edges[0], np.pi / 2)


def test_commands_requirements_on_older_backends(modeler: Modeler):
    """Test the validation errors raised when the backend is too old for an option."""
    from ansys.geometry.core.shapes.curves.trimmed_curve import TrimmedCurve
    from ansys.geometry.core.shapes.parameterization import Interval

    design = modeler.create_design("OlderBackendRequirements")
    box = design.extrude_sketch("Box", Sketch().box(Point2D([0, 0]), 1, 1), 1)
    point = design.add_design_point("Point", Point3D([0, 0, 0], UNITS.m))
    trimmed_curve = TrimmedCurve(
        geometry=Line(Point3D([0, 0, 0]), UnitVector3D([1, 0, 0])),
        start=Point3D([0, 0, 0]),
        end=Point3D([1, 0, 0]),
        interval=Interval(0, 1),
        length=Quantity(1, UNITS.m),
    )
    commands = modeler.geometry_commands

    with patch.object(modeler.client, "_backend_version", (25, 2, 0)):
        with pytest.raises(ValueError, match="Using a Line as the circular axis"):
            commands.create_circular_pattern(
                box.faces[0], Line(Point3D([0, 0, 0]), UNITVECTOR3D_Z), 3, np.pi
            )

    with patch.object(modeler.client, "_backend_version", (27, 0, 0)):
        with pytest.raises(ValueError, match="requires v1 and Ansys release 27R1"):
            commands.move_translate(box, UNITVECTOR3D_Y, 1)

        with pytest.raises(ValueError, match="TrimmedCurve trajectories are not supported"):
            commands.sweep_points(point, trimmed_curve, 1)


def test_detach_faces_with_tracker(modeler: Modeler):
    """Test detaching faces when the design is updated from the tracker."""
    design = modeler.create_design("DetachFacesWithTracker")
    box = design.extrude_sketch("Box", Sketch().box(Point2D([0, 0]), 1, 1), 1)

    with patch.object(pyansys_geo, "USE_TRACKER_TO_UPDATE_DESIGN", True):
        bodies = modeler.geometry_commands.detach_faces(box.faces[0])

    assert len(bodies) == 1
    assert bodies[0].is_surface
