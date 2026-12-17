#pragma once

// Define shared settings, diagnostics and the polygon optimizer interface.
// Let individual methods choose directions and accept steps outside the experiment loop.

#include "types.hpp"

#include <cstddef>
#include <cstdint>
#include <memory>
#include <optional>

namespace phk::flow
{

    class DifferentiableEnergy;
    class ClosedPolygon;
    class EquilateralPolygonManifold;
    class TopologyGuard;
    struct TransitionSafety;
    struct RetractionStatistics;

    // Keep this order. CSV output and Python termination labels use the numeric codes.
    enum class OptimizationStatus : std::uint8_t
    {
        running = 0,
        gradient_tolerance = 1,
        maximum_iterations = 2,
        step_rejected = 3,
        invalid_gradient = 4,
        temperature_floor = 5,
        invalid_direction = 6,
    };

    enum class OptimizationMethod : std::uint8_t
    {
        gradient_descent,
        conjugate_gradient,
        simulated_annealing,
    };

    enum class StepRule : std::uint8_t
    {
        backtracking,
        fixed,
    };

    enum class CandidateStatus : std::uint8_t
    {
        accepted,
        retraction_failed,
        guard_rejected,
    };

    struct OptimizerSettings
    {
        // Separate method from step_rule to support fixed steps as a steepest descent baseline.
        OptimizationMethod method = OptimizationMethod::gradient_descent;
        // An optional threshold relative to the initial gradient complements the absolute
        // tolerance.
        double gradient_tolerance = 1e-8;
        double relative_gradient_tolerance = 0.0;
        // Steepest descent and conjugate gradients share line search settings.
        std::size_t max_backtracking_attempts = 50;
        double initial_displacement_fraction = 0.05;
        double armijo_constant = 1e-4;
        // For historical comparisons use fixed_step_size without scaling by edge length.
        StepRule step_rule = StepRule::backtracking;
        double fixed_step_size = 1e-5;
        // Record stochastic settings in both the configuration and the results.
        std::uint64_t random_seed = 20241009;
        double initial_temperature = 1.0;
        // Zero selects absolute temperature. Positive values scale the pilot energy differences.
        double initial_temperature_scale = 0.0;
        double cooling_rate = 0.995;
        double minimum_temperature = 1e-8;
        // Express proposal sizes as fractions of edge length across resolutions.
        double annealing_displacement_fraction = 0.02;
    };

    struct StepResult
    {
        // Record acceptance separately from termination because rejection can be routine.
        bool accepted = false;
        OptimizationStatus status = OptimizationStatus::running;
        double step_size = 0.0;
        double max_displacement = 0.0;
        double transition_clearance_lower_bound = 0.0;
        double temperature = 0.0;
        // Accumulate work and rejection counts to help interpret a stop without assuming a minimum.
        std::uint64_t rejected_by_retraction = 0;
        std::uint64_t rejected_by_guard = 0;
        std::uint64_t rejected_by_energy = 0;
        std::uint64_t energy_evaluations = 0;
        std::uint64_t gradient_evaluations = 0;
        std::uint64_t retraction_attempts = 0;
        std::uint64_t retraction_newton_iterations = 0;
        std::uint64_t guard_checks = 0;
    };

    // The experiment uses this lifecycle without branching on acceptance rules.
    class PolygonOptimizer
    {
      public:
        virtual ~PolygonOptimizer() = default;
        virtual StepResult advance(ClosedPolygon &polygon) = 0;
        virtual double gradient_norm(const ClosedPolygon &polygon) const = 0;
    };

    // Share energy derivatives, constraint restoration and geometric checks across methods.
    class OptimizerBase : public PolygonOptimizer
    {
      public:
        double gradient_norm(const ClosedPolygon &polygon) const override;

      protected:
        OptimizerBase(const DifferentiableEnergy &energy,
                      const EquilateralPolygonManifold &manifold,
                      const TopologyGuard &topology_guard, double edge_length,
                      OptimizerSettings settings);

        bool riemannian_gradient(const ClosedPolygon &polygon, EdgeVector &gradient) const;
        bool gradient_converged(double norm);
        CandidateStatus check_candidate(const ClosedPolygon &polygon, const EdgeVector &direction,
                                        double step_size, ClosedPolygon &candidate,
                                        TransitionSafety &safety,
                                        RetractionStatistics &retraction_statistics) const;
        static double inner_product(const EdgeVector &first, const EdgeVector &second);
        static double vector_norm(const EdgeVector &values);
        static double max_vector_norm(const EdgeVector &values);

        const DifferentiableEnergy &energy_;
        const EquilateralPolygonManifold &manifold_;
        const TopologyGuard &topology_guard_;
        double edge_length_;
        OptimizerSettings settings_;
        std::optional<double> initial_gradient_norm_;
    };

    // Keep enum-to-type mapping here so callers need no construction logic.
    std::unique_ptr<PolygonOptimizer> make_optimizer(const DifferentiableEnergy &energy,
                                                     const EquilateralPolygonManifold &manifold,
                                                     const TopologyGuard &topology_guard,
                                                     double edge_length,
                                                     OptimizerSettings settings = {});

} // namespace phk::flow
