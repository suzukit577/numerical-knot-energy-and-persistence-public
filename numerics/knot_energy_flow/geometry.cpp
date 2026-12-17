// Compute segment distances independently of polygon adjacency and state.
// The crossing guard and the independent Python check compare this same quantity.

#include "geometry.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

namespace phk::flow
{
    namespace
    {
        constexpr double relative_parallel_tolerance = 1e-12;

        double point_segment_squared_distance(const Vec3 &point, const Vec3 &first,
                                              const Vec3 &second)
        {
            const Vec3 direction = second - first;
            const double squared_length = direction.squaredNorm();
            if (!(squared_length > 0.0))
            {
                return (point - first).squaredNorm();
            }
            const double parameter =
                std::clamp((point - first).dot(direction) / squared_length, 0.0, 1.0);
            return (point - (first + parameter * direction)).squaredNorm();
        }

        double candidate_squared_distance(const Vec3 &w, const Vec3 &u, const Vec3 &v,
                                          double first_parameter, double second_parameter)
        {
            return (w + first_parameter * u - second_parameter * v).squaredNorm();
        }
    } // namespace

    SegmentDistanceEstimate estimate_segment_distance(const Vec3 &a, const Vec3 &b, const Vec3 &c,
                                                      const Vec3 &d)
    {
        // The constrained quadratic attains its minimum at a boundary candidate or an interior
        // stationary point. Check all four boundaries even for parallel segments.
        const Vec3 u = b - a;
        const Vec3 v = d - c;
        const Vec3 w = a - c;
        const double aa = u.dot(u);
        const double bb = u.dot(v);
        const double cc = v.dot(v);
        const double dd = u.dot(w);
        const double ee = v.dot(w);
        // The cross product norm suffers less cancellation than aa*cc-bb^2 near parallelism.
        // FMA rounds the product difference once and avoids an extra Eigen/Geometry dependency.
        const double cross_x = std::fma(u.y(), v.z(), -u.z() * v.y());
        const double cross_y = std::fma(u.z(), v.x(), -u.x() * v.z());
        const double cross_z = std::fma(u.x(), v.y(), -u.y() * v.x());
        const double determinant =
            std::fma(cross_x, cross_x, std::fma(cross_y, cross_y, cross_z * cross_z));
        const double gram_scale = aa * cc;
        const double relative_determinant = gram_scale > 0.0 ? determinant / gram_scale : 1.0;
        const bool near_parallel =
            gram_scale > 0.0 && relative_determinant <= relative_parallel_tolerance;

        double squared_distance = std::min(
            {point_segment_squared_distance(a, c, d), point_segment_squared_distance(b, c, d),
             point_segment_squared_distance(c, a, b), point_segment_squared_distance(d, a, b)});

        if (determinant > 0.0)
        {
            const double first_parameter = std::fma(bb, ee, -cc * dd) / determinant;
            const double second_parameter = std::fma(aa, ee, -bb * dd) / determinant;
            if (first_parameter >= 0.0 && first_parameter <= 1.0 && second_parameter >= 0.0 &&
                second_parameter <= 1.0)
            {
                squared_distance =
                    std::min(squared_distance, candidate_squared_distance(w, u, v, first_parameter,
                                                                          second_parameter));
            }
        }

        // Clamp only negative roundoff. An absolute cutoff would erase small positive distances.
        squared_distance = std::max(0.0, squared_distance);
        const double distance = std::sqrt(squared_distance);

        // Scale the rounding margin with the geometry to keep the test independent of units.
        const double geometric_scale =
            std::max({u.norm(), v.norm(), w.norm(), (b - c).norm(), (a - d).norm(),
                      std::numeric_limits<double>::min()});
        if (near_parallel)
        {
            // Replace cd with a segment parallel to u. Corresponding points move by at most
            // |v-v_parallel|. Subtract that displacement from the proxy distance for a lower bound.
            if (!(aa > 0.0))
            {
                return {.distance = distance, .lower_bound = 0.0, .near_parallel = true};
            }
            const Vec3 parallel_direction = (bb / aa) * u;
            const Vec3 surrogate_end = c + parallel_direction;
            const double surrogate_squared =
                std::min({point_segment_squared_distance(a, c, surrogate_end),
                          point_segment_squared_distance(b, c, surrogate_end),
                          point_segment_squared_distance(c, a, b),
                          point_segment_squared_distance(surrogate_end, a, b)});
            const double surrogate_distance = std::sqrt(std::max(0.0, surrogate_squared));
            const double approximation_error = (v - parallel_direction).norm();
            const double allowance =
                256.0 * std::numeric_limits<double>::epsilon() * geometric_scale;
            return {.distance = distance,
                    .lower_bound =
                        std::max(0.0, surrogate_distance - approximation_error - allowance),
                    .near_parallel = true};
        }
        // For a nonsingular system, subtract a margin proportional to its condition number. The
        // guard uses only the bound.
        const double conditioning = gram_scale > 0.0 ? std::max(relative_determinant, 1e-15) : 1.0;
        const double roundoff_allowance =
            128.0 * std::numeric_limits<double>::epsilon() * geometric_scale / conditioning;
        return {.distance = distance,
                .lower_bound = std::max(0.0, distance - roundoff_allowance),
                .near_parallel = false};
    }

    double segment_distance(const Vec3 &a, const Vec3 &b, const Vec3 &c, const Vec3 &d)
    {
        return estimate_segment_distance(a, b, c, d).distance;
    }

} // namespace phk::flow
