// 一つの初期多角形について、初期等辺化、最適化、診断量、CSV 出力を統括する
// 個々の数式は各クラスへ委ね、このファイルは処理順と失敗境界だけを管理する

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

            // 保存間隔内の全受理ステップを要約し、表示フレームだけの検査にしない
            ClosedPolygon polygon;
            // iterations は提案総数、accepted_steps は実際に形状を更新した回数を表す
            std::uint64_t iterations = 0;
            std::uint64_t accepted_steps = 0;
            OptimizationStatus status = OptimizationStatus::running;
            double transition_bound = 0.0;
            double max_displacement = 0.0;
            double step_size = 0.0;
            double temperature = 0.0;
            // 累積仕事量と棄却理由を保存し、値だけで停止原因を推測しなくて済むようにする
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
            // 初期等辺化でも途中の自己交差を許さない。完成形だけを検査すると、
            // 前処理中に結び目型が変わる経路を見逃すためである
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
            // 最適化法によらず同じ列を出し、後段の比較表を分岐させない
            const double gradient_norm = optimizer.gradient_norm(snapshot.polygon);
            const double polygon_length = snapshot.polygon.length();
            const double edge_error = snapshot.polygon.max_edge_error(edge_length);
            // witness も一度だけ求め、距離と辺番号を同じ計算に結び付ける
            const ClearanceWitness clearance = snapshot.polygon.clearance_witness();
            // 添字差 2 の局所的な折れ曲が全体の strand 間接近を隠さないよう分離する
            const ClearanceWitness nonlocal_clearance = snapshot.polygon.clearance_witness(3);
            for (std::size_t vertex = 0; vertex < snapshot.polygon.size(); ++vertex)
            {
                const Vec3 &point = snapshot.polygon.vertices()[vertex];
                // フレーム診断量は頂点行へ複製し、CSV 単独で形状と状態を復元可能にする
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
    } // 名前空間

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
        // 全長を 1 に固定すると辺長、エネルギー、変位閾値の比較尺度が一意に決まる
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
        // 目的関数だけを動的に選び、制約、最適化器、型保存検査は共有する
        const DifferentiableEnergy *energy = &scholtes_energy;
        if (energy_kind_ == EnergyKind::fukuhara)
        {
            energy = &fukuhara_energy;
        }
        // factory 以後の実験ループは具象最適化法を知らず、同じ状態遷移だけを扱う
        const auto optimizer =
            make_optimizer(*energy, manifold, topology_guard, edge_length, optimizer_settings_);
        if (!optimizer)
        {
            std::cerr << "knot-energy-flow: failed to construct the optimizer.\n";
            return EXIT_FAILURE;
        }
        std::vector<Snapshot> snapshots;
        // 出力を後段でまとめ、時刻の正規化と CSV の列順を一か所で確定する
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
            // フレーム内の下界は受理された各遷移の最小値として保存する
            double transition_bound = std::numeric_limits<double>::infinity();
            double max_displacement = 0.0;
            double step_size = 0.0;
            double temperature = snapshots.back().temperature;
            for (std::size_t step = 0;
                 step < steps_per_frame_ && status == OptimizationStatus::running; ++step)
            {
                const StepResult result = optimizer->advance(polygon);
                // 棄却も最適化法が行った一試行なので iterations には常に数える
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
                    // 尺度推定を使った場合は、設定値でなく解決後の T0 を初期フレームに残す
                    snapshots.front().temperature = result.temperature;
                }
                if (result.status != OptimizationStatus::running)
                {
                    status = result.status;
                    break;
                }
                if (!result.accepted)
                {
                    // 焼きなまし法の Metropolis 棄却は正常な自己遷移なので反復を続ける
                    continue;
                }
                ++accepted_steps;
                transition_bound =
                    std::min(transition_bound, result.transition_clearance_lower_bound);
                max_displacement = std::max(max_displacement, result.max_displacement);
            }
            if (!std::isfinite(transition_bound))
            {
                // 受理遷移がない場合も、診断距離ではなく位相監視と同じ安全下界を保存する
                transition_bound = polygon.clearance_lower_bound();
            }
            if (frame + 1 == frame_count_ && status == OptimizationStatus::running)
            {
                // 保存枠を使い切ったこととアルゴリズム内部の失敗を別の終了理由として残す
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
            // 内部停止後に同じ形状を複製しても情報は増えず、後段の PH 計算だけが増える
            if (status != OptimizationStatus::running)
            {
                break;
            }
        }

        output.imbue(std::locale::classic());
        // Python 側が列名と数値 status を契約として読むため、ここで schema を固定する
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
            // time は物理時間ではなく、可視化と PH 時系列用の正規化された保存時刻である
            const double time =
                static_cast<double>(frame) / static_cast<double>(snapshots.size() - 1);
            write_snapshot(output, frame, time, snapshots[frame], *energy, *optimizer, edge_length,
                           initialization_bound);
        }
        return output ? EXIT_SUCCESS : EXIT_FAILURE;
    }

} // 名前空間 phk::flow
