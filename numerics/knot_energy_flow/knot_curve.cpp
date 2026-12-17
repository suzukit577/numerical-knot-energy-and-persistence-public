// Define the parametrizations of built-in initial curves.
// Later stages sample the curves, equalize edges and monitor crossings.

#include "knot_curve.hpp"

#include <cmath>
#include <numeric>

namespace phk::flow
{

    KnotCurve::KnotCurve(Kind kind, std::size_t p, std::size_t q) : kind_(kind), p_(p), q_(q) {}

    std::optional<KnotCurve> KnotCurve::from_name(std::string_view name)
    {
        if (name == "unknot")
        {
            return KnotCurve(Kind::circle, 0, 0);
        }
        if (name == "trefoil")
        {
            return torus(2, 3);
        }
        if (name == "cinquefoil")
        {
            return torus(2, 5);
        }
        if (name == "septfoil")
        {
            return torus(2, 7);
        }
        if (name == "torus-3-4")
        {
            return torus(3, 4);
        }
        if (name == "figure-eight")
        {
            return KnotCurve(Kind::figure_eight, 0, 0);
        }
        return std::nullopt;
    }

    std::optional<KnotCurve> KnotCurve::torus(std::size_t p, std::size_t q)
    {
        // Noncoprime p and q give a torus link with multiple components.
        // Only single-component knots are supported.
        if (p < 2 || q < 2 || p > 32 || q > 32 || std::gcd(p, q) != 1)
        {
            return std::nullopt;
        }
        return KnotCurve(Kind::torus, p, q);
    }

    Vec3 KnotCurve::point(double parameter) const
    {
        // The formulas specify the intended starting type. The guard monitors the polygon
        // during descent without identifying its initial knot type independently.
        if (kind_ == Kind::circle)
        {
            // The circle represents the unknot. Length normalization removes its radius.
            return {std::cos(parameter), std::sin(parameter), 0.0};
        }
        if (kind_ == Kind::torus)
        {
            const double p = static_cast<double>(p_);
            const double q = static_cast<double>(q_);
            return {(2.0 + std::cos(q * parameter)) * std::cos(p * parameter),
                    (2.0 + std::cos(q * parameter)) * std::sin(p * parameter),
                    std::sin(q * parameter)};
        }
        return {(2.0 + std::cos(2.0 * parameter)) * std::cos(3.0 * parameter),
                (2.0 + std::cos(2.0 * parameter)) * std::sin(3.0 * parameter),
                std::sin(4.0 * parameter)};
    }

} // namespace phk::flow
