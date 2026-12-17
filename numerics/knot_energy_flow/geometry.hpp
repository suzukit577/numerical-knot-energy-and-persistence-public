#pragma once

// Provide Euclidean segment geometry for monitored energy descent.
// These primitives store no polygon state or adjacency information.

#include "types.hpp"

namespace phk::flow
{

    struct SegmentDistanceEstimate
    {
        // Use distance for diagnostics and the conservative lower_bound for acceptance.
        double distance = 0.0;
        double lower_bound = 0.0;
        bool near_parallel = false;
    };

    SegmentDistanceEstimate estimate_segment_distance(const Vec3 &a, const Vec3 &b, const Vec3 &c,
                                                      const Vec3 &d);
    double segment_distance(const Vec3 &a, const Vec3 &b, const Vec3 &c, const Vec3 &d);

} // namespace phk::flow
