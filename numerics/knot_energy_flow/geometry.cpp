// 線分間距離だけを実装し、多角形の隣接判定や状態管理から分離する
// 位相監視と Python 側の独立照合が同じ幾何量を比較するための基礎となる

#include "geometry.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

namespace phk::flow
{
    namespace
    {
        constexpr double relative_parallel_tolerance = 1e-12;

        double point_segment_squared_distance(const Vec3 &point, const Vec3 &first,
                                              const Vec3 &second)
        {
            const Vec3 direction = second - first;
            const double squared_length = direction.squaredNorm();
            if (!(squared_length > 0.0))
            {
                return (point - first).squaredNorm();
            }
            const double parameter =
                std::clamp((point - first).dot(direction) / squared_length, 0.0, 1.0);
            return (point - (first + parameter * direction)).squaredNorm();
        }

        double candidate_squared_distance(const Vec3 &w, const Vec3 &u, const Vec3 &v,
                                          double first_parameter, double second_parameter)
        {
            return (w + first_parameter * u - second_parameter * v).squaredNorm();
        }
    } // 名前空間

    SegmentDistanceEstimate estimate_segment_distance(const Vec3 &a, const Vec3 &b, const Vec3 &c,
                                                      const Vec3 &d)
    {
        // 制約付き二次問題の最小値は、四つの境界候補と、内部に入る停留点の
        // いずれかで達成される。この候補列挙は平行分岐で一方の端点へ固定しない
        const Vec3 u = b - a;
        const Vec3 v = d - c;
        const Vec3 w = a - c;
        const double aa = u.dot(u);
        const double bb = u.dot(v);
        const double cc = v.dot(v);
        const double dd = u.dot(w);
        const double ee = v.dot(w);
        // 差の形 aa*cc-bb^2 より外積ノルムの方が、ほぼ平行な場合の桁落ちを抑える
        // FMA で積の差を一度だけ丸め、Eigen/Geometry への追加依存も避ける
        const double cross_x = std::fma(u.y(), v.z(), -u.z() * v.y());
        const double cross_y = std::fma(u.z(), v.x(), -u.x() * v.z());
        const double cross_z = std::fma(u.x(), v.y(), -u.y() * v.x());
        const double determinant =
            std::fma(cross_x, cross_x, std::fma(cross_y, cross_y, cross_z * cross_z));
        const double gram_scale = aa * cc;
        const double relative_determinant = gram_scale > 0.0 ? determinant / gram_scale : 1.0;
        const bool near_parallel =
            gram_scale > 0.0 && relative_determinant <= relative_parallel_tolerance;

        double squared_distance = std::min(
            {point_segment_squared_distance(a, c, d), point_segment_squared_distance(b, c, d),
             point_segment_squared_distance(c, a, b), point_segment_squared_distance(d, a, b)});

        if (determinant > 0.0)
        {
            const double first_parameter = std::fma(bb, ee, -cc * dd) / determinant;
            const double second_parameter = std::fma(aa, ee, -bb * dd) / determinant;
            if (first_parameter >= 0.0 && first_parameter <= 1.0 && second_parameter >= 0.0 &&
                second_parameter <= 1.0)
            {
                squared_distance =
                    std::min(squared_distance, candidate_squared_distance(w, u, v, first_parameter,
                                                                          second_parameter));
            }
        }

        // 負の丸めだけを 0 へ戻す。固定絶対閾値で正の距離を消さない
        squared_distance = std::max(0.0, squared_distance);
        const double distance = std::sqrt(squared_distance);

        // 入力を一様拡大・縮小しても判定が変わらないよう、丸め余裕も幾何量と同じ尺度にする
        const double geometric_scale =
            std::max({u.norm(), v.norm(), w.norm(), (b - c).norm(), (a - d).norm(),
                      std::numeric_limits<double>::min()});
        if (near_parallel)
        {
            // cd を u に平行な代理線分へ置き換える。対応点の移動は
            // |v-v_parallel| 以下なので、代理線分までの距離からこれを引けば真の下界になる
            if (!(aa > 0.0))
            {
                return {.distance = distance, .lower_bound = 0.0, .near_parallel = true};
            }
            const Vec3 parallel_direction = (bb / aa) * u;
            const Vec3 surrogate_end = c + parallel_direction;
            const double surrogate_squared =
                std::min({point_segment_squared_distance(a, c, surrogate_end),
                          point_segment_squared_distance(b, c, surrogate_end),
                          point_segment_squared_distance(c, a, b),
                          point_segment_squared_distance(surrogate_end, a, b)});
            const double surrogate_distance = std::sqrt(std::max(0.0, surrogate_squared));
            const double approximation_error = (v - parallel_direction).norm();
            const double allowance =
                256.0 * std::numeric_limits<double>::epsilon() * geometric_scale;
            return {.distance = distance,
                    .lower_bound =
                        std::max(0.0, surrogate_distance - approximation_error - allowance),
                    .near_parallel = true};
        }
        // 非退化系では条件数に比例する丸め余裕を差し引き、guard は下界だけを使う
        const double conditioning = gram_scale > 0.0 ? std::max(relative_determinant, 1e-15) : 1.0;
        const double roundoff_allowance =
            128.0 * std::numeric_limits<double>::epsilon() * geometric_scale / conditioning;
        return {.distance = distance,
                .lower_bound = std::max(0.0, distance - roundoff_allowance),
                .near_parallel = false};
    }

    double segment_distance(const Vec3 &a, const Vec3 &b, const Vec3 &c, const Vec3 &d)
    {
        return estimate_segment_distance(a, b, c, d).distance;
    }

} // 名前空間 phk::flow
