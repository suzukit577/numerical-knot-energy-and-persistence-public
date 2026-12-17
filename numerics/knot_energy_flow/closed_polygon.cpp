// Convert labeled polygon representations and compute unconstrained geometric quantities.
// The polygon stores values. Other modules project tangent vectors and accept or reject steps.

#include "closed_polygon.hpp"

#include "geometry.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <utility>

namespace phk::flow
{

    ClosedPolygon::ClosedPolygon(std::vector<Vec3> vertices) : vertices_(std::move(vertices)) {}

    std::size_t ClosedPolygon::size() const
    {
        return vertices_.size();
    }

    const std::vector<Vec3> &ClosedPolygon::vertices() const
    {
        return vertices_;
    }

    EdgeVector ClosedPolygon::edges() const
    {
        EdgeVector result(size(), Vec3::Zero());
        for (std::size_t i = 0; i < size(); ++i)
        {
            result[i] = vertices_[(i + 1) % size()] - vertices_[i];
        }
        return result;
    }

    std::optional<ClosedPolygon> ClosedPolygon::normalized(double target_length) const
    {
        const double current_length = length();
        if (vertices_.empty() || !(target_length > 0.0) || !(current_length > 1e-15) ||
            !std::isfinite(current_length))
        {
            return std::nullopt;
        }
        std::vector<Vec3> normalized_vertices(vertices_.size(), Vec3::Zero());
        const Vec3 origin = vertices_.front();
        const double scale = target_length / current_length;
        for (std::size_t i = 0; i < vertices_.size(); ++i)
        {
            // Translation and positive uniform scaling remove units without changing the embedding
            // type.
            normalized_vertices[i] = (vertices_[i] - origin) * scale;
        }
        return ClosedPolygon(std::move(normalized_vertices));
    }

    std::optional<ClosedPolygon> ClosedPolygon::subdivided(std::size_t factor) const
    {
        if (vertices_.empty() || factor == 0 ||
            factor > std::numeric_limits<std::size_t>::max() / vertices_.size())
        {
            return std::nullopt;
        }
        std::vector<Vec3> refined;
        refined.reserve(vertices_.size() * factor);
        for (std::size_t edge = 0; edge < vertices_.size(); ++edge)
        {
            const Vec3 &start = vertices_[edge];
            const Vec3 &end = vertices_[(edge + 1) % vertices_.size()];
            for (std::size_t part = 0; part < factor; ++part)
            {
                // Inserting equally spaced points along each segment preserves the polygonal image.
                const double weight = static_cast<double>(part) / static_cast<double>(factor);
                refined.push_back(start * (1.0 - weight) + end * weight);
            }
        }
        return ClosedPolygon(std::move(refined));
    }

    std::optional<ClosedPolygon> ClosedPolygon::resampled_by_arclength(std::size_t count) const
    {
        const double total_length = length();
        if (vertices_.size() < 3 || count < 3 || !(total_length > 1e-15) ||
            !std::isfinite(total_length))
        {
            return std::nullopt;
        }
        std::vector<double> cumulative(vertices_.size() + 1, 0.0);
        for (std::size_t edge = 0; edge < vertices_.size(); ++edge)
        {
            cumulative[edge + 1] =
                cumulative[edge] +
                (vertices_[(edge + 1) % vertices_.size()] - vertices_[edge]).norm();
        }

        std::vector<Vec3> samples;
        samples.reserve(count);
        std::size_t edge = 0;
        for (std::size_t sample = 0; sample < count; ++sample)
        {
            const double target =
                total_length * static_cast<double>(sample) / static_cast<double>(count);
            while (edge + 1 < vertices_.size() && cumulative[edge + 1] <= target)
            {
                ++edge;
            }
            const Vec3 &start = vertices_[edge];
            const Vec3 &end = vertices_[(edge + 1) % vertices_.size()];
            const double segment_length = cumulative[edge + 1] - cumulative[edge];
            // Input validation rejects zero-length edges. Avoid division by zero in standalone use
            // too.
            if (!(segment_length > 0.0))
            {
                return std::nullopt;
            }
            const double weight = (target - cumulative[edge]) / segment_length;
            samples.push_back(start * (1.0 - weight) + end * weight);
        }
        return ClosedPolygon(std::move(samples));
    }

    double ClosedPolygon::length() const
    {
        double result = 0.0;
        for (const Vec3 &edge : edges())
        {
            result += edge.norm();
        }
        return result;
    }

    double ClosedPolygon::max_edge_error(double edge_length) const
    {
        double error = 0.0;
        for (const Vec3 &edge : edges())
        {
            error = std::max(error, std::abs(edge.norm() - edge_length));
        }
        return error;
    }

    ClearanceReport ClosedPolygon::clearance_report(std::size_t minimum_index_separation) const
    {
        // Edges one index apart share a vertex. Use cyclic gaps of at least two for monitoring
        // and at least three to exclude local pairs separated by a single edge.
        ClearanceReport report{
            .witness = {.distance = std::numeric_limits<double>::infinity()},
            .lower_bound = std::numeric_limits<double>::infinity(),
        };
        for (std::size_t first = 0; first < size(); ++first)
        {
            for (std::size_t second = first + 1; second < size(); ++second)
            {
                const std::size_t forward = second - first;
                const std::size_t separation = std::min(forward, size() - forward);
                if (separation < minimum_index_separation)
                {
                    continue;
                }
                const SegmentDistanceEstimate estimate =
                    estimate_segment_distance(vertices_[first], vertices_[(first + 1) % size()],
                                              vertices_[second], vertices_[(second + 1) % size()]);
                if (estimate.distance < report.witness.distance)
                {
                    report.witness = {.distance = estimate.distance,
                                      .first_edge = first,
                                      .second_edge = second,
                                      .index_separation = separation};
                }
                report.lower_bound = std::min(report.lower_bound, estimate.lower_bound);
            }
        }
        return report;
    }

    ClearanceWitness ClosedPolygon::clearance_witness(std::size_t minimum_index_separation) const
    {
        return clearance_report(minimum_index_separation).witness;
    }

    double ClosedPolygon::clearance() const
    {
        return clearance_witness().distance;
    }

    double ClosedPolygon::clearance_lower_bound() const
    {
        return clearance_report().lower_bound;
    }

    double ClosedPolygon::max_displacement(const ClosedPolygon &other) const
    {
        double result = 0.0;
        for (std::size_t i = 0; i < size(); ++i)
        {
            result = std::max(result, (vertices_[i] - other.vertices_[i]).norm());
        }
        return result;
    }

    ClosedPolygon ClosedPolygon::from_edges(const EdgeVector &edges)
    {
        // The closing edge absorbs any nonzero sum. Callers must use constraint_error
        // to check residuals before relying on closure and length constraints.
        std::vector<Vec3> vertices(edges.size(), Vec3::Zero());
        for (std::size_t i = 1; i < edges.size(); ++i)
        {
            vertices[i] = vertices[i - 1] + edges[i - 1];
        }
        return ClosedPolygon(std::move(vertices));
    }

} // namespace phk::flow
