#pragma once

// Define the reference deformation by a positive-determinant map and length normalization.
// Keep CLI serialization separate so tests and other output formats can reuse the map.

#include "closed_polygon.hpp"

namespace phk::flow
{

    struct LinearDeformationFrame
    {
        ClosedPolygon polygon;
        double ambient_determinant = 0.0;
    };

    class PositiveLinearDeformation final
    {
      public:
        explicit PositiveLinearDeformation(ClosedPolygon base_polygon);

        LinearDeformationFrame at(double parameter) const;

      private:
        ClosedPolygon centered_base_;
    };

} // namespace phk::flow
