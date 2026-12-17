#pragma once

// 折れ線流の初期値を作る名前付き媒介曲線
// 曲線名は入力プリセットであり、結び目型の認証結果を表さない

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

} // 名前空間 phk::flow
