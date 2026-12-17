// Use arclength samples and Kabsch alignment to compute RMS distance independently of labels.
// Allow proper rotations only. Reflections could identify mirror images.

#include "shape_distance.hpp"

#include <Eigen/LU>
#include <Eigen/SVD>

#include <cmath>
#include <limits>

namespace phk::flow
{
    namespace
    {
        std::vector<Vec3> centered_vertices(const ClosedPolygon &polygon)
        {
            Vec3 center = Vec3::Zero();
            for (const Vec3 &vertex : polygon.vertices())
            {
                center += vertex;
            }
            center /= static_cast<double>(polygon.size());
            std::vector<Vec3> result;
            result.reserve(polygon.size());
            for (const Vec3 &vertex : polygon.vertices())
            {
                result.push_back(vertex - center);
            }
            return result;
        }

        double aligned_rms(const std::vector<Vec3> &first, const std::vector<Vec3> &second,
                           std::size_t shift, bool reversed)
        {
            Eigen::Matrix3d covariance = Eigen::Matrix3d::Zero();
            for (std::size_t index = 0; index < first.size(); ++index)
            {
                const std::size_t second_index = reversed
                                                     ? (shift + first.size() - index) % first.size()
                                                     : (shift + index) % first.size();
                covariance += first[index] * second[second_index].transpose();
            }
            const Eigen::JacobiSVD<Eigen::Matrix3d> svd(covariance,
                                                        Eigen::ComputeFullU | Eigen::ComputeFullV);
            Eigen::Matrix3d orientation = Eigen::Matrix3d::Identity();
            orientation(2, 2) =
                (svd.matrixV() * svd.matrixU().transpose()).determinant() < 0.0 ? -1.0 : 1.0;
            const Eigen::Matrix3d rotation =
                svd.matrixV() * orientation * svd.matrixU().transpose();

            double squared_distance = 0.0;
            for (std::size_t index = 0; index < first.size(); ++index)
            {
                const std::size_t second_index = reversed
                                                     ? (shift + first.size() - index) % first.size()
                                                     : (shift + index) % first.size();
                squared_distance += (rotation * first[index] - second[second_index]).squaredNorm();
            }
            return std::sqrt(squared_distance / static_cast<double>(first.size()));
        }
    } // namespace

    std::optional<ShapeDistanceResult> procrustes_shape_distance(const ClosedPolygon &first,
                                                                 const ClosedPolygon &second,
                                                                 std::size_t sample_count)
    {
        const auto normalized_first = first.normalized(1.0);
        const auto normalized_second = second.normalized(1.0);
        if (!normalized_first || !normalized_second)
        {
            return std::nullopt;
        }
        const auto sampled_first = normalized_first->resampled_by_arclength(sample_count);
        const auto sampled_second = normalized_second->resampled_by_arclength(sample_count);
        if (!sampled_first || !sampled_second)
        {
            return std::nullopt;
        }

        const std::vector<Vec3> first_vertices = centered_vertices(*sampled_first);
        const std::vector<Vec3> second_vertices = centered_vertices(*sampled_second);
        ShapeDistanceResult best{std::numeric_limits<double>::infinity(), 0, false};
        for (const bool reversed : {false, true})
        {
            for (std::size_t shift = 0; shift < sample_count; ++shift)
            {
                const double rms = aligned_rms(first_vertices, second_vertices, shift, reversed);
                if (rms < best.rms_distance)
                {
                    best = {rms, shift, reversed};
                }
            }
        }
        return std::isfinite(best.rms_distance) ? std::optional(best) : std::nullopt;
    }

} // namespace phk::flow
