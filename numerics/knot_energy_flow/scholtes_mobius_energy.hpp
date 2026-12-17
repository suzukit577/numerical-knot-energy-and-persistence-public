#pragma once

// Evaluate Scholtes’ discrete Möbius energy on equilateral polygons.
// Return the value and ambient edge gradient. Projection and updates are separate.

#include "differentiable_energy.hpp"

namespace phk::flow
{

    class ClosedPolygon;

    class ScholtesMobiusEnergy final : public DifferentiableEnergy
    {
      public:
        // Fix the common length h and derive intrinsic regularization distances from it.
        explicit ScholtesMobiusEnergy(double edge_length);

        double value(const ClosedPolygon &polygon) const override;
        bool ambient_edge_gradient(const ClosedPolygon &polygon,
                                   EdgeVector &gradient) const override;

      private:
        double edge_length_;
    };

} // namespace phk::flow
