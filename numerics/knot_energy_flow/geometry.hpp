#pragma once

// 安全な結び目エネルギー流で使う線分間のユークリッド幾何
// 多角形の状態や隣接関係を持たず、純粋な幾何の基本処理に限定する

#include "types.hpp"

namespace phk::flow
{

    struct SegmentDistanceEstimate
    {
        // distance は表示・診断用の近似値、lower_bound は安全判定用の保守値である
        double distance = 0.0;
        double lower_bound = 0.0;
        bool near_parallel = false;
    };

    SegmentDistanceEstimate estimate_segment_distance(const Vec3 &a, const Vec3 &b, const Vec3 &c,
                                                      const Vec3 &d);
    double segment_distance(const Vec3 &a, const Vec3 &b, const Vec3 &c, const Vec3 &d);

} // 名前空間 phk::flow
