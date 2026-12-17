#pragma once

// Run one knot energy experiment and write its frames to CSV.
// Objective and constraint formulas belong to their respective numerical classes.

#include "closed_polygon.hpp"
#include "optimizer.hpp"

#include <cstddef>
#include <iosfwd>

namespace phk::flow
{

    // Use typed objective choices so CLI strings stay outside the experiment.
    enum class EnergyKind
    {
        scholtes,
        fukuhara,
    };

    class EnergyFlowExperiment
    {
      public:
        EnergyFlowExperiment(ClosedPolygon initial_polygon, std::size_t frame_count,
                             std::size_t steps_per_frame, EnergyKind energy_kind, double exponent,
                             OptimizerSettings optimizer_settings = {});

        int run(std::ostream &output) const;

      private:
        ClosedPolygon initial_polygon_;
        std::size_t frame_count_;
        std::size_t steps_per_frame_;
        EnergyKind energy_kind_;
        double exponent_;
        OptimizerSettings optimizer_settings_;
    };

} // namespace phk::flow
