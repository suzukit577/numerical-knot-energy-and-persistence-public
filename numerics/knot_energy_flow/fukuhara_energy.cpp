// Compute the Fukuhara-type inverse-power sum and ambient gradient in edge coordinates.
// Other modules set the scale, project gradients and choose steps.

#include "fukuhara_energy.hpp"

#include "closed_polygon.hpp"

#include <cmath>
#include <limits>

namespace phk::flow
{

    FukuharaEnergy::FukuharaEnergy(double exponent) : exponent_(exponent) {}

    double FukuharaEnergy::value(const ClosedPolygon &polygon) const
    {
        double result = 0.0;
        const std::vector<Vec3> &vertices = polygon.vertices();
        for (std::size_t i = 0; i < polygon.size(); ++i)
        {
            for (std::size_t j = i + 1; j < polygon.size(); ++j)
            {
                const double distance_squared = (vertices[i] - vertices[j]).squaredNorm();
                if (!(distance_squared > 1e-30))
                {
                    // Report collisions as singularities instead of substituting a large finite
                    // value.
                    return std::numeric_limits<double>::infinity();
                }
                result += std::pow(distance_squared, -0.5 * exponent_) / exponent_;
            }
        }
        return result;
    }

    bool FukuharaEnergy::ambient_edge_gradient(const ClosedPolygon &polygon,
                                               EdgeVector &gradient) const
    {
        const std::vector<Vec3> &vertices = polygon.vertices();
        std::vector<Vec3> vertex_gradient(polygon.size(), Vec3::Zero());
        for (std::size_t i = 0; i < polygon.size(); ++i)
        {
            for (std::size_t j = i + 1; j < polygon.size(); ++j)
            {
                const Vec3 difference = vertices[j] - vertices[i];
                const double distance_squared = difference.squaredNorm();
                if (!(distance_squared > 1e-30))
                {
                    return false;
                }
                const Vec3 contribution =
                    difference * std::pow(distance_squared, -0.5 * (exponent_ + 2.0));
                vertex_gradient[i] += contribution;
                vertex_gradient[j] -= contribution;
            }
        }

        // Apply the chain rule with vertex zero at the origin. The final edge moves
        // no other vertex, so the last ambient gradient component vanishes.
        gradient.assign(polygon.size(), Vec3::Zero());
        Vec3 suffix = Vec3::Zero();
        for (std::size_t i = polygon.size() - 1; i > 0; --i)
        {
            suffix += vertex_gradient[i];
            gradient[i - 1] = suffix;
        }
        return true;
    }

} // namespace phk::flow
