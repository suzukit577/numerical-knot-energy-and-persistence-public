#pragma once

// 修士論文の数値実験で用いた単純立方格子結び目を、検証済みの初期多角形として提供する
// 滑らかな媒介曲線の標本化は curve_sampling が担当し、ここでは格子頂点列だけを扱う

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

} // 名前空間 phk::flow
