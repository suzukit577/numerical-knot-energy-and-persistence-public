#pragma once

// 正の行列式をもつ線形写像と全長正規化による比較用変形を表す
// CLI の直列化を含めず、同じ変形を検査や別の出力形式から再利用できるようにする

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

} // 名前空間 phk::flow
