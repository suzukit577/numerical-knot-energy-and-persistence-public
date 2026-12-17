#pragma once

// 空白区切りまたは CSV 形式の頂点列を、与えられた巡回順のまま読み込む
// 順序推定、尺度正規化、等辺化は呼出側の責務とする

#include "closed_polygon.hpp"

#include <iosfwd>
#include <optional>
#include <string>

namespace phk::flow
{

    std::optional<ClosedPolygon> read_polygon(std::istream &input, std::string &error);

} // 名前空間 phk::flow
