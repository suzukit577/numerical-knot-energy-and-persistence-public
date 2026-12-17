#pragma once

// Define annealing with tangent proposals and a temperature schedule.
// Use the same constraint and crossing checks as the other optimizers.

#include "optimizer.hpp"

#include <random>

namespace phk::flow
{

    class SimulatedAnnealing final : public OptimizerBase
    {
      public:
        SimulatedAnnealing(const DifferentiableEnergy &energy,
                           const EquilateralPolygonManifold &manifold,
                           const TopologyGuard &topology_guard, double edge_length,
                           OptimizerSettings settings = {});

        StepResult advance(ClosedPolygon &polygon) override;

      private:
        void cool();
        bool proposal_direction(const ClosedPolygon &polygon, EdgeVector &direction);
        void calibrate_temperature(const ClosedPolygon &polygon, StepResult &result);
        double uniform_unit();
        double standard_normal();

        std::mt19937_64 generator_;
        // Cache the second Box–Muller draw to reuse the generated bits.
        bool has_spare_normal_ = false;
        double spare_normal_ = 0.0;
        double temperature_;
        bool temperature_calibrated_ = false;
    };

} // namespace phk::flow
