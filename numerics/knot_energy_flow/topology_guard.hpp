#pragma once

// Separate geometric monitoring of embeddings from the optimizer's acceptance rule.
// Check the proposed transition numerically without identifying the initial knot type.

namespace phk::flow
{

    class ClosedPolygon;

    struct TransitionSafety
    {
        // clearance_lower_bound bounds the entire straight path, including intermediate shapes.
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

} // namespace phk::flow
