// 閉等辺制約の接空間射影、局所レトラクション、初期等辺化を実装する
// 目的関数と受理規則を含めず、制約残差を単独で検査できる境界を保つ

#include "polygon_manifold.hpp"

#include "closed_polygon.hpp"

#include <Eigen/LU>

#include <algorithm>
#include <cmath>

namespace
{
    bool evaluate_closure(const phk::flow::EdgeVector &trial_edges, double edge_length,
                          const phk::flow::Vec3 &multiplier, phk::flow::EdgeVector &projected_edges,
                          phk::flow::Vec3 &closure_residual, Eigen::Matrix3d &jacobian)
    {
        // 各試行辺 a_i を ell(a_i-lambda)/|a_i-lambda| へ写し、その総和を閉路残差とする
        // lambda は全辺で共有する 3 次元乗数なので、辺数によらず小さい Newton 系で解ける
        projected_edges.resize(trial_edges.size());
        closure_residual = phk::flow::Vec3::Zero();
        jacobian = Eigen::Matrix3d::Zero();
        for (std::size_t i = 0; i < trial_edges.size(); ++i)
        {
            const phk::flow::Vec3 shifted = trial_edges[i] - multiplier;
            const double norm = shifted.norm();
            if (!(norm > 1e-15) || !std::isfinite(norm))
            {
                return false;
            }
            const phk::flow::Vec3 unit = shifted / norm;
            projected_edges[i] = edge_length * unit;
            closure_residual += projected_edges[i];
            // multiplier に関する微分。3 次元系だけを解けば全辺の閉路条件を回復できる
            jacobian -=
                (edge_length / norm) * (Eigen::Matrix3d::Identity() - unit * unit.transpose());
        }
        return closure_residual.allFinite() && jacobian.allFinite();
    }
} // 名前空間

namespace phk::flow
{

    EquilateralPolygonManifold::EquilateralPolygonManifold(double edge_length)
        : edge_length_(edge_length)
    {
    }

    bool EquilateralPolygonManifold::project_tangent(const ClosedPolygon &polygon,
                                                     const EdgeVector &ambient,
                                                     EdgeVector &tangent) const
    {
        if (ambient.size() != polygon.size())
        {
            return false;
        }
        const EdgeVector edges = polygon.edges();
        // 各辺方向の法成分を除いた後も総和が 0 になるよう、共通乗数を解く
        Eigen::Matrix3d multiplier_matrix =
            static_cast<double>(polygon.size()) * Eigen::Matrix3d::Identity();
        Vec3 right_hand_side = Vec3::Zero();
        for (std::size_t i = 0; i < polygon.size(); ++i)
        {
            if (!(edges[i].norm() > 1e-15))
            {
                return false;
            }
            const Vec3 unit = edges[i].normalized();
            const Eigen::Matrix3d normal = unit * unit.transpose();
            multiplier_matrix -= normal;
            right_hand_side += (Eigen::Matrix3d::Identity() - normal) * ambient[i];
        }

        // 非共線配置では乗数系が正則である。FullPivLUで特異な配置を明示的に拒否し、
        // 不定な射影をそのまま最適化へ渡さない
        const Eigen::FullPivLU<Eigen::Matrix3d> decomposition(multiplier_matrix);
        if (!decomposition.isInvertible())
        {
            return false;
        }
        const Vec3 multiplier = decomposition.solve(right_hand_side);
        tangent.resize(polygon.size());
        for (std::size_t i = 0; i < polygon.size(); ++i)
        {
            const Vec3 unit = edges[i].normalized();
            const Vec3 shifted = ambient[i] - multiplier;
            tangent[i] = shifted - unit * unit.dot(shifted);
        }
        return true;
    }

    bool EquilateralPolygonManifold::retract(const ClosedPolygon &polygon,
                                             const EdgeVector &direction, double step_size,
                                             ClosedPolygon &candidate,
                                             RetractionStatistics *statistics) const
    {
        if (statistics != nullptr)
        {
            *statistics = {};
        }
        if (direction.size() != polygon.size())
        {
            return false;
        }
        if (step_size == 0.0)
        {
            // R_e(0)=e を数値的にも厳密にし、不要な Newton 誤差を混入させない
            candidate = polygon;
            return true;
        }
        EdgeVector trial_edges = polygon.edges();
        for (std::size_t i = 0; i < trial_edges.size(); ++i)
        {
            // 接方向でも有限歩では制約面から外れるため、この後で同時制約へ戻す
            trial_edges[i] += step_size * direction[i];
        }

        // 0 は元の多角形を通る局所解の枝に対応し、小さい歩幅で連続な解を選びやすい
        Vec3 multiplier = Vec3::Zero();
        EdgeVector projected_edges;
        Vec3 residual = Vec3::Zero();
        Eigen::Matrix3d jacobian = Eigen::Matrix3d::Zero();
        constexpr std::size_t max_newton_iterations = 32;
        constexpr std::size_t max_damping_attempts = 20;
        // 無次元の相対精度として扱えるよう、閉路許容誤差を辺長で尺度化する
        const double tolerance = 1e-12 * edge_length_;
        for (std::size_t iteration = 0; iteration < max_newton_iterations; ++iteration)
        {
            if (statistics != nullptr)
            {
                ++statistics->newton_iterations;
            }
            if (!evaluate_closure(trial_edges, edge_length_, multiplier, projected_edges, residual,
                                  jacobian))
            {
                return false;
            }
            if (residual.norm() <= tolerance)
            {
                candidate = ClosedPolygon::from_edges(projected_edges);
                // 頂点への再構成後にも辺長と閉路の双方が保たれたことを独立に確認する
                return constraint_error(candidate) <= 2.0 * tolerance;
            }

            const Eigen::FullPivLU<Eigen::Matrix3d> decomposition(jacobian);
            if (!decomposition.isInvertible())
            {
                return false;
            }
            // J delta = -F を解く符号規約で、closure_residual を 0 へ近づける
            const Vec3 newton_step = decomposition.solve(-residual);
            if (!newton_step.allFinite())
            {
                return false;
            }

            // 大きい候補でも残差が確実に減るよう Newton step だけを減衰する
            const double current_norm = residual.norm();
            bool improved = false;
            double damping = 1.0;
            for (std::size_t attempt = 0; attempt < max_damping_attempts; ++attempt)
            {
                EdgeVector damped_edges;
                Vec3 damped_residual = Vec3::Zero();
                Eigen::Matrix3d damped_jacobian = Eigen::Matrix3d::Zero();
                const Vec3 candidate_multiplier = multiplier + damping * newton_step;
                if (evaluate_closure(trial_edges, edge_length_, candidate_multiplier, damped_edges,
                                     damped_residual, damped_jacobian) &&
                    damped_residual.norm() < current_norm)
                {
                    multiplier = candidate_multiplier;
                    improved = true;
                    break;
                }
                damping *= 0.5;
            }
            if (!improved)
            {
                return false;
            }
        }
        return false;
    }

    double EquilateralPolygonManifold::constraint_error(const ClosedPolygon &polygon) const
    {
        // 閉路は ClosedPolygon の構築で満たすため、ここでは最大辺長誤差を代表残差とする
        return polygon.max_edge_error(edge_length_);
    }

    bool EquilateralPolygonManifold::improve_feasibility(const ClosedPolygon &polygon,
                                                         ClosedPolygon &candidate) const
    {
        // 初期化は大域的な補正が必要なので、局所レトラクションと別の反復写像を使う
        EdgeVector edges = polygon.edges();
        if (!project_constraints_once(edges))
        {
            return false;
        }
        candidate = ClosedPolygon::from_edges(edges);
        return true;
    }

    double EquilateralPolygonManifold::edge_length() const
    {
        return edge_length_;
    }

    bool EquilateralPolygonManifold::project_constraints_once(EdgeVector &edges) const
    {
        // 辺長球面と閉路のアフィン部分空間へ交互に移す
        // これは初期値専用であり、最適化中は一次条件を持つレトラクションを使う
        for (Vec3 &edge : edges)
        {
            const double norm = edge.norm();
            if (!(norm > 1e-15))
            {
                return false;
            }
            edge *= edge_length_ / norm;
        }
        Vec3 mean = Vec3::Zero();
        for (const Vec3 &edge : edges)
        {
            mean += edge;
        }
        mean /= static_cast<double>(edges.size());
        for (Vec3 &edge : edges)
        {
            edge -= mean;
        }
        return true;
    }

} // 名前空間 phk::flow
