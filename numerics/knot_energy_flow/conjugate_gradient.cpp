// Compute Polak–Ribière+ directions with projection transport and Armijo line search.
// Restart along the negative gradient when history fails to give a descent direction.

#include "conjugate_gradient.hpp"

#include "closed_polygon.hpp"
#include "differentiable_energy.hpp"
#include "polygon_manifold.hpp"
#include "topology_guard.hpp"

#include <algorithm>
#include <cmath>
#include <utility>

namespace phk::flow
{

    RiemannianConjugateGradient::RiemannianConjugateGradient(
        const DifferentiableEnergy &energy, const EquilateralPolygonManifold &manifold,
        const TopologyGuard &topology_guard, double edge_length, OptimizerSettings settings)
        : OptimizerBase(energy, manifold, topology_guard, edge_length, settings)
    {
    }

    StepResult RiemannianConjugateGradient::advance(ClosedPolygon &polygon)
    {
        StepResult result;
        result.gradient_evaluations = 1;
        EdgeVector gradient;
        if (!riemannian_gradient(polygon, gradient))
        {
            has_history_ = false;
            result.status = OptimizationStatus::invalid_gradient;
            return result;
        }
        const double norm = vector_norm(gradient);
        if (!std::isfinite(norm))
        {
            has_history_ = false;
            result.status = OptimizationStatus::invalid_gradient;
            return result;
        }
        if (gradient_converged(norm))
        {
            result.status = OptimizationStatus::gradient_tolerance;
            return result;
        }

        EdgeVector direction = gradient;
        for (Vec3 &value : direction)
        {
            value = -value;
        }
        if (has_history_)
        {
            EdgeVector transported_gradient;
            EdgeVector transported_direction;
            // Transport vectors to the current tangent space by projection before adding them.
            if (manifold_.project_tangent(polygon, previous_gradient_, transported_gradient) &&
                manifold_.project_tangent(polygon, previous_direction_, transported_direction))
            {
                EdgeVector gradient_difference = gradient;
                for (std::size_t edge = 0; edge < gradient.size(); ++edge)
                {
                    gradient_difference[edge] -= transported_gradient[edge];
                }
                const double denominator = inner_product(previous_gradient_, previous_gradient_);
                const double numerator = inner_product(gradient, gradient_difference);
                // PR+ clips negative coefficients to zero, restarting with steepest descent.
                const double beta = denominator > 0.0 && std::isfinite(numerator)
                                        ? std::max(0.0, numerator / denominator)
                                        : 0.0;
                for (std::size_t edge = 0; edge < direction.size(); ++edge)
                {
                    direction[edge] += beta * transported_direction[edge];
                }
            }
        }

        double directional_derivative = inner_product(gradient, direction);
        if (!std::isfinite(directional_derivative) || !(directional_derivative < 0.0))
        {
            // Curvature or roundoff can still prevent descent. Discard the history in that case.
            direction = gradient;
            for (Vec3 &value : direction)
            {
                value = -value;
            }
            directional_derivative = -inner_product(gradient, gradient);
            has_history_ = false;
        }
        const double maximum = max_vector_norm(direction);
        if (!(maximum > 0.0) || !std::isfinite(maximum))
        {
            has_history_ = false;
            result.status = OptimizationStatus::invalid_direction;
            return result;
        }

        // Scale by the largest edge component to enforce the initial displacement cap on every
        // edge.
        double step_size = settings_.initial_displacement_fraction * edge_length_ / maximum;
        const double current_energy = energy_.value(polygon);
        ++result.energy_evaluations;
        for (std::size_t attempt = 0; attempt < settings_.max_backtracking_attempts; ++attempt)
        {
            ClosedPolygon candidate = polygon;
            TransitionSafety safety;
            RetractionStatistics retraction_statistics;
            ++result.retraction_attempts;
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
                // Test Armijo decrease against the first-order model along the retraction.
                const double threshold =
                    current_energy + settings_.armijo_constant * step_size * directional_derivative;
                if (std::isfinite(candidate_energy) && candidate_energy <= threshold)
                {
                    // Keep the old tangent vectors for transport to the next base point.
                    previous_gradient_ = gradient;
                    previous_direction_ = direction;
                    has_history_ = true;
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
            // Shrink the trial step along the same direction until the local model applies.
            step_size *= 0.5;
        }

        has_history_ = false;
        result.status = OptimizationStatus::step_rejected;
        return result;
    }

} // namespace phk::flow
