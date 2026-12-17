// 単純立方格子上の組み込み初期値を定義する
// 頂点列の由来と用途は文書へ置き、ここでは閉路と単位格子辺の不変条件を固定する

#include "lattice_knot.hpp"

#include <array>
#include <cstddef>
#include <utility>

namespace phk::flow
{
    namespace
    {
        using LatticeVertex = std::array<int, 3>;

        constexpr std::array<LatticeVertex, 34> TREFOIL_VERTICES = {
            LatticeVertex{0, 0, 0},
            {0, 1, 0},
            {0, 2, 0},
            {1, 2, 0},
            {2, 2, 0},
            {3, 2, 0},
            {3, 1, 0},
            {3, 0, 0},
            {2, 0, 0},
            {1, 0, 0},
            {1, 1, 0},
            {1, 1, 1},
            {0, 1, 1},
            {-1, 1, 1},
            {-1, 1, 0},
            {-1, 2, 0},
            {-1, 3, 0},
            {0, 3, 0},
            {1, 3, 0},
            {2, 3, 0},
            {2, 3, -1},
            {2, 2, -1},
            {2, 1, -1},
            {2, 1, 0},
            {2, 1, 1},
            {3, 1, 1},
            {4, 1, 1},
            {4, 1, 0},
            {4, 0, 0},
            {4, -1, 0},
            {3, -1, 0},
            {2, -1, 0},
            {1, -1, 0},
            {0, -1, 0},
        };

        constexpr std::array<LatticeVertex, 44> FIGURE_EIGHT_VERTICES = {
            LatticeVertex{0, 2, 0},
            {1, 2, 0},
            {2, 2, 0},
            {3, 2, 0},
            {4, 2, 0},
            {4, 1, 0},
            {4, 0, 0},
            {4, -1, 0},
            {4, -2, 0},
            {3, -2, 0},
            {2, -2, 0},
            {1, -2, 0},
            {0, -2, 0},
            {-1, -2, 0},
            {-2, -2, 0},
            {-2, -1, 0},
            {-2, 0, 0},
            {-2, 1, 0},
            {-2, 1, 1},
            {-1, 1, 1},
            {0, 1, 1},
            {1, 1, 1},
            {2, 1, 1},
            {2, 1, 0},
            {2, 1, -1},
            {2, 0, -1},
            {1, 0, -1},
            {0, 0, -1},
            {-1, 0, -1},
            {-1, 0, 0},
            {-1, 0, 1},
            {-2, 0, 1},
            {-3, 0, 1},
            {-4, 0, 1},
            {-4, -1, 1},
            {-4, -1, 0},
            {-4, -1, -1},
            {-3, -1, -1},
            {-2, -1, -1},
            {-1, -1, -1},
            {0, -1, -1},
            {0, -1, 0},
            {0, 0, 0},
            {0, 1, 0},
        };

        template <std::size_t Count>
        constexpr bool has_unit_cubic_edges(const std::array<LatticeVertex, Count> &vertices)
        {
            for (std::size_t i = 0; i < Count; ++i)
            {
                const LatticeVertex &current = vertices[i];
                const LatticeVertex &next = vertices[(i + 1) % Count];
                int coordinate_change = 0;
                for (std::size_t coordinate = 0; coordinate < 3; ++coordinate)
                {
                    const int difference = next[coordinate] - current[coordinate];
                    coordinate_change += difference < 0 ? -difference : difference;
                }
                // Manhattan 距離 1 なら、ちょうど一つの座標だけが ±1 変化する
                if (coordinate_change != 1)
                {
                    return false;
                }
            }
            return true;
        }

        template <std::size_t Count>
        std::vector<Vec3> as_vectors(const std::array<LatticeVertex, Count> &vertices)
        {
            std::vector<Vec3> result;
            result.reserve(Count);
            for (const LatticeVertex &vertex : vertices)
            {
                result.emplace_back(static_cast<double>(vertex[0]), static_cast<double>(vertex[1]),
                                    static_cast<double>(vertex[2]));
            }
            return result;
        }

        static_assert(has_unit_cubic_edges(TREFOIL_VERTICES));
        static_assert(has_unit_cubic_edges(FIGURE_EIGHT_VERTICES));
    } // 名前空間

    LatticeKnot::LatticeKnot(std::vector<Vec3> vertices) : vertices_(std::move(vertices)) {}

    std::optional<LatticeKnot> LatticeKnot::from_name(std::string_view name)
    {
        if (name == "trefoil")
        {
            return LatticeKnot(as_vectors(TREFOIL_VERTICES));
        }
        if (name == "figure-eight")
        {
            return LatticeKnot(as_vectors(FIGURE_EIGHT_VERTICES));
        }
        return std::nullopt;
    }

    ClosedPolygon LatticeKnot::polygon() const
    {
        return ClosedPolygon(vertices_);
    }

} // 名前空間 phk::flow
