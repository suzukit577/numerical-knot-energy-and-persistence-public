// Apply an upper triangular linear map with positive determinant to a closed polygon.
// Normalize the resulting length to one and report the determinant including that scaling.

#include "linear_deformation.hpp"

#include <cmath>
#include <utility>
#include <vector>

namespace phk::flow
{
    namespace
    {
        std::vector<Vec3> centered_vertices(const ClosedPolygon &polygon)
        {
            std::vector<Vec3> vertices = polygon.vertices();
            Vec3 centroid = Vec3::Zero();
            for (const Vec3 &vertex : vertices)
            {
                centroid += vertex;
            }
            centroid /= static_cast<double>(vertices.size());
            for (Vec3 &vertex : vertices)
            {
                vertex -= centroid;
            }
            return vertices;
        }

        Vec3 apply_positive_map(const Vec3 &point, double parameter)
        {
            // The product of the diagonal entries is exp(0.30 * parameter).
            const double dx = std::exp(0.55 * parameter);
            const double dy = std::exp(-0.40 * parameter);
            const double dz = std::exp(0.15 * parameter);
            return {
                dx * point.x() + 0.55 * parameter * dy * point.y(),
                dy * point.y() + 0.35 * parameter * dz * point.z(),
                dz * point.z(),
            };
        }
    } // namespace

    PositiveLinearDeformation::PositiveLinearDeformation(ClosedPolygon base_polygon)
        : centered_base_(centered_vertices(base_polygon))
    {
    }

    LinearDeformationFrame PositiveLinearDeformation::at(double parameter) const
    {
        std::vector<Vec3> transformed;
        transformed.reserve(centered_base_.size());
        for (const Vec3 &vertex : centered_base_.vertices())
        {
            transformed.push_back(apply_positive_map(vertex, parameter));
        }

        // A linear map preserves a zero centroid in exact arithmetic. Recenter before output
        // to prevent summation errors from carrying over between frames.
        ClosedPolygon centered(centered_vertices(ClosedPolygon(std::move(transformed))));
        const double scale = 1.0 / centered.length();
        std::vector<Vec3> normalized = centered.vertices();
        for (Vec3 &vertex : normalized)
        {
            vertex *= scale;
        }

        // Uniform scaling in three dimensions multiplies the determinant by scale^3.
        const double determinant = std::exp(0.30 * parameter) * scale * scale * scale;
        return {ClosedPolygon(std::move(normalized)), determinant};
    }

} // namespace phk::flow
