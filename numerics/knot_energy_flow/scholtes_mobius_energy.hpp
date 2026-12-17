#pragma once

// Scholtes の等辺多角形に対する離散 Möbius エネルギー
// 制約射影と更新則は持たず、値と辺座標の周囲勾配だけを提供する

#include "differentiable_energy.hpp"

namespace phk::flow
{

    class ClosedPolygon;

    class ScholtesMobiusEnergy final : public DifferentiableEnergy
    {
      public:
        // 共通辺長 h を固定し、正則化項の内在距離も h から定める
        explicit ScholtesMobiusEnergy(double edge_length);

        double value(const ClosedPolygon &polygon) const override;
        bool ambient_edge_gradient(const ClosedPolygon &polygon,
                                   EdgeVector &gradient) const override;

      private:
        double edge_length_;
    };

} // 名前空間 phk::flow
