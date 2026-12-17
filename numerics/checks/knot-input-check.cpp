// Check built-in curves, lattice inputs, grid diagrams and subdivision invariants.
// See knot-energy-check.cpp for energy and optimizer tests.

#include "knot_energy_flow/closed_polygon.hpp"
#include "knot_energy_flow/curve_sampling.hpp"
#include "knot_energy_flow/grid_diagram.hpp"
#include "knot_energy_flow/knot_curve.hpp"
#include "knot_energy_flow/lattice_knot.hpp"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <string_view>

namespace
{
    using phk::flow::ClosedPolygon;
    using phk::flow::GridDiagram;
    using phk::flow::KnotCurve;
    using phk::flow::LatticeKnot;
    using phk::flow::sample_unit_length_curve_by_arclength;

    bool close(double actual, double expected, double relative_tolerance)
    {
        const double scale = std::max({1.0, std::abs(actual), std::abs(expected)});
        return std::abs(actual - expected) <= relative_tolerance * scale;
    }

    bool check_lattice_knot(std::string_view name, std::size_t expected_count)
    {
        const auto knot = LatticeKnot::from_name(name);
        if (!knot)
        {
            return false;
        }
        const ClosedPolygon polygon = knot->polygon();
        // Check the geometry after conversion to Eigen as well as at compile time.
        return polygon.size() == expected_count && close(polygon.length(), expected_count, 1e-14) &&
               polygon.max_edge_error(1.0) <= 1e-14 && polygon.clearance() > 0.0;
    }

    bool check_unknot_curve()
    {
        const auto curve = KnotCurve::from_name("unknot");
        if (!curve)
        {
            return false;
        }
        const ClosedPolygon polygon = sample_unit_length_curve_by_arclength(*curve, 32);
        // Uniform circle samples already have equal edges, giving a reference for the input
        // generator.
        return polygon.size() == 32 && polygon.max_edge_error(1.0 / 32.0) < 1e-12 &&
               polygon.clearance() > 0.0;
    }

    bool check_grid_diagram(std::string_view name, std::size_t expected_count)
    {
        const auto diagram = GridDiagram::from_name(name);
        const auto polygon = diagram ? diagram->polygon() : std::nullopt;
        return polygon && polygon->size() == expected_count &&
               close(polygon->length(), expected_count, 1e-14) &&
               polygon->max_edge_error(1.0) <= 1e-14 && polygon->clearance() > 0.0;
    }

    bool check_subdivision()
    {
        const auto knot = LatticeKnot::from_name("trefoil");
        if (!knot)
        {
            return false;
        }
        const ClosedPolygon original = knot->polygon();
        const auto refined = original.subdivided(3);
        if (!refined || refined->size() != 102 ||
            !close(refined->length(), original.length(), 1e-14) ||
            refined->max_edge_error(1.0 / 3.0) > 1e-14 || refined->clearance() <= 0.0)
        {
            return false;
        }
        for (std::size_t vertex = 0; vertex < original.size(); ++vertex)
        {
            // Every third vertex is an original vertex. Subdivision traces the same polygon.
            if (!refined->vertices()[3 * vertex].isApprox(original.vertices()[vertex], 1e-14))
            {
                return false;
            }
        }
        return true;
    }
} // namespace

int main()
{
    if (!check_unknot_curve() || !check_lattice_knot("trefoil", 34) ||
        !check_lattice_knot("figure-eight", 44) || LatticeKnot::from_name("unknown") ||
        !check_grid_diagram("5_2", 54) || !check_grid_diagram("6_1", 64) ||
        !check_grid_diagram("6_2", 72) || !check_grid_diagram("6_3", 74) ||
        GridDiagram::from_name("unknown") || !check_subdivision())
    {
        std::cerr << "knot-input-check: built-in polygon inputs are invalid.\n";
        return EXIT_FAILURE;
    }
    std::cout << "Checked built-in curves, lattice inputs, grid diagrams and edge subdivision.\n";
    return EXIT_SUCCESS;
}
