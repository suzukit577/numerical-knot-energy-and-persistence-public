#pragma once

// 射影最急降下法の探索方向と backtracking／固定刻みの受理則を定義する
// 共通のレトラクションと型監視は OptimizerBase へ委ねる

#include "optimizer.hpp"

namespace phk::flow
{

    class ProjectedGradientDescent final : public OptimizerBase
    {
      public:
        ProjectedGradientDescent(const DifferentiableEnergy &energy,
                                 const EquilateralPolygonManifold &manifold,
                                 const TopologyGuard &topology_guard, double edge_length,
                                 OptimizerSettings settings = {});

        StepResult advance(ClosedPolygon &polygon) override;
    };

} // 名前空間 phk::flow
