#pragma once

// Provide checked cubic lattice polygons from the master's thesis experiments.
// This module stores lattice vertices. curve_sampling samples smooth curves.

#include "closed_polygon.hpp"

#include <optional>
#include <string_view>
#include <vector>

namespace phk::flow
{

    class LatticeKnot
    {
      public:
        static std::optional<LatticeKnot> from_name(std::string_view name);

        ClosedPolygon polygon() const;

      private:
        explicit LatticeKnot(std::vector<Vec3> vertices);

        std::vector<Vec3> vertices_;
    };

} // namespace phk::flow
