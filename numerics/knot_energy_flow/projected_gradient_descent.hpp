#pragma once

// Define projected steepest descent with backtracking and fixed steps.
// OptimizerBase handles retraction and crossing checks.

#include "optimizer.hpp"

namespace phk::flow
{

    class ProjectedGradientDescent final : public OptimizerBase
    {
      public:
        ProjectedGradientDescent(const DifferentiableEnergy &energy,
                                 const EquilateralPolygonManifold &manifold,
                                 const TopologyGuard &topology_guard, double edge_length,
                                 OptimizerSettings settings = {});

        StepResult advance(ClosedPolygon &polygon) override;
    };

} // namespace phk::flow
