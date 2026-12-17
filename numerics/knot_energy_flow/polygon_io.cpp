// 外部頂点列の構文と最小限の幾何条件だけを検査する
// 頂点順序の推定、尺度正規化、等辺化は行わず、入力の意味を暗黙に変えない

#include "polygon_io.hpp"

#include <algorithm>
#include <cmath>
#include <istream>
#include <locale>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace phk::flow
{

    std::optional<ClosedPolygon> read_polygon(std::istream &input, std::string &error)
    {
        input.imbue(std::locale::classic());
        std::vector<Vec3> vertices;
        std::string line;
        std::size_t line_number = 0;
        while (std::getline(input, line))
        {
            ++line_number;
            const std::size_t comment = line.find('#');
            if (comment != std::string::npos)
            {
                line.erase(comment);
            }
            // NumPy の空白区切りと一般的な CSV の双方を、同じ 3 列入力へ正規化する
            std::replace(line.begin(), line.end(), ',', ' ');
            std::istringstream row(line);
            row.imbue(std::locale::classic());
            row >> std::ws;
            if (row.eof())
            {
                continue;
            }
            Vec3 vertex = Vec3::Zero();
            if (!(row >> vertex.x() >> vertex.y() >> vertex.z()))
            {
                error = "line " + std::to_string(line_number) + " must contain three numbers";
                return std::nullopt;
            }
            row >> std::ws;
            if (!row.eof() || !vertex.allFinite())
            {
                error =
                    "line " + std::to_string(line_number) + " contains extra or non-finite values";
                return std::nullopt;
            }
            vertices.push_back(vertex);
        }
        if (!input.eof() && input.fail())
        {
            error = "failed while reading the point file";
            return std::nullopt;
        }
        if (vertices.size() < 16 || vertices.size() > 2'000)
        {
            error = "the point file must contain between 16 and 2000 vertices";
            return std::nullopt;
        }
        for (std::size_t i = 0; i < vertices.size(); ++i)
        {
            const Vec3 &current = vertices[i];
            const Vec3 &next = vertices[(i + 1) % vertices.size()];
            // 閉路は最後の点と最初の点を自動で結ぶ。先頭点を末尾に重ねた入力も
            // 長さ 0 の辺を作るため、ここで拒否する
            if ((next - current).squaredNorm() <= 1e-30)
            {
                error = "consecutive vertices must be distinct; do not repeat the first vertex";
                return std::nullopt;
            }
        }
        return ClosedPolygon(std::move(vertices));
    }

} // 名前空間 phk::flow
