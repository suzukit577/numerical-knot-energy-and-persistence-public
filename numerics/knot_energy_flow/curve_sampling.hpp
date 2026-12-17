#pragma once

// Define the sampling conventions for named parametric curves.
// Choose the sampling scale here. Curve definitions and polygon geometry live elsewhere.

#include "closed_polygon.hpp"
#include "knot_curve.hpp"

#include <cstddef>

namespace phk::flow
{

    // Return a unit-length sample with roughly uniform arclength spacing for energy descent.
    ClosedPolygon sample_unit_length_curve_by_arclength(const KnotCurve &curve, std::size_t count);

    // Return uniform parameter samples for comparisons under analytic linear maps.
    ClosedPolygon sample_curve_uniformly(const KnotCurve &curve, std::size_t count);

} // namespace phk::flow
