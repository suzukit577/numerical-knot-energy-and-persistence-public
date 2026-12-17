#pragma once

// Read whitespace-separated or CSV vertices in the given cyclic order.
// The caller handles order inference, scaling and edge equalization.

#include "closed_polygon.hpp"

#include <iosfwd>
#include <optional>
#include <string>

namespace phk::flow
{

    std::optional<ClosedPolygon> read_polygon(std::istream &input, std::string &error);

} // namespace phk::flow
