#pragma once

// Store labeled vertices, convert representations and compute unconstrained geometry.
// Separate modules sample parametric curves and restore equal edge lengths.

#include "types.hpp"

#include <cstddef>
#include <optional>
#include <vector>

namespace phk::flow
{

    struct ClearanceWitness
    {
        double distance = 0.0;
        std::size_t first_edge = 0;
        std::size_t second_edge = 0;
        std::size_t index_separation = 0;
    };

    struct ClearanceReport
    {
        ClearanceWitness witness;
        // The minimum conservative lower_bound may come from a pair other than the witness.
        double lower_bound = 0.0;
    };

    class ClosedPolygon
    {
      public:
        // Labels are cyclic. Edge i joins vertex i to vertex (i + 1) mod N.
        explicit ClosedPolygon(std::vector<Vec3> vertices);

        static ClosedPolygon from_edges(const EdgeVector &edges);

        std::size_t size() const;
        const std::vector<Vec3> &vertices() const;
        EdgeVector edges() const;
        std::optional<ClosedPolygon> normalized(double target_length) const;
        std::optional<ClosedPolygon> subdivided(std::size_t factor) const;
        std::optional<ClosedPolygon> resampled_by_arclength(std::size_t count) const;

        double length() const;
        double max_edge_error(double edge_length) const;
        ClearanceReport clearance_report(std::size_t minimum_index_separation = 2) const;
        ClearanceWitness clearance_witness(std::size_t minimum_index_separation = 2) const;
        double clearance() const;
        double clearance_lower_bound() const;
        double max_displacement(const ClosedPolygon &other) const;

      private:
        std::vector<Vec3> vertices_;
    };

} // namespace phk::flow
