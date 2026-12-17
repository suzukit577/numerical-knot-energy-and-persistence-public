#pragma once

// Provide named parametric curves for initializing polygonal flows.
// Names select presets and do not certify knot type.

#include "types.hpp"

#include <cstddef>
#include <optional>
#include <string_view>

namespace phk::flow
{

    class KnotCurve
    {
      public:
        enum class Kind
        {
            circle,
            torus,
            figure_eight,
        };

        static std::optional<KnotCurve> from_name(std::string_view name);
        static std::optional<KnotCurve> torus(std::size_t p, std::size_t q);
        Vec3 point(double parameter) const;

      private:
        KnotCurve(Kind kind, std::size_t p, std::size_t q);

        Kind kind_;
        std::size_t p_;
        std::size_t q_;
    };

} // namespace phk::flow
