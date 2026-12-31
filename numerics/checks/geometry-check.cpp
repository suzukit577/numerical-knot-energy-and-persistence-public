// Test degenerate segment distances and the crossing guard separately from optimizer integration.
// Nearly parallel segments that intersect must never yield a positive clearance bound.

#include "knot_energy_flow/closed_polygon.hpp"
#include "knot_energy_flow/geometry.hpp"
#include "knot_energy_flow/topology_guard.hpp"

#include <array>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <string_view>

namespace
{
    using phk::flow::ClosedPolygon;
    using phk::flow::SegmentClearanceGuard;
    using phk::flow::SegmentDistanceEstimate;
    using phk::flow::Vec3;

    bool close_to(double actual, double expected, double tolerance)
    {
        return std::abs(actual - expected) <= tolerance;
    }

    bool check_estimate(std::string_view label, const SegmentDistanceEstimate &estimate,
                        double expected, double tolerance)
    {
        if (!close_to(estimate.distance, expected, tolerance) || estimate.lower_bound < 0.0 ||
            estimate.lower_bound > expected + tolerance)
        {
            std::cerr << "geometry-check: " << label << " failed (distance=" << estimate.distance
                      << ", lower_bound=" << estimate.lower_bound << ").\n";
            return false;
        }
        return true;
    }

    bool check_near_parallel_crossings()
    {
        constexpr std::array counts{16.0, 32.0, 512.0, 2000.0};
        constexpr std::array angles{1e-8, 1e-5, 1e-2, 1e-1};
        for (const double count : counts)
        {
            const double length = 1.0 / count;
            for (const double angle : angles)
            {
                const Vec3 first_start(-0.5 * length, 0.0, 0.0);
                const Vec3 first_end(0.5 * length, 0.0, 0.0);
                const Vec3 second_start(-0.5 * length * std::cos(angle),
                                        -0.5 * length * std::sin(angle), 0.0);
                const Vec3 second_end(0.5 * length * std::cos(angle),
                                      0.5 * length * std::sin(angle), 0.0);
                const auto estimate = phk::flow::estimate_segment_distance(
                    first_start, first_end, second_start, second_end);
                if (!check_estimate("near-parallel crossing", estimate, 0.0, 1e-11 * length))
                {
                    return false;
                }
                if (angle <= 1e-5 && estimate.lower_bound != 0.0)
                {
                    std::cerr << "geometry-check: degenerate crossing returned a positive bound.\n";
                    return false;
                }
            }
        }
        return true;
    }

    bool check_boundary_cases()
    {
        for (const double scale : {1e-6, 1.0, 1e6})
        {
            const auto parallel = phk::flow::estimate_segment_distance(
                Vec3(-scale, 0.0, 0.0), Vec3(scale, 0.0, 0.0), Vec3(-scale, 0.25 * scale, 0.0),
                Vec3(scale, 0.25 * scale, 0.0));
            if (!check_estimate("parallel separated", parallel, 0.25 * scale, 1e-12 * scale) ||
                // Scale the rounding allowance with the geometry so changing units preserves the
                // bound.
                parallel.lower_bound <= 0.24 * scale)
            {
                return false;
            }
        }
        const auto overlap = phk::flow::estimate_segment_distance(
            Vec3(-1.0, 0.0, 0.0), Vec3(1.0, 0.0, 0.0), Vec3(-0.5, 0.0, 0.0), Vec3(0.5, 0.0, 0.0));
        const auto skew = phk::flow::estimate_segment_distance(
            Vec3(-1.0, 0.0, 0.0), Vec3(1.0, 0.0, 0.0), Vec3(0.0, -1.0, 0.5), Vec3(0.0, 1.0, 0.5));
        const auto endpoint = phk::flow::estimate_segment_distance(
            Vec3(0.0, 0.0, 0.0), Vec3(1.0, 0.0, 0.0), Vec3(1.0, 0.0, 0.0), Vec3(1.0, 1.0, 0.0));
        return check_estimate("collinear overlap", overlap, 0.0, 1e-13) &&
               check_estimate("skew", skew, 0.5, 1e-13) &&
               check_estimate("endpoint contact", endpoint, 0.0, 1e-13);
    }

    bool check_interpolation_at_three_scales()
    {
        const SegmentClearanceGuard guard;
        for (const double s : {1e-6, 1.0, 1e6})
        {
            const auto square = [s](double y, double z)
            {
                return ClosedPolygon(
                    {Vec3(-s, -y, z), Vec3(s, -y, z), Vec3(s, y, z), Vec3(-s, y, z)});
            };
            const auto start = square(s, 0.0);
            const auto reversed = square(-s, 0.0);
            // Both endpoints are simple. At t = 1/2 the two horizontal edges coincide.
            const auto midpoint = [&](std::size_t i) -> Vec3
            { return 0.5 * (start.vertices()[i] + reversed.vertices()[i]); };
            const auto contact = phk::flow::estimate_segment_distance(midpoint(0), midpoint(1),
                                                                      midpoint(2), midpoint(3));
            if (!check_estimate("interpolated overlap", contact, 0.0, 0.0))
            {
                return false;
            }
            if (reversed.clearance_lower_bound() <= 0.0)
            {
                std::cerr << "geometry-check: invalid reversed square at scale " << s << '\n';
                return false;
            }
            if (guard.inspect(start, reversed).accepted)
            {
                std::cerr << "geometry-check: missed a collision at scale " << s << '\n';
                return false;
            }

            // Translation preserves all distances. The displacement bound can still be negative.
            const auto small = guard.inspect(start, square(s, 0.25 * s));
            const auto large = guard.inspect(start, square(s, 1.5 * s));
            if (!small.accepted || small.clearance_lower_bound <= 0.0 || large.accepted ||
                large.clearance_lower_bound >= 0.0)
            {
                std::cerr << "geometry-check: unexpected translation bound at scale " << s << '\n';
                return false;
            }
        }
        return true;
    }

    bool check_crossing_rejection()
    {
        const ClosedPolygon current({Vec3(-1.0, -1.0, 0.0), Vec3(1.0, -1.0, 0.0),
                                     Vec3(1.0, 1.0, 0.0), Vec3(-1.0, 1.0, 0.0)});
        const ClosedPolygon crossing({Vec3(-1.0, -1.0, 0.0), Vec3(1.0, 1.0, 0.0),
                                      Vec3(1.0, -1.0, 0.0), Vec3(-1.0, 1.0, 0.0)});
        const SegmentClearanceGuard guard;
        const auto result = guard.inspect(current, crossing);
        if (result.accepted || crossing.clearance_lower_bound() != 0.0)
        {
            std::cerr << "geometry-check: a self-intersecting candidate was accepted.\n";
            return false;
        }
        return true;
    }
} // namespace

int main()
{
    if (!check_near_parallel_crossings() || !check_boundary_cases() ||
        !check_crossing_rejection() || !check_interpolation_at_three_scales())
    {
        return EXIT_FAILURE;
    }
    std::cout << "Checked distance bounds for degenerate segments and rejection of potential "
                 "crossings.\n";
    return EXIT_SUCCESS;
}
