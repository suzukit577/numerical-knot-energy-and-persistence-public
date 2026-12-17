#pragma once

// Evaluate energy and the ambient gradient at a configuration.
// Keeping projection separate lets different manifolds and optimizers use the same energy.

#include "types.hpp"

namespace phk::flow
{

    class ClosedPolygon;

    class DifferentiableEnergy
    {
      public:
        virtual ~DifferentiableEnergy() = default;

        // Evaluate only the objective at the given configuration, without restoring constraints.
        virtual double value(const ClosedPolygon &polygon) const = 0;
        // Fix v_0 and accumulate edges to differentiate in ambient coordinates. Closure determines
        // the last edge, so its component is zero. The constraint class accounts for closure.
        virtual bool ambient_edge_gradient(const ClosedPolygon &polygon,
                                           EdgeVector &gradient) const = 0;
    };

} // namespace phk::flow
