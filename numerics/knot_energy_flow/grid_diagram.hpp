#pragma once

// Convert planar grid notation to a closed polygon on the simple cubic lattice.
// Keep just the finite table entries here. Optimization and knot identification are separate.

#include "closed_polygon.hpp"

#include <array>
#include <optional>
#include <string_view>
#include <vector>

namespace phk::flow
{

    class GridDiagram
    {
      public:
        static std::optional<GridDiagram> from_name(std::string_view name);

        // Reject invalid rows, columns and diagrams that do not form a single cycle.
        std::optional<ClosedPolygon> polygon() const;

      private:
        using GridPoint = std::array<int, 2>;

        GridDiagram(int size, std::vector<GridPoint> points);

        int size_;
        std::vector<GridPoint> points_;
    };

} // namespace phk::flow
