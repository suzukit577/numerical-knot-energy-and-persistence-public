#pragma once

// 配置からエネルギー値と周囲勾配を計算するための共通インターフェース
// 制約射影を含めず、同じエネルギーを異なる多様体や最適化法で再利用する

#include "types.hpp"

namespace phk::flow
{

    class ClosedPolygon;

    class DifferentiableEnergy
    {
      public:
        virtual ~DifferentiableEnergy() = default;

        // value は制約処理を行わず、与えられた配置で目的関数だけを評価する
        virtual double value(const ClosedPolygon &polygon) const = 0;
        // v_0 を固定して辺を累積する座標の周囲勾配を返す。N 本目の辺は閉路条件で
        // 従属するため成分を 0 とし、閉路に沿う補正は等辺多角形の制約クラスが担当する
        virtual bool ambient_edge_gradient(const ClosedPolygon &polygon,
                                           EdgeVector &gradient) const = 0;
    };

} // 名前空間 phk::flow
