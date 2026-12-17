#pragma once

// ラベル付き閉多角形の座標、表現変換、制約に依存しない幾何量
// 媒介曲線の標本化と等辺制約の回復は、それぞれ専用モジュールへ分離する

#include "types.hpp"

#include <cstddef>
#include <optional>
#include <vector>

namespace phk::flow
{

    struct ClearanceWitness
    {
        double distance = 0.0;
        std::size_t first_edge = 0;
        std::size_t second_edge = 0;
        std::size_t index_separation = 0;
    };

    struct ClearanceReport
    {
        ClearanceWitness witness;
        // lower_bound は全対象辺対の保守的下界の最小値で、witness と別の辺対でもよい
        double lower_bound = 0.0;
    };

    class ClosedPolygon
    {
      public:
        // 頂点ラベルは巡回的であり、辺 i は頂点 i と i + 1 mod N を結ぶ
        explicit ClosedPolygon(std::vector<Vec3> vertices);

        static ClosedPolygon from_edges(const EdgeVector &edges);

        std::size_t size() const;
        const std::vector<Vec3> &vertices() const;
        EdgeVector edges() const;
        std::optional<ClosedPolygon> normalized(double target_length) const;
        std::optional<ClosedPolygon> subdivided(std::size_t factor) const;
        std::optional<ClosedPolygon> resampled_by_arclength(std::size_t count) const;

        double length() const;
        double max_edge_error(double edge_length) const;
        ClearanceReport clearance_report(std::size_t minimum_index_separation = 2) const;
        ClearanceWitness clearance_witness(std::size_t minimum_index_separation = 2) const;
        double clearance() const;
        double clearance_lower_bound() const;
        double max_displacement(const ClosedPolygon &other) const;

      private:
        std::vector<Vec3> vertices_;
    };

} // 名前空間 phk::flow
