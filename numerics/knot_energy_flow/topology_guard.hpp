#pragma once

// 最適化の受理規則から、埋め込み性を監視する幾何検査を分離する
// 入力の結び目型を同定せず、現在配置から候補までの数値的な安全性だけを返す

namespace phk::flow
{

    class ClosedPolygon;

    struct TransitionSafety
    {
        // clearance_lower_bound は直線補間全体の下界であり、候補だけの離隔ではない
        bool accepted = false;
        double clearance_lower_bound = 0.0;
        double max_vertex_displacement = 0.0;
    };

    class TopologyGuard
    {
      public:
        virtual ~TopologyGuard() = default;
        virtual TransitionSafety inspect(const ClosedPolygon &current,
                                         const ClosedPolygon &candidate) const = 0;
    };

    class SegmentClearanceGuard final : public TopologyGuard
    {
      public:
        TransitionSafety inspect(const ClosedPolygon &current,
                                 const ClosedPolygon &candidate) const override;
    };

} // 名前空間 phk::flow
