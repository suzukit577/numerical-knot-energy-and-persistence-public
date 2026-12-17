// 線分距離と型保存監視の退化ケースを、最適化統合検査から独立に確認する
// 特に、ほぼ平行な交差線分が正の安全下界を返さないことを回帰条件にする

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
                // 丸め余裕を幾何尺度に比例させ、単位変更だけで安全下界を失わない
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
} // 名前空間

int main()
{
    if (!check_near_parallel_crossings() || !check_boundary_cases() || !check_crossing_rejection())
    {
        return EXIT_FAILURE;
    }
    std::cout << "退化線分を含む距離下界と交差候補の棄却を確認。\n";
    return EXIT_SUCCESS;
}
