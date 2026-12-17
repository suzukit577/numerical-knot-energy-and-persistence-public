// Generate projected gradient trials under two step rules.
// Only backtracking requires a decrease. Fixed steps provide a baseline.

#include "projected_gradient_descent.hpp"

#include "closed_polygon.hpp"
#include "differentiable_energy.hpp"
#include "polygon_manifold.hpp"
#include "topology_guard.hpp"

#include <cmath>
#include <utility>

namespace phk::flow
{

    ProjectedGradientDescent::ProjectedGradientDescent(const DifferentiableEnergy &energy,
                                                       const EquilateralPolygonManifold &manifold,
                                                       const TopologyGuard &topology_guard,
                                                       double edge_length,
                                                       OptimizerSettings settings)
        : OptimizerBase(energy, manifold, topology_guard, edge_length, settings)
    {
    }

    StepResult ProjectedGradientDescent::advance(ClosedPolygon &polygon)
    {
        StepResult result;
        result.gradient_evaluations = 1;
        EdgeVector gradient;
        if (!riemannian_gradient(polygon, gradient))
        {
            result.status = OptimizationStatus::invalid_gradient;
            return result;
        }
        const double norm = vector_norm(gradient);
        const double maximum = max_vector_norm(gradient);
        if (!std::isfinite(norm) || !std::isfinite(maximum))
        {
            result.status = OptimizationStatus::invalid_gradient;
            return result;
        }
        // Use first-order stationarity on the manifold to test convergence.
        if (gradient_converged(norm))
        {
            result.status = OptimizationStatus::gradient_tolerance;
            return result;
        }
        if (!(maximum > 0.0))
        {
            result.status = OptimizationStatus::invalid_gradient;
            return result;
        }

        EdgeVector direction = gradient;
        for (Vec3 &value : direction)
        {
            value = -value;
        }
        // Start backtracking with the largest edge displacement at a fixed fraction of edge length.
        // Use the fixed step verbatim to preserve the historical comparison.
        double step_size = settings_.step_rule == StepRule::fixed
                               ? settings_.fixed_step_size
                               : settings_.initial_displacement_fraction * edge_length_ / maximum;
        const std::size_t attempts =
            settings_.step_rule == StepRule::fixed ? 1 : settings_.max_backtracking_attempts;
        const double current_energy = energy_.value(polygon);
        ++result.energy_evaluations;
        for (std::size_t attempt = 0; attempt < attempts; ++attempt)
        {
            ClosedPolygon candidate = polygon;
            TransitionSafety safety;
            RetractionStatistics retraction_statistics;
            ++result.retraction_attempts;
            // Check constraints and a sufficient condition for ambient isotopy before evaluating
            // energy.
            const CandidateStatus candidate_status = check_candidate(
                polygon, direction, step_size, candidate, safety, retraction_statistics);
            result.retraction_newton_iterations += retraction_statistics.newton_iterations;
            if (candidate_status == CandidateStatus::retraction_failed)
            {
                ++result.rejected_by_retraction;
            }
            else
            {
                ++result.guard_checks;
            }
            if (candidate_status == CandidateStatus::guard_rejected)
            {
                ++result.rejected_by_guard;
            }
            if (candidate_status == CandidateStatus::accepted)
            {
                const double candidate_energy = energy_.value(candidate);
                ++result.energy_evaluations;
                // The thesis baseline requires only finiteness and geometric safety at a fixed
                // step.
                const bool energy_accepted = settings_.step_rule == StepRule::fixed
                                                 ? std::isfinite(candidate_energy)
                                                 : candidate_energy < current_energy;
                if (energy_accepted)
                {
                    polygon = std::move(candidate);
                    result.accepted = true;
                    result.status = OptimizationStatus::running;
                    result.step_size = step_size;
                    result.max_displacement = safety.max_vertex_displacement;
                    result.transition_clearance_lower_bound = safety.clearance_lower_bound;
                    return result;
                }
                ++result.rejected_by_energy;
            }
            if (settings_.step_rule == StepRule::backtracking)
            {
                // Halving the step after a failed trial preserves the descent direction.
                step_size *= 0.5;
            }
        }
        result.status = OptimizationStatus::step_rejected;
        return result;
    }

} // namespace phk::flow
