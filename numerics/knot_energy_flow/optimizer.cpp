// 最適化法に共通する勾配、候補検査、ベクトル演算と生成処理を実装する
// 個別の探索方向と受理則は各アルゴリズムのモジュールへ委ねる

#include "optimizer.hpp"

#include "closed_polygon.hpp"
#include "conjugate_gradient.hpp"
#include "differentiable_energy.hpp"
#include "polygon_manifold.hpp"
#include "projected_gradient_descent.hpp"
#include "simulated_annealing.hpp"
#include "topology_guard.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <memory>

namespace phk::flow
{

    OptimizerBase::OptimizerBase(const DifferentiableEnergy &energy,
                                 const EquilateralPolygonManifold &manifold,
                                 const TopologyGuard &topology_guard, double edge_length,
                                 OptimizerSettings settings)
        : energy_(energy), manifold_(manifold), topology_guard_(topology_guard),
          edge_length_(edge_length), settings_(settings)
    {
    }

    double OptimizerBase::gradient_norm(const ClosedPolygon &polygon) const
    {
        EdgeVector gradient;
        // 焼きなまし法でも同じ診断量を出し、手法間の比較列を欠損させない
        return riemannian_gradient(polygon, gradient) ? vector_norm(gradient)
                                                      : std::numeric_limits<double>::quiet_NaN();
    }

    bool OptimizerBase::riemannian_gradient(const ClosedPolygon &polygon,
                                            EdgeVector &gradient) const
    {
        EdgeVector ambient;
        // 目的関数は周囲空間の微分、manifold は制約に沿う成分という責務分担を保つ
        return energy_.ambient_edge_gradient(polygon, ambient) &&
               manifold_.project_tangent(polygon, ambient, gradient);
    }

    bool OptimizerBase::gradient_converged(double norm)
    {
        if (!initial_gradient_norm_)
        {
            // 各最適化器の最初のリーマン勾配を相対停止条件の基準に固定する
            initial_gradient_norm_ = norm;
        }
        const double relative_threshold =
            settings_.relative_gradient_tolerance * *initial_gradient_norm_;
        return norm <= std::max(settings_.gradient_tolerance, relative_threshold);
    }

    CandidateStatus
    OptimizerBase::check_candidate(const ClosedPolygon &polygon, const EdgeVector &direction,
                                   double step_size, ClosedPolygon &candidate,
                                   TransitionSafety &safety,
                                   RetractionStatistics &retraction_statistics) const
    {
        // 候補は制約回復、残差確認、連続変形の安全性の順に検査する
        // この順序により、不正な多角形を高価な辺間距離検査へ渡さない
        if (!manifold_.retract(polygon, direction, step_size, candidate, &retraction_statistics) ||
            manifold_.constraint_error(candidate) > 1e-10 * edge_length_)
        {
            return CandidateStatus::retraction_failed;
        }
        safety = topology_guard_.inspect(polygon, candidate);
        return safety.accepted ? CandidateStatus::accepted : CandidateStatus::guard_rejected;
    }

    double OptimizerBase::inner_product(const EdgeVector &first, const EdgeVector &second)
    {
        if (first.size() != second.size())
        {
            // 次元不一致を 0 とすると共役係数や停止判定が成立したように見える
            return std::numeric_limits<double>::quiet_NaN();
        }
        double result = 0.0;
        for (std::size_t index = 0; index < first.size(); ++index)
        {
            result += first[index].dot(second[index]);
        }
        return result;
    }

    double OptimizerBase::vector_norm(const EdgeVector &values)
    {
        const double squared_norm = inner_product(values, values);
        // NaN を 0 に丸めると不正な勾配を停留点と誤認するため、そのまま失敗側へ伝える
        return std::isfinite(squared_norm) && squared_norm >= 0.0
                   ? std::sqrt(squared_norm)
                   : std::numeric_limits<double>::quiet_NaN();
    }

    double OptimizerBase::max_vector_norm(const EdgeVector &values)
    {
        double result = 0.0;
        for (const Vec3 &value : values)
        {
            const double norm = value.norm();
            if (!std::isfinite(norm))
            {
                return std::numeric_limits<double>::quiet_NaN();
            }
            result = std::max(result, norm);
        }
        return result;
    }

    std::unique_ptr<PolygonOptimizer> make_optimizer(const DifferentiableEnergy &energy,
                                                     const EquilateralPolygonManifold &manifold,
                                                     const TopologyGuard &topology_guard,
                                                     double edge_length, OptimizerSettings settings)
    {
        // 具象クラスの選択は factory に限定し、実験ループは同じ状態遷移を使う
        switch (settings.method)
        {
        case OptimizationMethod::gradient_descent:
            return std::make_unique<ProjectedGradientDescent>(energy, manifold, topology_guard,
                                                              edge_length, settings);
        case OptimizationMethod::conjugate_gradient:
            return std::make_unique<RiemannianConjugateGradient>(energy, manifold, topology_guard,
                                                                 edge_length, settings);
        case OptimizationMethod::simulated_annealing:
            return std::make_unique<SimulatedAnnealing>(energy, manifold, topology_guard,
                                                        edge_length, settings);
        }
        return nullptr;
    }

} // 名前空間 phk::flow
