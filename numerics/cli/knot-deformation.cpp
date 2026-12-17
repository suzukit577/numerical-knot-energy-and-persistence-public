// Usage: knot-deformation KNOT N FRAMES [PARAMETER_START PARAMETER_END SAMPLING]
// Parse arguments and write CSV. The library defines the curves and linear maps.

#include "knot_energy_flow/build_info.hpp"
#include "knot_energy_flow/curve_sampling.hpp"
#include "knot_energy_flow/knot_curve.hpp"
#include "knot_energy_flow/linear_deformation.hpp"

#include <charconv>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <locale>
#include <sstream>
#include <string_view>
#include <system_error>

namespace
{
    using phk::flow::KnotCurve;
    using phk::flow::PositiveLinearDeformation;
    using phk::flow::sample_curve_uniformly;
    using phk::flow::sample_unit_length_curve_by_arclength;

    bool parse_count(std::string_view text, std::uint64_t lower, std::uint64_t upper,
                     std::uint64_t &value)
    {
        const auto result = std::from_chars(text.data(), text.data() + text.size(), value);
        return result.ec == std::errc{} && result.ptr == text.data() + text.size() &&
               lower <= value && value <= upper;
    }

    bool parse_parameter(const char *text, double &value)
    {
        // The classic locale keeps multistart settings independent of local decimal separators.
        std::istringstream input(text);
        input.imbue(std::locale::classic());
        input >> std::noskipws >> value;
        return !input.fail() && input.eof() && std::isfinite(value) && std::abs(value) <= 4.0;
    }

    int input_error(std::string_view message)
    {
        std::cerr << "knot-deformation: " << message << '\n'
                  << "Usage: knot-deformation KNOT N FRAMES"
                     " [PARAMETER_START PARAMETER_END SAMPLING]\n"
                  << "SAMPLING: uniform|arclength\n"
                  << "KNOT: unknot|trefoil|figure-eight|cinquefoil|septfoil|torus-3-4\n";
        return EXIT_FAILURE;
    }

} // namespace

int main(int argc, char *argv[])
{
    if (argc == 2 && std::string_view(argv[1]) == "--build-info")
    {
        phk::flow::write_build_info(std::cout);
        return EXIT_SUCCESS;
    }
    if (argc != 4 && argc != 7)
    {
        return input_error("invalid number of arguments.");
    }
    const std::string_view knot(argv[1]);
    std::uint64_t count = 0;
    std::uint64_t frame_count = 0;
    double parameter_start = 0.15;
    double parameter_end = 1.15;
    std::string_view sampling = "uniform";
    const auto curve = KnotCurve::from_name(knot);
    if (!curve || !parse_count(argv[2], 8, 100'000, count) ||
        !parse_count(argv[3], 2, 10'000, frame_count))
    {
        return input_error("invalid knot, N, or FRAMES.");
    }
    if (argc == 7)
    {
        sampling = argv[6];
        if (!parse_parameter(argv[4], parameter_start) ||
            !parse_parameter(argv[5], parameter_end) || !(parameter_start < parameter_end) ||
            (sampling != "uniform" && sampling != "arclength"))
        {
            return input_error("invalid parameter interval or sampling rule.");
        }
    }
    const auto base =
        sampling == "arclength"
            ? sample_unit_length_curve_by_arclength(*curve, static_cast<std::size_t>(count))
            : sample_curve_uniformly(*curve, static_cast<std::size_t>(count));
    const PositiveLinearDeformation deformation(base);

    std::cout.imbue(std::locale::classic());
    std::cout << std::setprecision(std::numeric_limits<double>::max_digits10);
    std::cout << "frame,time,parameter,vertex,x,y,z,ambient_determinant,polygon_length\n";
    for (std::uint64_t frame = 0; frame < frame_count; ++frame)
    {
        const double time = static_cast<double>(frame) / static_cast<double>(frame_count - 1);
        // Keep the legacy interval. Explicit intervals must also stay within GL^+(3) throughout.
        const double parameter = parameter_start + (parameter_end - parameter_start) * time;
        const auto snapshot = deformation.at(parameter);
        const double normalized_length = snapshot.polygon.length();
        for (std::size_t vertex = 0; vertex < snapshot.polygon.size(); ++vertex)
        {
            const auto &point = snapshot.polygon.vertices()[vertex];
            std::cout << frame << ',' << time << ',' << parameter << ',' << vertex << ','
                      << point.x() << ',' << point.y() << ',' << point.z() << ','
                      << snapshot.ambient_determinant << ',' << normalized_length << '\n';
        }
    }
    return std::cout ? EXIT_SUCCESS : EXIT_FAILURE;
}
