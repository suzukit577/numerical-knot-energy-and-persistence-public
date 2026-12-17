// 正の行列式をもつ上三角線形写像を閉多角形へ適用する
// 変形後の全長を 1 にそろえ、写像全体の行列式も同じ尺度で返す

#include "linear_deformation.hpp"

#include <cmath>
#include <utility>
#include <vector>

namespace phk::flow
{
    namespace
    {
        std::vector<Vec3> centered_vertices(const ClosedPolygon &polygon)
        {
            std::vector<Vec3> vertices = polygon.vertices();
            Vec3 centroid = Vec3::Zero();
            for (const Vec3 &vertex : vertices)
            {
                centroid += vertex;
            }
            centroid /= static_cast<double>(vertices.size());
            for (Vec3 &vertex : vertices)
            {
                vertex -= centroid;
            }
            return vertices;
        }

        Vec3 apply_positive_map(const Vec3 &point, double parameter)
        {
            // 上三角部分の行列式は対角成分の積 exp(0.30 * parameter) になる
            const double dx = std::exp(0.55 * parameter);
            const double dy = std::exp(-0.40 * parameter);
            const double dz = std::exp(0.15 * parameter);
            return {
                dx * point.x() + 0.55 * parameter * dy * point.y(),
                dy * point.y() + 0.35 * parameter * dz * point.z(),
                dz * point.z(),
            };
        }
    } // 名前空間

    PositiveLinearDeformation::PositiveLinearDeformation(ClosedPolygon base_polygon)
        : centered_base_(centered_vertices(base_polygon))
    {
    }

    LinearDeformationFrame PositiveLinearDeformation::at(double parameter) const
    {
        std::vector<Vec3> transformed;
        transformed.reserve(centered_base_.size());
        for (const Vec3 &vertex : centered_base_.vertices())
        {
            transformed.push_back(apply_positive_map(vertex, parameter));
        }

        // 理論上は線形写像が重心 0 を保つが、浮動小数点の総和誤差をフレーム間で
        // 持ち越さないため、出力前に重心をもう一度そろえる
        ClosedPolygon centered(centered_vertices(ClosedPolygon(std::move(transformed))));
        const double scale = 1.0 / centered.length();
        std::vector<Vec3> normalized = centered.vertices();
        for (Vec3 &vertex : normalized)
        {
            vertex *= scale;
        }

        // 3 次元の一様拡大縮小は行列式へ scale^3 を乗じる
        const double determinant = std::exp(0.30 * parameter) * scale * scale * scale;
        return {ClosedPolygon(std::move(normalized)), determinant};
    }

} // 名前空間 phk::flow
