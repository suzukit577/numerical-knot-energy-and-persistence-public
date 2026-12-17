// Check external vertex syntax and basic geometric conditions.
// Keep vertex order, scale and edge lengths as supplied.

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
            // Parse both NumPy whitespace and CSV as three-column input.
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
            // Closure automatically joins the last point to the first. Repeating the first
            // point at the end would create a zero-length edge, so reject it.
            if ((next - current).squaredNorm() <= 1e-30)
            {
                error = "consecutive vertices must be distinct; do not repeat the first vertex";
                return std::nullopt;
            }
        }
        return ClosedPolygon(std::move(vertices));
    }

} // namespace phk::flow
