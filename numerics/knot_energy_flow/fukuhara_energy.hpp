#pragma once

// Define the Fukuhara-type vertex energy and edge gradient from the published specification.
// Enforce scale, closure and equal edge lengths separately.

#include "differentiable_energy.hpp"

namespace phk::flow
{

    class ClosedPolygon;

    class FukuharaEnergy final : public DifferentiableEnergy
    {
      public:
        // Use E_{N,a} = (1/a) sum_{i<j} |v_i-v_j|^{-a}.
        explicit FukuharaEnergy(double exponent);

        double value(const ClosedPolygon &polygon) const override;
        bool ambient_edge_gradient(const ClosedPolygon &polygon,
                                   EdgeVector &gradient) const override;

      private:
        double exponent_;
    };

} // namespace phk::flow
