#pragma once

// 多角形最適化法に共通する設定、診断量、実行境界を定義する
// 探索方向と受理則は具体アルゴリズムへ分け、実験側へ分岐を漏らさない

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

    // 数値は CSV と Python の終了理由表へ保存するため、列挙順を変更しない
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
        // method と step_rule を分け、最急降下の固定刻みだけを比較基準として選べるようにする
        OptimizationMethod method = OptimizationMethod::gradient_descent;
        // 既定の絶対閾値に加え、初期勾配に対する相対閾値を選べる
        double gradient_tolerance = 1e-8;
        double relative_gradient_tolerance = 0.0;
        // 直線探索の設定は最急降下法と共役勾配法で共有する
        std::size_t max_backtracking_attempts = 50;
        double initial_displacement_fraction = 0.05;
        double armijo_constant = 1e-4;
        // fixed_step_size は過去実装との比較用で、辺長による再尺度化を行わない
        StepRule step_rule = StepRule::backtracking;
        double fixed_step_size = 1e-5;
        // 確率的手法の再現条件を設定と結果メタデータへ残す
        std::uint64_t random_seed = 20241009;
        double initial_temperature = 1.0;
        // 0 なら絶対温度、正なら予備提案のエネルギー差に対する倍率として解決する
        double initial_temperature_scale = 0.0;
        double cooling_rate = 0.995;
        double minimum_temperature = 1e-8;
        // 提案幅は辺長に対する比で持ち、頂点数が違う実験でも意味をそろえる
        double annealing_displacement_fraction = 0.02;
    };

    struct StepResult
    {
        // 棄却が正常な手法もあるため、受理の有無と終了理由を独立に持つ
        bool accepted = false;
        OptimizationStatus status = OptimizationStatus::running;
        double step_size = 0.0;
        double max_displacement = 0.0;
        double transition_clearance_lower_bound = 0.0;
        double temperature = 0.0;
        // 棄却理由と仕事量は、停止結果を局所最小値と誤読しないために累積する
        std::uint64_t rejected_by_retraction = 0;
        std::uint64_t rejected_by_guard = 0;
        std::uint64_t rejected_by_energy = 0;
        std::uint64_t energy_evaluations = 0;
        std::uint64_t gradient_evaluations = 0;
        std::uint64_t retraction_attempts = 0;
        std::uint64_t retraction_newton_iterations = 0;
        std::uint64_t guard_checks = 0;
    };

    // 実験制御はこの生存期間だけに依存し、具体的な受理則を条件分岐として持たない
    class PolygonOptimizer
    {
      public:
        virtual ~PolygonOptimizer() = default;
        virtual StepResult advance(ClosedPolygon &polygon) = 0;
        virtual double gradient_norm(const ClosedPolygon &polygon) const = 0;
    };

    // エネルギー微分、制約回復、位相安全性という全手法共通の境界だけを集約する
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

    // enum から具象型への対応を一か所へ閉じ、呼び出し側で生成規則を重複させない
    std::unique_ptr<PolygonOptimizer> make_optimizer(const DifferentiableEnergy &energy,
                                                     const EquilateralPolygonManifold &manifold,
                                                     const TopologyGuard &topology_guard,
                                                     double edge_length,
                                                     OptimizerSettings settings = {});

} // 名前空間 phk::flow
