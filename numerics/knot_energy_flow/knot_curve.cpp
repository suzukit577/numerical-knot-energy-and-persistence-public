// 組み込み初期曲線の媒介表示だけを実装する
// 標本化、等辺化、結び目型保存の監視は後段へ分離する

#include "knot_curve.hpp"

#include <cmath>
#include <numeric>

namespace phk::flow
{

    KnotCurve::KnotCurve(Kind kind, std::size_t p, std::size_t q) : kind_(kind), p_(p), q_(q) {}

    std::optional<KnotCurve> KnotCurve::from_name(std::string_view name)
    {
        if (name == "unknot")
        {
            return KnotCurve(Kind::circle, 0, 0);
        }
        if (name == "trefoil")
        {
            return torus(2, 3);
        }
        if (name == "cinquefoil")
        {
            return torus(2, 5);
        }
        if (name == "septfoil")
        {
            return torus(2, 7);
        }
        if (name == "torus-3-4")
        {
            return torus(3, 4);
        }
        if (name == "figure-eight")
        {
            return KnotCurve(Kind::figure_eight, 0, 0);
        }
        return std::nullopt;
    }

    std::optional<KnotCurve> KnotCurve::torus(std::size_t p, std::size_t q)
    {
        // p と q が互いに素でない場合は複数成分のトーラス絡み目になるため、
        // ここでは 1 成分の結び目だけを受け付ける
        if (p < 2 || q < 2 || p > 32 || q > 32 || std::gcd(p, q) != 1)
        {
            return std::nullopt;
        }
        return KnotCurve(Kind::torus, p, q);
    }

    Vec3 KnotCurve::point(double parameter) const
    {
        // 標準公式から意図する初期結び目を与える。流れの安全性検査はその折れ線型を
        // 保つが、初期の結び目型を独立には同定しない
        if (kind_ == Kind::circle)
        {
            // 円は自明結び目の基準例として使う。半径は後段の全長正規化で消える
            return {std::cos(parameter), std::sin(parameter), 0.0};
        }
        if (kind_ == Kind::torus)
        {
            const double p = static_cast<double>(p_);
            const double q = static_cast<double>(q_);
            return {(2.0 + std::cos(q * parameter)) * std::cos(p * parameter),
                    (2.0 + std::cos(q * parameter)) * std::sin(p * parameter),
                    std::sin(q * parameter)};
        }
        return {(2.0 + std::cos(2.0 * parameter)) * std::cos(3.0 * parameter),
                (2.0 + std::cos(2.0 * parameter)) * std::sin(3.0 * parameter),
                std::sin(4.0 * parameter)};
    }

} // 名前空間 phk::flow
