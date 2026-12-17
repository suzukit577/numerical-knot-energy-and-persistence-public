// Implement Gaussian tangent proposals, Metropolis acceptance and geometric cooling.
// Include the seed in the settings to reproduce runs from the same input.

#include "simulated_annealing.hpp"

#include "closed_polygon.hpp"
#include "differentiable_energy.hpp"
#include "polygon_manifold.hpp"
#include "topology_guard.hpp"

#include <algorithm>
#include <cmath>
#include <numbers>
#include <utility>
#include <vector>

namespace phk::flow
{

    SimulatedAnnealing::SimulatedAnnealing(const DifferentiableEnergy &energy,
                                           const EquilateralPolygonManifold &manifold,
                                           const TopologyGuard &topology_guard, double edge_length,
                                           OptimizerSettings settings)
        : OptimizerBase(energy, manifold, topology_guard, edge_length, settings),
          generator_(settings.random_seed), temperature_(settings.initial_temperature)
    {
    }

    StepResult SimulatedAnnealing::advance(ClosedPolygon &polygon)
    {
        StepResult result;
        calibrate_temperature(polygon, result);
        // Check for termination before drawing any more random numbers.
        if (!(temperature_ > settings_.minimum_temperature))
        {
            result.status = OptimizationStatus::temperature_floor;
            result.temperature = temperature_;
            return result;
        }
        const double proposal_temperature = temperature_;

        EdgeVector direction;
        if (!proposal_direction(polygon, direction))
        {
            result.status = OptimizationStatus::invalid_direction;
            result.temperature = proposal_temperature;
            return result;
        }
        const double maximum = max_vector_norm(direction);
        if (!(maximum > 0.0) || !std::isfinite(maximum))
        {
            result.status = OptimizationStatus::invalid_direction;
            result.temperature = proposal_temperature;
            return result;
        }
        // Remove the raw Gaussian scale so proposal width is relative to edge length.
        const double step_size = settings_.annealing_displacement_fraction * edge_length_ / maximum;

        ClosedPolygon candidate = polygon;
        TransitionSafety safety;
        RetractionStatistics retraction_statistics;
        ++result.retraction_attempts;
        const CandidateStatus candidate_status = check_candidate(
            polygon, direction, step_size, candidate, safety, retraction_statistics);
        result.retraction_newton_iterations += retraction_statistics.newton_iterations;
        if (candidate_status != CandidateStatus::accepted)
        {
            if (candidate_status == CandidateStatus::retraction_failed)
            {
                ++result.rejected_by_retraction;
            }
            else
            {
                ++result.guard_checks;
                ++result.rejected_by_guard;
            }
            // Count infeasible and unsafe proposals as Markov steps when advancing the temperature.
            cool();
            result.status = OptimizationStatus::running;
            result.step_size = step_size;
            result.temperature = proposal_temperature;
            return result;
        }
        ++result.guard_checks;

        const double current_energy = energy_.value(polygon);
        const double candidate_energy = energy_.value(candidate);
        result.energy_evaluations += 2;
        const double difference = candidate_energy - current_energy;
        // Always accept downhill moves. Use the current temperature for uphill acceptance.
        const double acceptance_probability =
            difference <= 0.0 ? 1.0 : std::exp(-difference / proposal_temperature);
        const bool accepted = std::isfinite(candidate_energy) &&
                              (difference <= 0.0 || uniform_unit() < acceptance_probability);
        if (accepted)
        {
            polygon = std::move(candidate);
        }
        else
        {
            ++result.rejected_by_energy;
        }
        cool();
        result.accepted = accepted;
        result.status = OptimizationStatus::running;
        result.step_size = step_size;
        result.max_displacement = safety.max_vertex_displacement;
        result.transition_clearance_lower_bound = safety.clearance_lower_bound;
        result.temperature = proposal_temperature;
        return result;
    }

    void SimulatedAnnealing::cool()
    {
        // Count proposals so the temperature falls even when many moves are rejected.
        temperature_ =
            std::max(settings_.minimum_temperature, temperature_ * settings_.cooling_rate);
    }

    bool SimulatedAnnealing::proposal_direction(const ClosedPolygon &polygon, EdgeVector &direction)
    {
        EdgeVector ambient(polygon.size(), Vec3::Zero());
        for (Vec3 &value : ambient)
        {
            // Draw coordinates in a fixed order independent of argument evaluation order.
            const double x = standard_normal();
            const double y = standard_normal();
            const double z = standard_normal();
            value = Vec3(x, y, z);
        }
        // Project independent Gaussian samples to satisfy closure and length constraints to first
        // order.
        return manifold_.project_tangent(polygon, ambient, direction);
    }

    void SimulatedAnnealing::calibrate_temperature(const ClosedPolygon &polygon, StepResult &result)
    {
        if (temperature_calibrated_)
        {
            return;
        }
        temperature_calibrated_ = true;
        if (!(settings_.initial_temperature_scale > 0.0))
        {
            return;
        }

        constexpr std::size_t calibration_proposals = 16;
        std::vector<double> differences;
        differences.reserve(calibration_proposals);
        const double current_energy = energy_.value(polygon);
        ++result.energy_evaluations;
        for (std::size_t sample = 0; sample < calibration_proposals; ++sample)
        {
            EdgeVector direction;
            if (!proposal_direction(polygon, direction))
            {
                continue;
            }
            const double maximum = max_vector_norm(direction);
            if (!(maximum > 0.0) || !std::isfinite(maximum))
            {
                continue;
            }
            const double step_size =
                settings_.annealing_displacement_fraction * edge_length_ / maximum;
            ClosedPolygon candidate = polygon;
            TransitionSafety safety;
            RetractionStatistics retraction_statistics;
            ++result.retraction_attempts;
            const CandidateStatus status = check_candidate(polygon, direction, step_size, candidate,
                                                           safety, retraction_statistics);
            result.retraction_newton_iterations += retraction_statistics.newton_iterations;
            if (status == CandidateStatus::retraction_failed)
            {
                continue;
            }
            ++result.guard_checks;
            if (status == CandidateStatus::guard_rejected)
            {
                continue;
            }
            const double candidate_energy = energy_.value(candidate);
            ++result.energy_evaluations;
            if (std::isfinite(candidate_energy))
            {
                differences.push_back(std::abs(candidate_energy - current_energy));
            }
        }
        if (differences.empty())
        {
            // Use the configured absolute temperature if all pilot proposals fail.
            return;
        }
        const std::size_t upper_index = differences.size() / 2;
        const auto upper = differences.begin() + static_cast<std::ptrdiff_t>(upper_index);
        std::nth_element(differences.begin(), upper, differences.end());
        double median = *upper;
        if (differences.size() % 2 == 0)
        {
            // For an even sample count, average the middle values to obtain the usual median.
            const auto lower = std::max_element(differences.begin(), upper);
            median = 0.5 * (*lower + *upper);
        }
        const double calibrated = settings_.initial_temperature_scale * median;
        if (std::isfinite(calibrated) && calibrated > settings_.minimum_temperature)
        {
            temperature_ = calibrated;
        }
    }

    double SimulatedAnnealing::uniform_unit()
    {
        // Map the upper 53 bits of mt19937_64 directly to a double in [0, 1)
        // to avoid library-specific behavior of std::uniform_real_distribution.
        constexpr double inverse_two_to_53 = 0x1.0p-53;
        return static_cast<double>(generator_() >> 11U) * inverse_two_to_53;
    }

    double SimulatedAnnealing::standard_normal()
    {
        if (has_spare_normal_)
        {
            has_spare_normal_ = false;
            return spare_normal_;
        }
        // Since 1-u lies in (0, 1], Box–Muller avoids log(0) with a fixed coordinate order.
        const double radius = std::sqrt(-2.0 * std::log(1.0 - uniform_unit()));
        const double angle = 2.0 * std::numbers::pi_v<double> * uniform_unit();
        spare_normal_ = radius * std::sin(angle);
        has_spare_normal_ = true;
        return radius * std::cos(angle);
    }

} // namespace phk::flow
