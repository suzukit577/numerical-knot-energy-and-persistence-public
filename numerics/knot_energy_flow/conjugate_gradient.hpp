#pragma once

// Store the history of nonlinear conjugate gradients on closed equilateral polygons.
// Project to transport vectors to the current tangent space and use the common retraction.

#include "optimizer.hpp"

namespace phk::flow
{

    class RiemannianConjugateGradient final : public OptimizerBase
    {
      public:
        RiemannianConjugateGradient(const DifferentiableEnergy &energy,
                                    const EquilateralPolygonManifold &manifold,
                                    const TopologyGuard &topology_guard, double edge_length,
                                    OptimizerSettings settings = {});

        StepResult advance(ClosedPolygon &polygon) override;

      private:
        EdgeVector previous_gradient_;
        EdgeVector previous_direction_;
        bool has_history_ = false;
    };

} // namespace phk::flow
