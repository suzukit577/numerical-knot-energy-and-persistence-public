// 媒介曲線から閉多角形を作る二つの標本化規約を実装する
// エネルギー変形では弧長をそろえ、解析的変形では元の媒介変数を保つ

#include "curve_sampling.hpp"

#include <algorithm>
#include <numbers>
#include <utility>
#include <vector>

namespace phk::flow
{

    ClosedPolygon sample_unit_length_curve_by_arclength(const KnotCurve &curve, std::size_t count)
    {
        // 密な標本化後に累積長の逆写像を使い、媒介表示の微分を求めずに
        // 弧長がほぼ一様な標本を得る
        const std::size_t dense_count = std::max<std::size_t>(20'000, 100 * count);
        std::vector<Vec3> dense(dense_count + 1, Vec3::Zero());
        std::vector<double> cumulative(dense_count + 1);
        for (std::size_t i = 0; i <= dense_count; ++i)
        {
            const double parameter = 2.0 * std::numbers::pi_v<double> * static_cast<double>(i) /
                                     static_cast<double>(dense_count);
            dense[i] = curve.point(parameter);
            if (i > 0)
            {
                cumulative[i] = cumulative[i - 1] + (dense[i] - dense[i - 1]).norm();
            }
        }

        std::vector<Vec3> vertices(count, Vec3::Zero());
        for (std::size_t i = 0; i < count; ++i)
        {
            const double target =
                cumulative.back() * static_cast<double>(i) / static_cast<double>(count);
            const auto upper = std::lower_bound(cumulative.begin(), cumulative.end(), target);
            const std::size_t index = static_cast<std::size_t>(upper - cumulative.begin());
            if (index == 0)
            {
                vertices[i] = dense.front();
                continue;
            }
            const double interval = cumulative[index] - cumulative[index - 1];
            const double weight =
                interval > 0.0 ? (target - cumulative[index - 1]) / interval : 0.0;
            vertices[i] = dense[index - 1] * (1.0 - weight) + dense[index] * weight;
        }

        double length = 0.0;
        for (std::size_t i = 0; i < count; ++i)
        {
            length += (vertices[(i + 1) % count] - vertices[i]).norm();
        }
        const Vec3 origin = vertices.front();
        // 先頭のラベル付き頂点を原点に固定し、従来の初期値と数値規約を保つ
        for (Vec3 &vertex : vertices)
        {
            vertex = (vertex - origin) * (1.0 / length);
        }
        return ClosedPolygon(std::move(vertices));
    }

    ClosedPolygon sample_curve_uniformly(const KnotCurve &curve, std::size_t count)
    {
        std::vector<Vec3> vertices(count, Vec3::Zero());
        for (std::size_t i = 0; i < count; ++i)
        {
            const double parameter = 2.0 * std::numbers::pi_v<double> * static_cast<double>(i) /
                                     static_cast<double>(count);
            vertices[i] = curve.point(parameter);
        }
        return ClosedPolygon(std::move(vertices));
    }

} // 名前空間 phk::flow
