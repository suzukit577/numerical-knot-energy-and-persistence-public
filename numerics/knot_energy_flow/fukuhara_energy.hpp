#pragma once

// 公開仕様に基づく Fukuhara 型の頂点対エネルギーと辺座標勾配
// 尺度固定と閉等辺制約はこのクラスへ含めない

#include "differentiable_energy.hpp"

namespace phk::flow
{

    class ClosedPolygon;

    class FukuharaEnergy final : public DifferentiableEnergy
    {
      public:
        // E_{N,a} = (1/a) sum_{i<j} |v_i-v_j|^{-a} を用いる
        explicit FukuharaEnergy(double exponent);

        double value(const ClosedPolygon &polygon) const override;
        bool ambient_edge_gradient(const ClosedPolygon &polygon,
                                   EdgeVector &gradient) const override;

      private:
        double exponent_;
    };

} // 名前空間 phk::flow
