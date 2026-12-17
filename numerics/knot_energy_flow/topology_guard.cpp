// 現在配置と候補配置の直線補間が自己交差集合を避ける十分条件を評価する
// 結び目型の同定は行わず、最適化器へ採否と数値下界だけを返す

#include "topology_guard.hpp"

#include "closed_polygon.hpp"

#include <algorithm>

namespace phk::flow
{

    TransitionSafety SegmentClearanceGuard::inspect(const ClosedPolygon &current,
                                                    const ClosedPolygon &candidate) const
    {
        const double displacement = current.max_displacement(candidate);
        const double scale = std::max(current.length(), candidate.length());
        // 距離計算が返す保守的下界に加え、全長に比例する比較余裕を設ける
        // 全長 1 の既定実験では従来と同じ 1e-12 で、拡大縮小しても意味が変わらない
        const double margin = 1e-12 * scale;
        const double current_lower_bound = current.clearance_lower_bound();
        const double candidate_lower_bound = candidate.clearance_lower_bound();
        // 対応する各線分の移動は端点の最大変位以下である。二線分が互いに
        // 近づく最悪の場合を取り、補間経路全体の離隔を保守的に評価する
        const double bound = current_lower_bound - 2.0 * displacement;
        return {.accepted = bound > margin && candidate_lower_bound > margin,
                .clearance_lower_bound = bound,
                .max_vertex_displacement = displacement};
    }

} // 名前空間 phk::flow
