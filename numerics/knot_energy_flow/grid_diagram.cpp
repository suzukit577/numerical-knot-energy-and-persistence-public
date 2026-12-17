// Separate horizontal and vertical grid segments by height to construct a lattice cycle.
// Place vertical segments above horizontal ones to implement the crossing convention.

#include "grid_diagram.hpp"

#include <algorithm>
#include <array>
#include <map>
#include <set>
#include <utility>
#include <vector>

namespace phk::flow
{
    namespace
    {
        using LatticeVertex = std::array<int, 3>;
        using Adjacency = std::map<LatticeVertex, std::vector<LatticeVertex>>;

        void add_edge(Adjacency &adjacency, const LatticeVertex &first, const LatticeVertex &second)
        {
            adjacency[first].push_back(second);
            adjacency[second].push_back(first);
        }

        bool add_axis_segment(Adjacency &adjacency, LatticeVertex current, const LatticeVertex &end)
        {
            int axis = -1;
            for (int coordinate = 0; coordinate < 3; ++coordinate)
            {
                if (current[coordinate] == end[coordinate])
                {
                    continue;
                }
                if (axis >= 0)
                {
                    return false;
                }
                axis = coordinate;
            }
            if (axis < 0)
            {
                return false;
            }
            const int step = current[axis] < end[axis] ? 1 : -1;
            while (current != end)
            {
                LatticeVertex next = current;
                next[axis] += step;
                add_edge(adjacency, current, next);
                current = next;
            }
            return true;
        }

        std::optional<ClosedPolygon> traverse_cycle(const Adjacency &adjacency)
        {
            if (adjacency.empty())
            {
                return std::nullopt;
            }
            for (const auto &[vertex, neighbors] : adjacency)
            {
                (void)vertex;
                // Degree two excludes local branches and endpoints in the closed lattice graph.
                if (neighbors.size() != 2)
                {
                    return std::nullopt;
                }
            }

            const LatticeVertex start = adjacency.begin()->first;
            LatticeVertex previous = start;
            LatticeVertex current = adjacency.at(start).front();
            std::vector<Vec3> vertices;
            vertices.reserve(adjacency.size());
            vertices.emplace_back(start[0], start[1], start[2]);
            while (current != start && vertices.size() < adjacency.size())
            {
                vertices.emplace_back(current[0], current[1], current[2]);
                const auto &neighbors = adjacency.at(current);
                const LatticeVertex next = neighbors[0] == previous ? neighbors[1] : neighbors[0];
                previous = current;
                current = next;
            }
            // Traversal sees just the starting component. Check that it visits every vertex exactly
            // once.
            if (current != start || vertices.size() != adjacency.size())
            {
                return std::nullopt;
            }
            return ClosedPolygon(std::move(vertices));
        }
    } // namespace

    GridDiagram::GridDiagram(int size, std::vector<GridPoint> points)
        : size_(size), points_(std::move(points))
    {
    }

    std::optional<GridDiagram> GridDiagram::from_name(std::string_view name)
    {
        // Grid notation from database-knotinfo 2026.12.7. See docs/input-data.md for
        // the source, extraction procedure and GPL terms.
        if (name == "5_2")
        {
            return GridDiagram(7, {{1, 1},
                                   {1, 6},
                                   {2, 5},
                                   {2, 7},
                                   {3, 4},
                                   {3, 6},
                                   {4, 2},
                                   {4, 5},
                                   {5, 1},
                                   {5, 3},
                                   {6, 2},
                                   {6, 4},
                                   {7, 3},
                                   {7, 7}});
        }
        if (name == "6_1")
        {
            return GridDiagram(8, {{1, 1},
                                   {1, 6},
                                   {2, 5},
                                   {2, 7},
                                   {3, 6},
                                   {3, 8},
                                   {4, 4},
                                   {4, 7},
                                   {5, 3},
                                   {5, 5},
                                   {6, 2},
                                   {6, 4},
                                   {7, 1},
                                   {7, 3},
                                   {8, 2},
                                   {8, 8}});
        }
        if (name == "6_2")
        {
            return GridDiagram(8, {{1, 1},
                                   {1, 6},
                                   {2, 3},
                                   {2, 7},
                                   {3, 6},
                                   {3, 8},
                                   {4, 2},
                                   {4, 4},
                                   {5, 3},
                                   {5, 5},
                                   {6, 4},
                                   {6, 7},
                                   {7, 1},
                                   {7, 5},
                                   {8, 2},
                                   {8, 8}});
        }
        if (name == "6_3")
        {
            return GridDiagram(8, {{1, 2},
                                   {1, 8},
                                   {2, 1},
                                   {2, 6},
                                   {3, 3},
                                   {3, 7},
                                   {4, 2},
                                   {4, 6},
                                   {5, 4},
                                   {5, 8},
                                   {6, 3},
                                   {6, 5},
                                   {7, 4},
                                   {7, 7},
                                   {8, 1},
                                   {8, 5}});
        }
        return std::nullopt;
    }

    std::optional<ClosedPolygon> GridDiagram::polygon() const
    {
        if (size_ < 2 || points_.size() != static_cast<std::size_t>(2 * size_) ||
            std::set<GridPoint>(points_.begin(), points_.end()).size() != points_.size())
        {
            return std::nullopt;
        }
        std::vector<std::vector<int>> rows(static_cast<std::size_t>(size_ + 1));
        std::vector<std::vector<int>> columns(static_cast<std::size_t>(size_ + 1));
        for (const GridPoint &point : points_)
        {
            const int x = point[0];
            const int y = point[1];
            if (x < 1 || x > size_ || y < 1 || y > size_)
            {
                return std::nullopt;
            }
            rows[y].push_back(x);
            columns[x].push_back(y);
        }

        Adjacency adjacency;
        for (int coordinate = 1; coordinate <= size_; ++coordinate)
        {
            auto &row = rows[coordinate];
            auto &column = columns[coordinate];
            if (row.size() != 2 || column.size() != 2)
            {
                return std::nullopt;
            }
            std::sort(row.begin(), row.end());
            std::sort(column.begin(), column.end());
            // Lift vertical segments to z=1 and leave horizontal ones at z=0 to separate crossings.
            if (!add_axis_segment(adjacency, {row[0], coordinate, 0}, {row[1], coordinate, 0}) ||
                !add_axis_segment(adjacency, {coordinate, column[0], 1},
                                  {coordinate, column[1], 1}))
            {
                return std::nullopt;
            }
        }
        for (const GridPoint &point : points_)
        {
            if (!add_axis_segment(adjacency, {point[0], point[1], 0}, {point[0], point[1], 1}))
            {
                return std::nullopt;
            }
        }
        return traverse_cycle(adjacency);
    }

} // namespace phk::flow
