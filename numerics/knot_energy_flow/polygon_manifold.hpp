#pragma once

// 閉等辺多角形の接空間射影、局所レトラクション、初期等辺化を受け持つ
// エネルギーや受理規則を含めず、制約の数値実装を独立に検査できるようにする

#include "types.hpp"

namespace phk::flow
{

    class ClosedPolygon;

    struct RetractionStatistics
    {
        std::size_t newton_iterations = 0;
    };

    class EquilateralPolygonManifold final
    {
      public:
        explicit EquilateralPolygonManifold(double edge_length);

        // 周囲ベクトルから、各辺への直交条件と閉路条件を満たす成分を取り出す
        bool project_tangent(const ClosedPolygon &polygon, const EdgeVector &ambient,
                             EdgeVector &tangent) const;
        // 非共線配置の近傍で閉路乗数を解き、辺長と閉路を同時に満たす局所レトラクション
        bool retract(const ClosedPolygon &polygon, const EdgeVector &direction, double step_size,
                     ClosedPolygon &candidate, RetractionStatistics *statistics = nullptr) const;
        double constraint_error(const ClosedPolygon &polygon) const;

        // 初期配置の安全な等辺化では、各交互射影の間を個別に検査する
        bool improve_feasibility(const ClosedPolygon &polygon, ClosedPolygon &candidate) const;
        double edge_length() const;

      private:
        bool project_constraints_once(EdgeVector &edges) const;

        double edge_length_;
    };

} // 名前空間 phk::flow
