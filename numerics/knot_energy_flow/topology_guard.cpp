// Test a sufficient condition for the entire linear interpolation to avoid self-intersection.
// Return acceptance and a numerical bound without identifying knot type.

#include "topology_guard.hpp"

#include "closed_polygon.hpp"

#include <algorithm>

namespace phk::flow
{

    TransitionSafety SegmentClearanceGuard::inspect(const ClosedPolygon &current,
                                                    const ClosedPolygon &candidate) const
    {
        const double displacement = current.max_displacement(candidate);
        const double scale = std::max(current.length(), candidate.length());
        // Add a length-scaled comparison margin to the conservative distance check.
        // This preserves the original 1e-12 margin at unit length and scales with the input.
        const double margin = 1e-12 * scale;
        const double current_lower_bound = current.clearance_lower_bound();
        const double candidate_lower_bound = candidate.clearance_lower_bound();
        // Each segment moves at most as far as its most displaced endpoint. Bound clearance
        // along the whole path by allowing both segments to approach at that rate.
        const double bound = current_lower_bound - 2.0 * displacement;
        return {.accepted = bound > margin && candidate_lower_bound > margin,
                .clearance_lower_bound = bound,
                .max_vertex_displacement = displacement};
    }

} // namespace phk::flow
