// Read two closed polygons and report a CSV shape distance modulo rigid motion, start and
// direction. Parse inputs here. shape_distance handles arclength sampling and optimal rotation.

#include "knot_energy_flow/build_info.hpp"
#include "knot_energy_flow/polygon_io.hpp"
#include "knot_energy_flow/shape_distance.hpp"

#include <charconv>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string>
#include <string_view>

namespace
{
    std::optional<phk::flow::ClosedPolygon> read_file(const char *path, std::string &error)
    {
        std::ifstream input(path);
        if (!input)
        {
            error = "cannot open point file: " + std::string(path);
            return std::nullopt;
        }
        return phk::flow::read_polygon(input, error);
    }
}

int main(int argc, char *argv[])
{
    if (argc == 2 && std::string_view(argv[1]) == "--build-info")
    {
        phk::flow::write_build_info(std::cout);
        return EXIT_SUCCESS;
    }
    std::size_t sample_count = 0;
    if (argc != 4)
    {
        std::cerr << "Usage: knot-shape-distance FIRST SECOND SAMPLES\n";
        return EXIT_FAILURE;
    }
    const auto parsed =
        std::from_chars(argv[3], argv[3] + std::char_traits<char>::length(argv[3]), sample_count);
    if (parsed.ec != std::errc{} || *parsed.ptr != '\0' || sample_count < 16 ||
        sample_count > 2'000)
    {
        std::cerr << "knot-shape-distance: SAMPLES must lie in [16, 2000].\n";
        return EXIT_FAILURE;
    }
    std::string error;
    const auto first = read_file(argv[1], error);
    const auto second = read_file(argv[2], error);
    if (!first || !second)
    {
        std::cerr << "knot-shape-distance: " << error << '\n';
        return EXIT_FAILURE;
    }
    const auto result = phk::flow::procrustes_shape_distance(*first, *second, sample_count);
    if (!result)
    {
        std::cerr << "knot-shape-distance: failed to compare the polygons.\n";
        return EXIT_FAILURE;
    }
    std::cout << std::setprecision(std::numeric_limits<double>::max_digits10)
              << "rms_distance,cyclic_shift,reversed\n"
              << result->rms_distance << ',' << result->cyclic_shift << ','
              << (result->reversed ? 1 : 0) << '\n';
    return EXIT_SUCCESS;
}
