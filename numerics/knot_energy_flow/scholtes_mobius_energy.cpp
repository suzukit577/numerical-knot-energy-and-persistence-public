// Scholtes の式 (2) を等辺多角形へ特化して評価する
// 固定等辺制約上の勾配は Fukuhara 型指数 2 との恒等式から得る

#include "scholtes_mobius_energy.hpp"

#include "closed_polygon.hpp"
#include "fukuhara_energy.hpp"

#include <algorithm>
#include <limits>

namespace phk::flow
{

    ScholtesMobiusEnergy::ScholtesMobiusEnergy(double edge_length) : edge_length_(edge_length) {}

    double ScholtesMobiusEnergy::value(const ClosedPolygon &polygon) const
    {
        const double edge_squared = edge_length_ * edge_length_;
        const std::vector<Vec3> &vertices = polygon.vertices();
        double result = 0.0;
        for (std::size_t i = 0; i < polygon.size(); ++i)
        {
            for (std::size_t j = i + 1; j < polygon.size(); ++j)
            {
                const double chord_squared = (vertices[i] - vertices[j]).squaredNorm();
                if (!(chord_squared > 1e-30))
                {
                    return std::numeric_limits<double>::infinity();
                }
                const std::size_t separation = j - i;
                const std::size_t short_arc = std::min(separation, polygon.size() - separation);
                const double intrinsic_index = static_cast<double>(short_arc);
                // 原論文の順序付き二重和を、順序なし頂点対の和として 2 倍して評価する
                result +=
                    2.0 * edge_squared / chord_squared - 2.0 / (intrinsic_index * intrinsic_index);
            }
        }
        return result;
    }

    bool ScholtesMobiusEnergy::ambient_edge_gradient(const ClosedPolygon &polygon,
                                                     EdgeVector &gradient) const
    {
        // 固定等辺制約上では E_disc = 4 h^2 E_{N,2} - C_N となり、C_N は
        // 配置に依存しないため、同じ周囲勾配を正の定数倍して再利用できる
        const FukuharaEnergy quadratic_part(2.0);
        if (!quadratic_part.ambient_edge_gradient(polygon, gradient))
        {
            return false;
        }
        const double scale = 4.0 * edge_length_ * edge_length_;
        for (Vec3 &value : gradient)
        {
            value *= scale;
        }
        return true;
    }

} // 名前空間 phk::flow
