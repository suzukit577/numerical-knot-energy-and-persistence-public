#pragma once

// 結び目エネルギー流で共有する固定次元の線形代数型
// 幾何、制約、最適化で同じEigen型を使い、層ごとのコピーや変換を避ける

#include <Eigen/Core>

#include <vector>

namespace phk::flow
{

    using Vec3 = Eigen::Vector3d;
    // 辺ラベルを巡回順に保つ。閉路条件を課す前は、末尾も含む N 成分を持たせる
    using EdgeVector = std::vector<Vec3>;

} // 名前空間 phk::flow
