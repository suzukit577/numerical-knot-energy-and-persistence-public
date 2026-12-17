#pragma once

// 結び目エネルギー変形の処理順を統括し、フレーム列を CSV へ書き出す
// 目的関数や制約の具体式を持たず、一つの実験の生存期間だけを管理する

#include "closed_polygon.hpp"
#include "optimizer.hpp"

#include <cstddef>
#include <iosfwd>

namespace phk::flow
{

    // 実験が選択する目的関数を型で固定し、CLI の文字列表現を内部へ持ち込まない
    enum class EnergyKind
    {
        scholtes,
        fukuhara,
    };

    class EnergyFlowExperiment
    {
      public:
        EnergyFlowExperiment(ClosedPolygon initial_polygon, std::size_t frame_count,
                             std::size_t steps_per_frame, EnergyKind energy_kind, double exponent,
                             OptimizerSettings optimizer_settings = {});

        int run(std::ostream &output) const;

      private:
        ClosedPolygon initial_polygon_;
        std::size_t frame_count_;
        std::size_t steps_per_frame_;
        EnergyKind energy_kind_;
        double exponent_;
        OptimizerSettings optimizer_settings_;
    };

} // 名前空間 phk::flow
