#pragma once

// 名前付き媒介曲線を閉多角形へ標本化する規約を管理する
// 曲線の定義と多角形の幾何量を分離し、用途ごとの標本化尺度だけをここで選ぶ

#include "closed_polygon.hpp"
#include "knot_curve.hpp"

#include <cstddef>

namespace phk::flow
{

    // 弧長がほぼ一様で全長 1 の標本を返す。エネルギー変形の初期値に用いる
    ClosedPolygon sample_unit_length_curve_by_arclength(const KnotCurve &curve, std::size_t count);

    // 媒介変数を等分した標本を返す。解析的な線形変形の比較用に用いる
    ClosedPolygon sample_curve_uniformly(const KnotCurve &curve, std::size_t count);

} // 名前空間 phk::flow
