// Equalize one polygon, optimize it, collect diagnostics and write CSV.
// The numerical classes implement the formulas. This file orders operations and handles failure.

#include "experiment.hpp"

#include "closed_polygon.hpp"
#include "fukuhara_energy.hpp"
#include "optimizer.hpp"
#include "polygon_manifold.hpp"
#include "scholtes_mobius_energy.hpp"
#include "topology_guard.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <locale>
#include <utility>
#include <vector>

namespace phk::flow
{
    namespace
    {
        struct Snapshot
        {
            explicit Snapshot(ClosedPolygon value) : polygon(std::move(value)) {}

            // Summarize every accepted step between saved frames so no transition goes unchecked.
            ClosedPolygon polygon;
            // iterations counts all proposals. accepted_steps counts shape updates.
            std::uint64_t iterations = 0;
            std::uint64_t accepted_steps = 0;
            OptimizationStatus status = OptimizationStatus::running;
            double transition_bound = 0.0;
            double max_displacement = 0.0;
            double step_size = 0.0;
            double temperature = 0.0;
            // Record cumulative work and rejection reasons so the final value need not explain
            // termination.
            std::uint64_t rejected_by_retraction = 0;
            std::uint64_t rejected_by_guard = 0;
            std::uint64_t rejected_by_energy = 0;
            std::uint64_t energy_evaluations = 0;
            std::uint64_t gradient_evaluations = 0;
            std::uint64_t retraction_attempts = 0;
            std::uint64_t retraction_newton_iterations = 0;
            std::uint64_t guard_checks = 0;
            double elapsed_seconds = 0.0;
        };

        bool initialize_polygon(ClosedPolygon &polygon, const EquilateralPolygonManifold &manifold,
                                const TopologyGuard &topology_guard, double &transition_bound)
        {
            transition_bound = polygon.clearance_lower_bound();
            // Check the path during initial edge equalization too. An endpoint check alone
            // could miss a change in knot type during preprocessing.
            for (std::size_t iteration = 0; iteration < 800; ++iteration)
            {
                if (manifold.constraint_error(polygon) <= 1e-12 * manifold.edge_length())
                {
                    return transition_bound > 1e-12;
                }
                ClosedPolygon candidate = polygon;
                if (!manifold.improve_feasibility(polygon, candidate))
                {
                    return false;
                }
                const TransitionSafety safety = topology_guard.inspect(polygon, candidate);
                transition_bound = std::min(transition_bound, safety.clearance_lower_bound);
                if (!safety.accepted)
                {
                    return false;
                }
                polygon = std::move(candidate);
            }
            return transition_bound > 1e-12 &&
                   manifold.constraint_error(polygon) <= 1e-10 * manifold.edge_length();
        }

        void write_snapshot(std::ostream &output, std::size_t frame, double time,
                            const Snapshot &snapshot, const DifferentiableEnergy &energy,
                            const PolygonOptimizer &optimizer, double edge_length,
                            double initialization_bound)
        {
            const double energy_value = energy.value(snapshot.polygon);
            // Use the same columns for every optimizer to simplify downstream comparisons.
            const double gradient_norm = optimizer.gradient_norm(snapshot.polygon);
            const double polygon_length = snapshot.polygon.length();
            const double edge_error = snapshot.polygon.max_edge_error(edge_length);
            // Compute the witness once so the distance and edge indices refer to the same
            // calculation.
            const ClearanceWitness clearance = snapshot.polygon.clearance_witness();
            // Report nonlocal clearance separately so a local bend at a gap of two cannot mask it.
            const ClearanceWitness nonlocal_clearance = snapshot.polygon.clearance_witness(3);
            for (std::size_t vertex = 0; vertex < snapshot.polygon.size(); ++vertex)
            {
                const Vec3 &point = snapshot.polygon.vertices()[vertex];
                // Repeat frame diagnostics on vertex rows so the CSV alone recovers geometry and
                // state.
                output << frame << ',' << time << ',' << snapshot.iterations << ','
                       << snapshot.accepted_steps << ',' << static_cast<int>(snapshot.status) << ','
                       << (snapshot.status == OptimizationStatus::gradient_tolerance ? 1 : 0) << ','
                       << vertex << ',' << point.x() << ',' << point.y() << ',' << point.z() << ','
                       << energy_value << ',' << gradient_norm << ',' << polygon_length << ','
                       << edge_error << ',' << clearance.distance << ','
                       << snapshot.transition_bound << ',' << snapshot.max_displacement << ','
                       << snapshot.step_size << ',' << initialization_bound << ','
                       << snapshot.temperature << ',' << clearance.first_edge << ','
                       << clearance.second_edge << ',' << clearance.index_separation << ','
                       << nonlocal_clearance.distance << ',' << snapshot.rejected_by_retraction
                       << ',' << snapshot.rejected_by_guard << ',' << snapshot.rejected_by_energy
                       << ',' << snapshot.energy_evaluations << ',' << snapshot.gradient_evaluations
                       << ',' << snapshot.retraction_attempts << ','
                       << snapshot.retraction_newton_iterations << ',' << snapshot.guard_checks
                       << ',' << snapshot.elapsed_seconds << '\n';
            }
        }
    } // namespace

    EnergyFlowExperiment::EnergyFlowExperiment(ClosedPolygon initial_polygon,
                                               std::size_t frame_count, std::size_t steps_per_frame,
                                               EnergyKind energy_kind, double exponent,
                                               OptimizerSettings optimizer_settings)
        : initial_polygon_(std::move(initial_polygon)), frame_count_(frame_count),
          steps_per_frame_(steps_per_frame), energy_kind_(energy_kind), exponent_(exponent),
          optimizer_settings_(optimizer_settings)
    {
    }

    int EnergyFlowExperiment::run(std::ostream &output) const
    {
        const auto normalized = initial_polygon_.normalized(1.0);
        if (!normalized)
        {
            std::cerr << "knot-energy-flow: initial polygon has invalid total length.\n";
            return EXIT_FAILURE;
        }
        ClosedPolygon polygon = *normalized;
        // Unit total length sets a common scale for edge lengths, energy and displacement
        // thresholds.
        const double edge_length = 1.0 / static_cast<double>(polygon.size());
        const EquilateralPolygonManifold manifold(edge_length);
        const SegmentClearanceGuard topology_guard;
        double initialization_bound = 0.0;
        if (!initialize_polygon(polygon, manifold, topology_guard, initialization_bound))
        {
            std::cerr << "knot-energy-flow: failed to construct a safe equilateral polygon"
                      << " (transition_bound=" << initialization_bound
                      << ", clearance=" << polygon.clearance()
                      << ", constraint_error=" << manifold.constraint_error(polygon) << ").\n";
            return EXIT_FAILURE;
        }

        const FukuharaEnergy fukuhara_energy(exponent_);
        const ScholtesMobiusEnergy scholtes_energy(edge_length);
        // Share constraints, optimizers and crossing checks across objective functions.
        const DifferentiableEnergy *energy = &scholtes_energy;
        if (energy_kind_ == EnergyKind::fukuhara)
        {
            energy = &fukuhara_energy;
        }
        // After construction the loop uses the same state transitions for all optimizers.
        const auto optimizer =
            make_optimizer(*energy, manifold, topology_guard, edge_length, optimizer_settings_);
        if (!optimizer)
        {
            std::cerr << "knot-energy-flow: failed to construct the optimizer.\n";
            return EXIT_FAILURE;
        }
        std::vector<Snapshot> snapshots;
        // Write frames together to normalize time and define CSV column order in one place.
        snapshots.reserve(frame_count_);
        const auto optimization_started = std::chrono::steady_clock::now();
        const double initial_temperature =
            optimizer_settings_.method == OptimizationMethod::simulated_annealing
                ? optimizer_settings_.initial_temperature
                : 0.0;
        Snapshot initial_snapshot(polygon);
        initial_snapshot.transition_bound = initialization_bound;
        initial_snapshot.temperature = initial_temperature;
        snapshots.push_back(initial_snapshot);
        std::uint64_t accepted_steps = 0;
        std::uint64_t iterations = 0;
        std::uint64_t rejected_by_retraction = 0;
        std::uint64_t rejected_by_guard = 0;
        std::uint64_t rejected_by_energy = 0;
        std::uint64_t energy_evaluations = 0;
        std::uint64_t gradient_evaluations = 0;
        std::uint64_t retraction_attempts = 0;
        std::uint64_t retraction_newton_iterations = 0;
        std::uint64_t guard_checks = 0;
        OptimizationStatus status = OptimizationStatus::running;
        for (std::size_t frame = 1; frame < frame_count_; ++frame)
        {
            // Keep the smallest clearance bound over all accepted transitions in each interval.
            double transition_bound = std::numeric_limits<double>::infinity();
            double max_displacement = 0.0;
            double step_size = 0.0;
            double temperature = snapshots.back().temperature;
            for (std::size_t step = 0;
                 step < steps_per_frame_ && status == OptimizationStatus::running; ++step)
            {
                const StepResult result = optimizer->advance(polygon);
                // A rejected proposal still counts as one optimizer iteration.
                ++iterations;
                rejected_by_retraction += result.rejected_by_retraction;
                rejected_by_guard += result.rejected_by_guard;
                rejected_by_energy += result.rejected_by_energy;
                energy_evaluations += result.energy_evaluations;
                gradient_evaluations += result.gradient_evaluations;
                retraction_attempts += result.retraction_attempts;
                retraction_newton_iterations += result.retraction_newton_iterations;
                guard_checks += result.guard_checks;
                step_size = result.step_size;
                temperature = result.temperature;
                if (iterations == 1 &&
                    optimizer_settings_.method == OptimizationMethod::simulated_annealing)
                {
                    // When estimating the scale, store the resolved T0 in the first frame.
                    snapshots.front().temperature = result.temperature;
                }
                if (result.status != OptimizationStatus::running)
                {
                    status = result.status;
                    break;
                }
                if (!result.accepted)
                {
                    // Metropolis rejection is a valid self-transition. Continue annealing.
                    continue;
                }
                ++accepted_steps;
                transition_bound =
                    std::min(transition_bound, result.transition_clearance_lower_bound);
                max_displacement = std::max(max_displacement, result.max_displacement);
            }
            if (!std::isfinite(transition_bound))
            {
                // With no accepted transition, record the same conservative bound used by the
                // guard.
                transition_bound = polygon.clearance_lower_bound();
            }
            if (frame + 1 == frame_count_ && status == OptimizationStatus::running)
            {
                // Distinguish exhausting the frame budget from an internal failure.
                status = OptimizationStatus::maximum_iterations;
            }
            Snapshot snapshot(polygon);
            snapshot.iterations = iterations;
            snapshot.accepted_steps = accepted_steps;
            snapshot.status = status;
            snapshot.transition_bound = transition_bound;
            snapshot.max_displacement = max_displacement;
            snapshot.step_size = step_size;
            snapshot.temperature = temperature;
            snapshot.rejected_by_retraction = rejected_by_retraction;
            snapshot.rejected_by_guard = rejected_by_guard;
            snapshot.rejected_by_energy = rejected_by_energy;
            snapshot.energy_evaluations = energy_evaluations;
            snapshot.gradient_evaluations = gradient_evaluations;
            snapshot.retraction_attempts = retraction_attempts;
            snapshot.retraction_newton_iterations = retraction_newton_iterations;
            snapshot.guard_checks = guard_checks;
            snapshot.elapsed_seconds = std::chrono::duration<double>(
                                           std::chrono::steady_clock::now() - optimization_started)
                                           .count();
            snapshots.push_back(std::move(snapshot));
            // Duplicating the last frame after termination would only repeat the PH calculation.
            if (status != OptimizationStatus::running)
            {
                break;
            }
        }

        output.imbue(std::locale::classic());
        // Python reads column names and numeric status codes as a fixed schema.
        output << std::setprecision(std::numeric_limits<double>::max_digits10)
               << "frame,time,iteration,accepted_step,termination_code,converged,vertex,x,y,z,"
                  "energy,gradient_norm,"
                  "polygon_length,max_edge_error,min_nonadjacent_edge_distance,"
                  "transition_clearance_lower_bound,max_vertex_displacement,step_size,"
                  "initialization_clearance_lower_bound,temperature,min_clearance_edge_i,"
                  "min_clearance_edge_j,min_clearance_index_separation,nonlocal_clearance,"
                  "rejected_by_retraction,rejected_by_guard,rejected_by_energy,"
                  "energy_evaluations,gradient_evaluations,retraction_attempts,"
                  "retraction_newton_iterations,guard_checks,elapsed_seconds\n";
        for (std::size_t frame = 0; frame < snapshots.size(); ++frame)
        {
            // Time indexes saved frames on a normalized scale for visualization and PH analysis.
            const double time =
                static_cast<double>(frame) / static_cast<double>(snapshots.size() - 1);
            write_snapshot(output, frame, time, snapshots[frame], *energy, *optimizer, edge_length,
                           initialization_bound);
        }
        return output ? EXIT_SUCCESS : EXIT_FAILURE;
    }

} // namespace phk::flow
