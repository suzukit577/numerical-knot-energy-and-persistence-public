// Project onto the tangent space, retract locally and equalize edges initially.
// Keeping objectives and acceptance rules separate makes residuals independently testable.

#include "polygon_manifold.hpp"

#include "closed_polygon.hpp"

#include <Eigen/LU>

#include <algorithm>
#include <cmath>

namespace
{
    bool evaluate_closure(const phk::flow::EdgeVector &trial_edges, double edge_length,
                          const phk::flow::Vec3 &multiplier, phk::flow::EdgeVector &projected_edges,
                          phk::flow::Vec3 &closure_residual, Eigen::Matrix3d &jacobian)
    {
        // Map trial edges to ell(a_i-lambda)/|a_i-lambda| and sum them for the closure residual.
        // One shared 3D multiplier keeps the Newton system small for any edge count.
        projected_edges.resize(trial_edges.size());
        closure_residual = phk::flow::Vec3::Zero();
        jacobian = Eigen::Matrix3d::Zero();
        for (std::size_t i = 0; i < trial_edges.size(); ++i)
        {
            const phk::flow::Vec3 shifted = trial_edges[i] - multiplier;
            const double norm = shifted.norm();
            if (!(norm > 1e-15) || !std::isfinite(norm))
            {
                return false;
            }
            const phk::flow::Vec3 unit = shifted / norm;
            projected_edges[i] = edge_length * unit;
            closure_residual += projected_edges[i];
            // Differentiate with respect to the multiplier. A 3D solve restores closure for all
            // edges.
            jacobian -=
                (edge_length / norm) * (Eigen::Matrix3d::Identity() - unit * unit.transpose());
        }
        return closure_residual.allFinite() && jacobian.allFinite();
    }
} // namespace

namespace phk::flow
{

    EquilateralPolygonManifold::EquilateralPolygonManifold(double edge_length)
        : edge_length_(edge_length)
    {
    }

    bool EquilateralPolygonManifold::project_tangent(const ClosedPolygon &polygon,
                                                     const EdgeVector &ambient,
                                                     EdgeVector &tangent) const
    {
        if (ambient.size() != polygon.size())
        {
            return false;
        }
        const EdgeVector edges = polygon.edges();
        // Solve for the common multiplier so removing edge-normal components leaves a zero sum.
        Eigen::Matrix3d multiplier_matrix =
            static_cast<double>(polygon.size()) * Eigen::Matrix3d::Identity();
        Vec3 right_hand_side = Vec3::Zero();
        for (std::size_t i = 0; i < polygon.size(); ++i)
        {
            if (!(edges[i].norm() > 1e-15))
            {
                return false;
            }
            const Vec3 unit = edges[i].normalized();
            const Eigen::Matrix3d normal = unit * unit.transpose();
            multiplier_matrix -= normal;
            right_hand_side += (Eigen::Matrix3d::Identity() - normal) * ambient[i];
        }

        // The system is regular for noncollinear configurations. FullPivLU rejects singular cases
        // before an indeterminate projection reaches the optimizer.
        const Eigen::FullPivLU<Eigen::Matrix3d> decomposition(multiplier_matrix);
        if (!decomposition.isInvertible())
        {
            return false;
        }
        const Vec3 multiplier = decomposition.solve(right_hand_side);
        tangent.resize(polygon.size());
        for (std::size_t i = 0; i < polygon.size(); ++i)
        {
            const Vec3 unit = edges[i].normalized();
            const Vec3 shifted = ambient[i] - multiplier;
            tangent[i] = shifted - unit * unit.dot(shifted);
        }
        return true;
    }

    bool EquilateralPolygonManifold::retract(const ClosedPolygon &polygon,
                                             const EdgeVector &direction, double step_size,
                                             ClosedPolygon &candidate,
                                             RetractionStatistics *statistics) const
    {
        if (statistics != nullptr)
        {
            *statistics = {};
        }
        if (direction.size() != polygon.size())
        {
            return false;
        }
        if (step_size == 0.0)
        {
            // Keep R_e(0)=e exact in floating point by avoiding a needless Newton solve.
            candidate = polygon;
            return true;
        }
        EdgeVector trial_edges = polygon.edges();
        for (std::size_t i = 0; i < trial_edges.size(); ++i)
        {
            // A finite tangent step can leave the manifold. Restore both constraints below.
            trial_edges[i] += step_size * direction[i];
        }

        // Zero selects the local branch through the original polygon for sufficiently small steps.
        Vec3 multiplier = Vec3::Zero();
        EdgeVector projected_edges;
        Vec3 residual = Vec3::Zero();
        Eigen::Matrix3d jacobian = Eigen::Matrix3d::Zero();
        constexpr std::size_t max_newton_iterations = 32;
        constexpr std::size_t max_damping_attempts = 20;
        // Scale closure tolerance by edge length for a dimensionless relative precision.
        const double tolerance = 1e-12 * edge_length_;
        for (std::size_t iteration = 0; iteration < max_newton_iterations; ++iteration)
        {
            if (statistics != nullptr)
            {
                ++statistics->newton_iterations;
            }
            if (!evaluate_closure(trial_edges, edge_length_, multiplier, projected_edges, residual,
                                  jacobian))
            {
                return false;
            }
            if (residual.norm() <= tolerance)
            {
                candidate = ClosedPolygon::from_edges(projected_edges);
                // Check both length and closure again after reconstructing vertices.
                return constraint_error(candidate) <= 2.0 * tolerance;
            }

            const Eigen::FullPivLU<Eigen::Matrix3d> decomposition(jacobian);
            if (!decomposition.isInvertible())
            {
                return false;
            }
            // Solve J delta = -F to drive closure_residual toward zero.
            const Vec3 newton_step = decomposition.solve(-residual);
            if (!newton_step.allFinite())
            {
                return false;
            }

            // Damp the Newton step until the residual decreases, even for large trials.
            const double current_norm = residual.norm();
            bool improved = false;
            double damping = 1.0;
            for (std::size_t attempt = 0; attempt < max_damping_attempts; ++attempt)
            {
                EdgeVector damped_edges;
                Vec3 damped_residual = Vec3::Zero();
                Eigen::Matrix3d damped_jacobian = Eigen::Matrix3d::Zero();
                const Vec3 candidate_multiplier = multiplier + damping * newton_step;
                if (evaluate_closure(trial_edges, edge_length_, candidate_multiplier, damped_edges,
                                     damped_residual, damped_jacobian) &&
                    damped_residual.norm() < current_norm)
                {
                    multiplier = candidate_multiplier;
                    improved = true;
                    break;
                }
                damping *= 0.5;
            }
            if (!improved)
            {
                return false;
            }
        }
        return false;
    }

    double EquilateralPolygonManifold::constraint_error(const ClosedPolygon &polygon) const
    {
        // ClosedPolygon enforces closure by construction. Use maximum edge length error here.
        return polygon.max_edge_error(edge_length_);
    }

    bool EquilateralPolygonManifold::improve_feasibility(const ClosedPolygon &polygon,
                                                         ClosedPolygon &candidate) const
    {
        // Large initial corrections require a different iteration from the local retraction.
        EdgeVector edges = polygon.edges();
        if (!project_constraints_once(edges))
        {
            return false;
        }
        candidate = ClosedPolygon::from_edges(edges);
        return true;
    }

    double EquilateralPolygonManifold::edge_length() const
    {
        return edge_length_;
    }

    bool EquilateralPolygonManifold::project_constraints_once(EdgeVector &edges) const
    {
        // Alternate between the edge length spheres and the affine closure subspace.
        // Use this only for initialization. Optimization needs a first-order retraction.
        for (Vec3 &edge : edges)
        {
            const double norm = edge.norm();
            if (!(norm > 1e-15))
            {
                return false;
            }
            edge *= edge_length_ / norm;
        }
        Vec3 mean = Vec3::Zero();
        for (const Vec3 &edge : edges)
        {
            mean += edge;
        }
        mean /= static_cast<double>(edges.size());
        for (Vec3 &edge : edges)
        {
            edge -= mean;
        }
        return true;
    }

} // namespace phk::flow
