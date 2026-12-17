#pragma once

// 閉等辺多角形上の非線形共役勾配法が持つ履歴と更新境界を定義する
// ベクトル輸送は現在点の接空間への射影、候補生成は共通レトラクションを使う

#include "optimizer.hpp"

namespace phk::flow
{

    class RiemannianConjugateGradient final : public OptimizerBase
    {
      public:
        RiemannianConjugateGradient(const DifferentiableEnergy &energy,
                                    const EquilateralPolygonManifold &manifold,
                                    const TopologyGuard &topology_guard, double edge_length,
                                    OptimizerSettings settings = {});

        StepResult advance(ClosedPolygon &polygon) override;

      private:
        EdgeVector previous_gradient_;
        EdgeVector previous_direction_;
        bool has_history_ = false;
    };

} // 名前空間 phk::flow
