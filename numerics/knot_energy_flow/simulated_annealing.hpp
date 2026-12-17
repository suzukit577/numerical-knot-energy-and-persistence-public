#pragma once

// 接空間上の確率的提案と温度スケジュールを持つ焼きなまし法を定義する
// 制約回復と型監視は他の最適化法と同じ安全境界を共有する

#include "optimizer.hpp"

#include <random>

namespace phk::flow
{

    class SimulatedAnnealing final : public OptimizerBase
    {
      public:
        SimulatedAnnealing(const DifferentiableEnergy &energy,
                           const EquilateralPolygonManifold &manifold,
                           const TopologyGuard &topology_guard, double edge_length,
                           OptimizerSettings settings = {});

        StepResult advance(ClosedPolygon &polygon) override;

      private:
        void cool();
        bool proposal_direction(const ClosedPolygon &polygon, EdgeVector &direction);
        void calibrate_temperature(const ClosedPolygon &polygon, StepResult &result);
        double uniform_unit();
        double standard_normal();

        std::mt19937_64 generator_;
        // Box–Muller の 2 個目を保存し、生成ビットを無駄にしない
        bool has_spare_normal_ = false;
        double spare_normal_ = 0.0;
        double temperature_;
        bool temperature_calibrated_ = false;
    };

} // 名前空間 phk::flow
