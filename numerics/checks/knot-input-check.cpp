// 組み込み曲線、格子入力、grid diagram の構成と辺細分の不変条件を検査する
// エネルギーと最適化の数値検査は knot-energy-check.cpp に分離する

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
        // コンパイル時検査に加えて、Eigen へ変換した後の幾何量も確かめる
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
        // 円の等間隔標本は最初から等辺なので、入力生成器の基準例にもなる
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
            // 元の頂点を 3 番ごとに保持するため、細分後も同じ折れ線像を辿る
            if (!refined->vertices()[3 * vertex].isApprox(original.vertices()[vertex], 1e-14))
            {
                return false;
            }
        }
        return true;
    }
} // 名前空間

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
    std::cout << "組み込み曲線、格子入力、grid diagram、辺細分を確認。\n";
    return EXIT_SUCCESS;
}
