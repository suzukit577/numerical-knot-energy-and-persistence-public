// Check gradients, tangent projections, retractions and crossing detection with Eigen.
// Use the solver's compiler settings without introducing a test framework.

#include "knot_energy_flow/closed_polygon.hpp"
#include "knot_energy_flow/conjugate_gradient.hpp"
#include "knot_energy_flow/curve_sampling.hpp"
#include "knot_energy_flow/differentiable_energy.hpp"
#include "knot_energy_flow/fukuhara_energy.hpp"
#include "knot_energy_flow/knot_curve.hpp"
#include "knot_energy_flow/optimizer.hpp"
#include "knot_energy_flow/polygon_manifold.hpp"
#include "knot_energy_flow/projected_gradient_descent.hpp"
#include "knot_energy_flow/scholtes_mobius_energy.hpp"
#include "knot_energy_flow/shape_distance.hpp"
#include "knot_energy_flow/simulated_annealing.hpp"
#include "knot_energy_flow/topology_guard.hpp"

#include <Eigen/Geometry>

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <utility>
#include <vector>

namespace
{
    using phk::flow::ClosedPolygon;
    using phk::flow::DifferentiableEnergy;
    using phk::flow::EdgeVector;
    using phk::flow::EquilateralPolygonManifold;
    using phk::flow::FukuharaEnergy;
    using phk::flow::KnotCurve;
    using phk::flow::OptimizationStatus;
    using phk::flow::procrustes_shape_distance;
    using phk::flow::ProjectedGradientDescent;
    using phk::flow::RiemannianConjugateGradient;
    using phk::flow::sample_unit_length_curve_by_arclength;
    using phk::flow::ScholtesMobiusEnergy;
    using phk::flow::SegmentClearanceGuard;
    using phk::flow::SimulatedAnnealing;
    using phk::flow::Vec3;

    bool close(double actual, double expected, double relative_tolerance)
    {
        const double scale = std::max({1.0, std::abs(actual), std::abs(expected)});
        return std::abs(actual - expected) <= relative_tolerance * scale;
    }

    bool check_ambient_gradient(const ClosedPolygon &polygon, const DifferentiableEnergy &energy)
    {
        EdgeVector analytic;
        if (!energy.ambient_edge_gradient(polygon, analytic))
        {
            return false;
        }
        const EdgeVector edges = polygon.edges();
        constexpr double epsilon = 1e-7;
        for (int sample = 1; sample <= 4; ++sample)
        {
            EdgeVector direction(edges.size(), Vec3::Zero());
            double direction_norm_squared = 0.0;
            // A fixed direction lets us reproduce failures without recording a random seed.
            for (std::size_t edge = 0; edge < edges.size(); ++edge)
            {
                for (Eigen::Index coordinate = 0; coordinate < 3; ++coordinate)
                {
                    direction[edge][coordinate] =
                        std::sin(static_cast<double>(sample * (3 * edge + coordinate + 1)));
                }
                direction_norm_squared += direction[edge].squaredNorm();
            }
            const double direction_norm = std::sqrt(direction_norm_squared);
            double analytic_derivative = 0.0;
            EdgeVector plus = edges;
            EdgeVector minus = edges;
            for (std::size_t edge = 0; edge < edges.size(); ++edge)
            {
                direction[edge] /= direction_norm;
                analytic_derivative += analytic[edge].dot(direction[edge]);
                plus[edge] += epsilon * direction[edge];
                minus[edge] -= epsilon * direction[edge];
            }
            const double finite_difference = (energy.value(ClosedPolygon::from_edges(plus)) -
                                              energy.value(ClosedPolygon::from_edges(minus))) /
                                             (2.0 * epsilon);
            if (!close(analytic_derivative, finite_difference, 2e-6))
            {
                std::cerr << "directional gradient mismatch for sample " << sample
                          << ": analytic=" << analytic_derivative
                          << ", finite_difference=" << finite_difference << '\n';
                return false;
            }
        }
        return true;
    }

    bool check_tangent(const ClosedPolygon &polygon, const EquilateralPolygonManifold &manifold,
                       const DifferentiableEnergy &energy, EdgeVector &tangent)
    {
        EdgeVector ambient;
        if (!energy.ambient_edge_gradient(polygon, ambient) ||
            !manifold.project_tangent(polygon, ambient, tangent))
        {
            return false;
        }
        Vec3 sum = Vec3::Zero();
        const EdgeVector edges = polygon.edges();
        double scale = 0.0;
        for (std::size_t i = 0; i < tangent.size(); ++i)
        {
            sum += tangent[i];
            scale = std::max(scale, tangent[i].norm());
            if (std::abs(tangent[i].dot(edges[i].normalized())) > 1e-10 * scale)
            {
                std::cerr << "projected gradient is not tangent at edge " << i << '\n';
                return false;
            }
        }
        if (sum.norm() > 1e-10 * std::max(1.0, scale))
        {
            std::cerr << "projected gradient violates closure: residual=" << sum.norm() << '\n';
            return false;
        }
        return true;
    }

    bool check_retraction(const ClosedPolygon &polygon, const EquilateralPolygonManifold &manifold,
                          const EdgeVector &tangent, double edge_length)
    {
        constexpr double step_size = 1e-6;
        ClosedPolygon candidate = polygon;
        if (!manifold.retract(polygon, tangent, step_size, candidate) ||
            manifold.constraint_error(candidate) > 2e-12 * edge_length)
        {
            std::cerr << "retraction failed to recover the polygon constraints.\n";
            return false;
        }

        const EdgeVector original_edges = polygon.edges();
        const EdgeVector candidate_edges = candidate.edges();
        double error_squared = 0.0;
        double tangent_squared = 0.0;
        for (std::size_t edge = 0; edge < tangent.size(); ++edge)
        {
            const Vec3 finite_difference =
                (candidate_edges[edge] - original_edges[edge]) / step_size;
            error_squared += (finite_difference - tangent[edge]).squaredNorm();
            tangent_squared += tangent[edge].squaredNorm();
        }
        // Test DR_e(0)=id by finite differences, separately from constraint residuals.
        const double relative_error = std::sqrt(error_squared / tangent_squared);
        if (!std::isfinite(relative_error) || relative_error > 2e-3)
        {
            std::cerr << "retraction violates its first-order condition: relative_error="
                      << relative_error << '\n';
            return false;
        }
        return true;
    }

    bool check_scholtes_identity(const ClosedPolygon &polygon, double edge_length,
                                 const ScholtesMobiusEnergy &scholtes,
                                 const FukuharaEnergy &quadratic)
    {
        double regularization = 0.0;
        for (std::size_t first = 0; first < polygon.size(); ++first)
        {
            for (std::size_t second = first + 1; second < polygon.size(); ++second)
            {
                const std::size_t separation = second - first;
                const std::size_t short_arc = std::min(separation, polygon.size() - separation);
                regularization += 2.0 / static_cast<double>(short_arc * short_arc);
            }
        }
        const double expected =
            4.0 * edge_length * edge_length * quadratic.value(polygon) - regularization;
        if (!close(scholtes.value(polygon), expected, 1e-12))
        {
            std::cerr << "Scholtes and quadratic Fukuhara energies violate the affine identity.\n";
            return false;
        }
        return true;
    }

    bool check_shape_distance(const ClosedPolygon &polygon)
    {
        std::vector<Vec3> transformed;
        transformed.reserve(polygon.size());
        const Eigen::AngleAxisd rotation(0.71, Vec3(1.0, 2.0, -0.5).normalized());
        for (std::size_t index = 0; index < polygon.size(); ++index)
        {
            // Combine a cyclic shift, a rigid motion and reversal to test the excluded degrees of
            // freedom.
            const std::size_t source = (5 + polygon.size() - index) % polygon.size();
            transformed.push_back(rotation * polygon.vertices()[source] + Vec3(3.0, -2.0, 0.4));
        }
        const auto distance =
            procrustes_shape_distance(polygon, ClosedPolygon(std::move(transformed)), 32);
        if (!distance || distance->rms_distance > 1e-12)
        {
            std::cerr << "shape distance failed to remove rigid and cyclic freedoms.\n";
            return false;
        }
        return true;
    }

} // namespace

int main()
{
    constexpr std::size_t count = 16;
    constexpr double edge_length = 1.0 / static_cast<double>(count);
    const auto curve = KnotCurve::from_name("trefoil");
    if (!curve)
    {
        return EXIT_FAILURE;
    }
    ClosedPolygon polygon = sample_unit_length_curve_by_arclength(*curve, count);
    const EquilateralPolygonManifold manifold(edge_length);
    // Equalize the initial edges as in the experiment before checking gradients.
    for (std::size_t iteration = 0;
         iteration < 800 && manifold.constraint_error(polygon) > 1e-12 * edge_length; ++iteration)
    {
        ClosedPolygon candidate = polygon;
        if (!manifold.improve_feasibility(polygon, candidate))
        {
            return EXIT_FAILURE;
        }
        polygon = std::move(candidate);
    }

    const FukuharaEnergy fukuhara_energy(3.0);
    const FukuharaEnergy quadratic_energy(2.0);
    const ScholtesMobiusEnergy scholtes_energy(edge_length);
    EdgeVector tangent;
    if (!check_ambient_gradient(polygon, fukuhara_energy) ||
        !check_tangent(polygon, manifold, fukuhara_energy, tangent) ||
        !check_ambient_gradient(polygon, scholtes_energy) ||
        !check_tangent(polygon, manifold, scholtes_energy, tangent) ||
        !check_retraction(polygon, manifold, tangent, edge_length) ||
        !check_scholtes_identity(polygon, edge_length, scholtes_energy, quadratic_energy) ||
        !check_shape_distance(polygon))
    {
        std::cerr << "knot-energy-check: gradient or tangent projection failed.\n";
        return EXIT_FAILURE;
    }

    const SegmentClearanceGuard topology_guard;
    const auto unknot_curve = KnotCurve::from_name("unknot");
    if (!unknot_curve)
    {
        return EXIT_FAILURE;
    }
    ClosedPolygon unknot = sample_unit_length_curve_by_arclength(*unknot_curve, 32);
    const EquilateralPolygonManifold unknot_manifold(1.0 / 32.0);
    ProjectedGradientDescent unknot_optimizer(fukuhara_energy, unknot_manifold, topology_guard,
                                              1.0 / 32.0, {.gradient_tolerance = 1e-7});
    const auto unknot_step = unknot_optimizer.advance(unknot);
    // The regular polygon is symmetric. Roundoff alone need not indicate failed descent.
    if (unknot_step.status != OptimizationStatus::gradient_tolerance || unknot_step.accepted)
    {
        std::cerr << "knot-energy-check: stationary unknot was not detected.\n";
        return EXIT_FAILURE;
    }
    ClosedPolygon scholtes_polygon = polygon;
    ProjectedGradientDescent optimizer(fukuhara_energy, manifold, topology_guard, edge_length);
    const double initial_energy = fukuhara_energy.value(polygon);
    const auto step = optimizer.advance(polygon);
    if (!step.accepted || !(fukuhara_energy.value(polygon) < initial_energy) ||
        !(step.transition_clearance_lower_bound > 0.0) || step.energy_evaluations < 2 ||
        step.gradient_evaluations != 1 || step.retraction_attempts == 0 ||
        step.retraction_newton_iterations == 0 ||
        manifold.constraint_error(polygon) > 1e-10 * edge_length)
    {
        std::cerr << "knot-energy-check: constrained optimization step failed.\n";
        return EXIT_FAILURE;
    }
    ClosedPolygon relative_stop_polygon = scholtes_polygon;
    ProjectedGradientDescent relative_stop_optimizer(
        scholtes_energy, manifold, topology_guard, edge_length,
        {.gradient_tolerance = 1e-12, .relative_gradient_tolerance = 1.0});
    const auto relative_stop = relative_stop_optimizer.advance(relative_stop_polygon);
    if (relative_stop.status != OptimizationStatus::gradient_tolerance || relative_stop.accepted)
    {
        std::cerr << "knot-energy-check: relative gradient tolerance failed.\n";
        return EXIT_FAILURE;
    }
    ProjectedGradientDescent scholtes_optimizer(scholtes_energy, manifold, topology_guard,
                                                edge_length);
    const double initial_scholtes_energy = scholtes_energy.value(scholtes_polygon);
    const auto scholtes_step = scholtes_optimizer.advance(scholtes_polygon);
    if (!scholtes_step.accepted ||
        !(scholtes_energy.value(scholtes_polygon) < initial_scholtes_energy) ||
        !(scholtes_step.transition_clearance_lower_bound > 0.0))
    {
        std::cerr << "knot-energy-check: Scholtes optimization step failed.\n";
        return EXIT_FAILURE;
    }

    ClosedPolygon conjugate_polygon = scholtes_polygon;
    RiemannianConjugateGradient conjugate_gradient(scholtes_energy, manifold, topology_guard,
                                                   edge_length);
    const double conjugate_initial_energy = scholtes_energy.value(conjugate_polygon);
    const auto conjugate_step = conjugate_gradient.advance(conjugate_polygon);
    if (!conjugate_step.accepted ||
        !(scholtes_energy.value(conjugate_polygon) < conjugate_initial_energy) ||
        manifold.constraint_error(conjugate_polygon) > 1e-10 * edge_length)
    {
        std::cerr << "knot-energy-check: conjugate-gradient step failed.\n";
        return EXIT_FAILURE;
    }
    const double second_conjugate_initial_energy = scholtes_energy.value(conjugate_polygon);
    // The second step exercises gradient history and vector transport for the first time.
    const auto second_conjugate_step = conjugate_gradient.advance(conjugate_polygon);
    if (!second_conjugate_step.accepted ||
        !(scholtes_energy.value(conjugate_polygon) < second_conjugate_initial_energy) ||
        manifold.constraint_error(conjugate_polygon) > 1e-10 * edge_length)
    {
        std::cerr << "knot-energy-check: conjugate-gradient history step failed.\n";
        return EXIT_FAILURE;
    }

    ClosedPolygon annealing_first = scholtes_polygon;
    ClosedPolygon annealing_second = scholtes_polygon;
    const phk::flow::OptimizerSettings annealing_settings{
        .random_seed = 1729,
        // At high temperature even uphill moves are likely, so rejections rarely affect this seed
        // check.
        .initial_temperature = 1e30,
        .cooling_rate = 0.9,
        .minimum_temperature = 1e-12,
        .annealing_displacement_fraction = 0.005,
    };
    SimulatedAnnealing first_annealer(scholtes_energy, manifold, topology_guard, edge_length,
                                      annealing_settings);
    SimulatedAnnealing second_annealer(scholtes_energy, manifold, topology_guard, edge_length,
                                       annealing_settings);
    const auto first_annealing_step = first_annealer.advance(annealing_first);
    const auto second_annealing_step = second_annealer.advance(annealing_second);
    // The same seed must reproduce proposals even in a stochastic experiment.
    if (!first_annealing_step.accepted || !second_annealing_step.accepted ||
        annealing_first.max_displacement(annealing_second) > 1e-14 ||
        first_annealing_step.temperature != second_annealing_step.temperature ||
        manifold.constraint_error(annealing_first) > 1e-10 * edge_length ||
        !(first_annealing_step.transition_clearance_lower_bound > 0.0))
    {
        std::cerr << "knot-energy-check: simulated-annealing step failed.\n";
        return EXIT_FAILURE;
    }
    ClosedPolygon calibrated_polygon = scholtes_polygon;
    SimulatedAnnealing calibrated_annealer(scholtes_energy, manifold, topology_guard, edge_length,
                                           {.random_seed = 1729,
                                            .initial_temperature = 1.0,
                                            .initial_temperature_scale = 1.0,
                                            .cooling_rate = 0.9,
                                            .minimum_temperature = 1e-12,
                                            .annealing_displacement_fraction = 0.005});
    const auto calibrated_step = calibrated_annealer.advance(calibrated_polygon);
    if (!(calibrated_step.temperature > 1e-12) ||
        calibrated_step.energy_evaluations <= first_annealing_step.energy_evaluations ||
        calibrated_step.retraction_attempts <= first_annealing_step.retraction_attempts)
    {
        std::cerr << "knot-energy-check: annealing temperature calibration failed.\n";
        return EXIT_FAILURE;
    }
    std::cout << "Checked gradients, tangent projections, retractions and crossing detection with "
                 "Eigen.\n";
    return EXIT_SUCCESS;
}
