#pragma once

// 平面の grid notation を、単純立方格子上の閉多角形へ変換する
// 結び目表の有限データだけを保持し、最適化や結び目型の判定は担当しない

#include "closed_polygon.hpp"

#include <array>
#include <optional>
#include <string_view>
#include <vector>

namespace phk::flow
{

    class GridDiagram
    {
      public:
        static std::optional<GridDiagram> from_name(std::string_view name);

        // 行・列の条件と単一閉路を検査し、壊れた notation なら失敗する
        std::optional<ClosedPolygon> polygon() const;

      private:
        using GridPoint = std::array<int, 2>;

        GridDiagram(int size, std::vector<GridPoint> points);

        int size_;
        std::vector<GridPoint> points_;
    };

} // 名前空間 phk::flow
