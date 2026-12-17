#pragma once

// Match polygons by arclength modulo rigid motion, starting point and traversal direction.
// Compare final shapes across vertex counts independently of PH and optimization.

#include "closed_polygon.hpp"

#include <cstddef>
#include <optional>

namespace phk::flow
{

    struct ShapeDistanceResult
    {
        double rms_distance = 0.0;
        std::size_t cyclic_shift = 0;
        bool reversed = false;
    };

    std::optional<ShapeDistanceResult> procrustes_shape_distance(const ClosedPolygon &first,
                                                                 const ClosedPolygon &second,
                                                                 std::size_t sample_count);

} // namespace phk::flow
