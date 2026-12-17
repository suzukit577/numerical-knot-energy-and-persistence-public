// Polak–Ribière+ 方向、射影ベクトル輸送、Armijo 直線探索を実装する
// 履歴が不適切な場合は負勾配へ再始動し、降下方向という不変条件を保つ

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
            // 異なる基点の接ベクトルは直接加えず、現在点の接空間へ射影して輸送する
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
                // PR+ は負の係数を 0 に切り上げ、必要なとき自動的に最急降下へ再始動する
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
            // PR+ でも丸め誤差や曲率で非降下方向になり得るため、その場で履歴を捨てる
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

        // 全体ノルムではなく最大辺成分で尺度化し、どの辺も初期変位上限を超えないようにする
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
                // レトラクション上の一階モデルに対して Armijo の十分減少を課す
                const double threshold =
                    current_energy + settings_.armijo_constant * step_size * directional_derivative;
                if (std::isfinite(candidate_energy) && candidate_energy <= threshold)
                {
                    // 次反復では新しい基点へ輸送するため、移動前の接ベクトルを履歴として保存する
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
            // 方向は保ったまま局所モデルが妥当になるまで候補だけを縮小する
            step_size *= 0.5;
        }

        has_history_ = false;
        result.status = OptimizationStatus::step_rejected;
        return result;
    }

} // 名前空間 phk::flow
