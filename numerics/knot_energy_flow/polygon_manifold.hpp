#pragma once

// Handle projection, local retraction and initialization for closed equilateral polygons.
// Test constraint numerics independently of the energy and acceptance rule.

#include "types.hpp"

namespace phk::flow
{

    class ClosedPolygon;

    struct RetractionStatistics
    {
        std::size_t newton_iterations = 0;
    };

    class EquilateralPolygonManifold final
    {
      public:
        explicit EquilateralPolygonManifold(double edge_length);

        // Extract the component orthogonal to each edge and satisfying linearized closure.
        bool project_tangent(const ClosedPolygon &polygon, const EdgeVector &ambient,
                             EdgeVector &tangent) const;
        // Near a noncollinear polygon, solve for a multiplier restoring both lengths and closure.
        bool retract(const ClosedPolygon &polygon, const EdgeVector &direction, double step_size,
                     ClosedPolygon &candidate, RetractionStatistics *statistics = nullptr) const;
        double constraint_error(const ClosedPolygon &polygon) const;

        // Check each transition between alternating projections during initialization.
        bool improve_feasibility(const ClosedPolygon &polygon, ClosedPolygon &candidate) const;
        double edge_length() const;

      private:
        bool project_constraints_once(EdgeVector &edges) const;

        double edge_length_;
    };

} // namespace phk::flow
