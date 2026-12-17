// Read a closed polygon from stdin and write equal-arclength samples to stdout.
// Use connectivity only to sample points, isolating the effect of sample count on PH.

#include "knot_energy_flow/build_info.hpp"
#include "knot_energy_flow/polygon_io.hpp"

#include <charconv>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string>
#include <string_view>

int main(int argc, char *argv[])
{
    if (argc == 2 && std::string_view(argv[1]) == "--build-info")
    {
        phk::flow::write_build_info(std::cout);
        return EXIT_SUCCESS;
    }
    std::size_t sample_count = 0;
    if (argc != 2)
    {
        std::cerr << "Usage: knot-resample-polygon SAMPLES < points.txt\n";
        return EXIT_FAILURE;
    }
    const auto parsed =
        std::from_chars(argv[1], argv[1] + std::char_traits<char>::length(argv[1]), sample_count);
    if (parsed.ec != std::errc{} || *parsed.ptr != '\0' || sample_count < 16 ||
        sample_count > 2'000)
    {
        std::cerr << "knot-resample-polygon: SAMPLES must lie in [16, 2000].\n";
        return EXIT_FAILURE;
    }
    std::string error;
    const auto polygon = phk::flow::read_polygon(std::cin, error);
    const auto sampled = polygon ? polygon->resampled_by_arclength(sample_count) : std::nullopt;
    if (!sampled)
    {
        std::cerr << "knot-resample-polygon: " << error << '\n';
        return EXIT_FAILURE;
    }
    std::cout << std::setprecision(std::numeric_limits<double>::max_digits10);
    for (const phk::flow::Vec3 &point : sampled->vertices())
    {
        std::cout << point.x() << ' ' << point.y() << ' ' << point.z() << '\n';
    }
    return EXIT_SUCCESS;
}
