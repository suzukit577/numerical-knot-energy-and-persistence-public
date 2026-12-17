// Evaluate Scholtes’ equation (2) on equilateral polygons.
// Use the identity with the exponent-two Fukuhara-type energy for the constrained gradient.

#include "scholtes_mobius_energy.hpp"

#include "closed_polygon.hpp"
#include "fukuhara_energy.hpp"

#include <algorithm>
#include <limits>

namespace phk::flow
{

    ScholtesMobiusEnergy::ScholtesMobiusEnergy(double edge_length) : edge_length_(edge_length) {}

    double ScholtesMobiusEnergy::value(const ClosedPolygon &polygon) const
    {
        const double edge_squared = edge_length_ * edge_length_;
        const std::vector<Vec3> &vertices = polygon.vertices();
        double result = 0.0;
        for (std::size_t i = 0; i < polygon.size(); ++i)
        {
            for (std::size_t j = i + 1; j < polygon.size(); ++j)
            {
                const double chord_squared = (vertices[i] - vertices[j]).squaredNorm();
                if (!(chord_squared > 1e-30))
                {
                    return std::numeric_limits<double>::infinity();
                }
                const std::size_t separation = j - i;
                const std::size_t short_arc = std::min(separation, polygon.size() - separation);
                const double intrinsic_index = static_cast<double>(short_arc);
                // Double the unordered sum to recover the ordered double sum in the paper.
                result +=
                    2.0 * edge_squared / chord_squared - 2.0 / (intrinsic_index * intrinsic_index);
            }
        }
        return result;
    }

    bool ScholtesMobiusEnergy::ambient_edge_gradient(const ClosedPolygon &polygon,
                                                     EdgeVector &gradient) const
    {
        // At fixed edge length E_disc = 4 h^2 E_{N,2} - C_N. Since C_N is independent
        // of shape, a positive multiple of the same ambient gradient suffices.
        const FukuharaEnergy quadratic_part(2.0);
        if (!quadratic_part.ambient_edge_gradient(polygon, gradient))
        {
            return false;
        }
        const double scale = 4.0 * edge_length_ * edge_length_;
        for (Vec3 &value : gradient)
        {
            value *= scale;
        }
        return true;
    }

} // namespace phk::flow
