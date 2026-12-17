#pragma once

// 閉多角形を弧長で対応付け、剛体運動と始点・向きを除いた形状間距離を定義する
// PH や最適化には依存せず、異なる頂点数の終端形状を比較する数値幾何を担当する

#include "closed_polygon.hpp"

#include <cstddef>
#include <optional>

namespace phk::flow
{

    struct ShapeDistanceResult
    {
        double rms_distance = 0.0;
        std::size_t cyclic_shift = 0;
        bool reversed = false;
    };

    std::optional<ShapeDistanceResult> procrustes_shape_distance(const ClosedPolygon &first,
                                                                 const ClosedPolygon &second,
                                                                 std::size_t sample_count);

} // 名前空間 phk::flow
