// Run monitored descent from lattice knots, parametric curves or a list of vertices.
// Parse arguments and construct inputs here. EnergyFlowExperiment runs the iterations.

#include "knot_energy_flow/build_info.hpp"
#include "knot_energy_flow/closed_polygon.hpp"
#include "knot_energy_flow/curve_sampling.hpp"
#include "knot_energy_flow/experiment.hpp"
#include "knot_energy_flow/grid_diagram.hpp"
#include "knot_energy_flow/knot_curve.hpp"
#include "knot_energy_flow/lattice_knot.hpp"
#include "knot_energy_flow/polygon_io.hpp"

#include <charconv>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <limits>
#include <locale>
#include <optional>
#include <sstream>
#include <string>
#include <string_view>
#include <system_error>

namespace
{
    using phk::flow::ClosedPolygon;
    using phk::flow::EnergyFlowExperiment;
    using phk::flow::EnergyKind;
    using phk::flow::GridDiagram;
    using phk::flow::KnotCurve;
    using phk::flow::LatticeKnot;
    using phk::flow::OptimizationMethod;
    using phk::flow::OptimizerSettings;
    using phk::flow::sample_unit_length_curve_by_arclength;
    using phk::flow::StepRule;

    std::optional<EnergyKind> energy_kind_from_name(std::string_view name)
    {
        // Map command-line strings to enums before they reach the experiment.
        if (name == "scholtes")
        {
            return EnergyKind::scholtes;
        }
        if (name == "fukuhara")
        {
            return EnergyKind::fukuhara;
        }
        return std::nullopt;
    }

    bool optimizer_from_name(std::string_view name, OptimizerSettings &settings)
    {
        // Keep short legacy names as aliases for saved commands. Document the long names.
        if (name == "gradient-descent" || name == "backtracking")
        {
            settings.method = OptimizationMethod::gradient_descent;
            settings.step_rule = StepRule::backtracking;
            return true;
        }
        if (name == "fixed-step" || name == "fixed")
        {
            settings.method = OptimizationMethod::gradient_descent;
            settings.step_rule = StepRule::fixed;
            return true;
        }
        if (name == "conjugate-gradient")
        {
            settings.method = OptimizationMethod::conjugate_gradient;
            return true;
        }
        if (name == "simulated-annealing")
        {
            settings.method = OptimizationMethod::simulated_annealing;
            return true;
        }
        return false;
    }

    bool parse_count(std::string_view text, std::uint64_t lower, std::uint64_t upper,
                     std::uint64_t &value)
    {
        const auto result = std::from_chars(text.data(), text.data() + text.size(), value);
        return result.ec == std::errc{} && result.ptr == text.data() + text.size() &&
               lower <= value && value <= upper;
    }

    bool parse_positive_double(const char *text, double &value, double upper = 64.0)
    {
        // The classic locale keeps the command grammar consistent across machines.
        std::istringstream input(text);
        input.imbue(std::locale::classic());
        input >> std::noskipws >> value;
        return !input.fail() && input.eof() && std::isfinite(value) && value > 0.0 &&
               value <= upper;
    }

    bool parse_nonnegative_double(const char *text, double &value, double upper = 1.0)
    {
        std::istringstream input(text);
        input.imbue(std::locale::classic());
        input >> std::noskipws >> value;
        return !input.fail() && input.eof() && std::isfinite(value) && value >= 0.0 &&
               value <= upper;
    }

    int input_error(std::string_view message)
    {
        std::cerr << "knot-energy-flow: " << message << '\n'
                  << "Usage:\n"
                  << "  knot-energy-flow curve NAME N FRAMES STEPS [ENERGY] EXPONENT [TOLERANCE]\n"
                  << "  knot-energy-flow lattice NAME FRAMES STEPS [ENERGY] EXPONENT [TOLERANCE]\n"
                  << "  knot-energy-flow lattice-subdivided NAME FACTOR FRAMES STEPS [ENERGY] "
                     "EXPONENT [TOLERANCE]\n"
                  << "  knot-energy-flow grid NAME FRAMES STEPS [ENERGY] EXPONENT [TOLERANCE]\n"
                  << "  knot-energy-flow grid-subdivided NAME FACTOR FRAMES STEPS [ENERGY] "
                     "EXPONENT [TOLERANCE]\n"
                  << "  knot-energy-flow torus P Q N FRAMES STEPS [ENERGY] EXPONENT [TOLERANCE]\n"
                  << "  knot-energy-flow points FILE FRAMES STEPS [ENERGY] EXPONENT [TOLERANCE]\n"
                  << "  knot-energy-flow INPUT ... --frames N --steps-per-frame N --energy NAME "
                     "--exponent A [OPTIONS]\n"
                  << "  Optional suffix: [TOLERANCE [METHOD [FIXED_STEP [SEED "
                     "[TEMPERATURE [COOLING [MIN_TEMPERATURE [ANNEALING_FRACTION]]]]]]]]\n"
                  << "  METHOD: gradient-descent|fixed-step|conjugate-gradient|"
                     "simulated-annealing\n"
                  << "  FRAMES is an upper bound; convergence or optimizer failure stops early.\n"
                  << "  ENERGY: scholtes|fukuhara\n"
                  << "  EXPONENT: scholtes requires 2\n";
        return EXIT_FAILURE;
    }

    std::optional<ClosedPolygon> lattice_polygon(std::string_view name)
    {
        const std::optional<LatticeKnot> knot = LatticeKnot::from_name(name);
        if (!knot)
        {
            return std::nullopt;
        }
        return knot->polygon();
    }

    std::optional<ClosedPolygon> grid_polygon(std::string_view name)
    {
        const std::optional<GridDiagram> diagram = GridDiagram::from_name(name);
        return diagram ? diagram->polygon() : std::nullopt;
    }

    std::optional<ClosedPolygon> subdivided_polygon(std::optional<ClosedPolygon> polygon,
                                                    std::string_view factor_text)
    {
        std::uint64_t factor = 0;
        // Cap the final vertex count up front so subdivision cannot bypass the CLI limit.
        if (!polygon || !parse_count(factor_text, 1, 32, factor) ||
            polygon->size() > 2'000 / factor)
        {
            return std::nullopt;
        }
        return polygon->subdivided(static_cast<std::size_t>(factor));
    }

    std::optional<ClosedPolygon> built_in_polygon(std::string_view name,
                                                  std::string_view count_text)
    {
        std::uint64_t count = 0;
        const std::optional<KnotCurve> curve = KnotCurve::from_name(name);
        if (!curve || !parse_count(count_text, 16, 2'000, count))
        {
            return std::nullopt;
        }
        return sample_unit_length_curve_by_arclength(*curve, static_cast<std::size_t>(count));
    }

    std::optional<ClosedPolygon> file_polygon(const char *path, std::string &error)
    {
        std::ifstream input(path);
        if (!input)
        {
            error = "cannot open point file: " + std::string(path);
            return std::nullopt;
        }
        return phk::flow::read_polygon(input, error);
    }

    std::optional<ClosedPolygon> torus_polygon(std::string_view p_text, std::string_view q_text,
                                               std::string_view count_text)
    {
        std::uint64_t p = 0;
        std::uint64_t q = 0;
        std::uint64_t count = 0;
        if (!parse_count(p_text, 2, 32, p) || !parse_count(q_text, 2, 32, q) ||
            !parse_count(count_text, 16, 2'000, count))
        {
            return std::nullopt;
        }
        const auto curve =
            KnotCurve::torus(static_cast<std::size_t>(p), static_cast<std::size_t>(q));
        // KnotCurve rejects noncoprime parameters because they describe a link.
        if (!curve)
        {
            return std::nullopt;
        }
        return sample_unit_length_curve_by_arclength(*curve, static_cast<std::size_t>(count));
    }
} // namespace

int main(int argc, char *argv[])
{
    if (argc == 2 && std::string_view(argv[1]) == "--build-info")
    {
        phk::flow::write_build_info(std::cout);
        return EXIT_SUCCESS;
    }
    std::optional<ClosedPolygon> initial;
    int parameter_offset = 0;
    std::string input_detail;
    if (argc >= 4 && std::string_view(argv[1]) == "curve")
    {
        initial = built_in_polygon(argv[2], argv[3]);
        parameter_offset = 4;
        input_detail = "invalid built-in curve or vertex count";
    }
    else if (argc >= 3 && std::string_view(argv[1]) == "lattice")
    {
        initial = lattice_polygon(argv[2]);
        parameter_offset = 3;
        input_detail = "invalid built-in lattice knot";
    }
    else if (argc >= 4 && std::string_view(argv[1]) == "lattice-subdivided")
    {
        initial = subdivided_polygon(lattice_polygon(argv[2]), argv[3]);
        parameter_offset = 4;
        input_detail = "invalid lattice knot or subdivision factor";
    }
    else if (argc >= 3 && std::string_view(argv[1]) == "grid")
    {
        initial = grid_polygon(argv[2]);
        parameter_offset = 3;
        input_detail = "invalid built-in grid diagram";
    }
    else if (argc >= 4 && std::string_view(argv[1]) == "grid-subdivided")
    {
        initial = subdivided_polygon(grid_polygon(argv[2]), argv[3]);
        parameter_offset = 4;
        input_detail = "invalid grid diagram or subdivision factor";
    }
    else if (argc >= 5 && std::string_view(argv[1]) == "torus")
    {
        initial = torus_polygon(argv[2], argv[3], argv[4]);
        parameter_offset = 5;
        input_detail = "invalid torus parameters or vertex count";
    }
    else if (argc >= 3 && std::string_view(argv[1]) == "points")
    {
        initial = file_polygon(argv[2], input_detail);
        parameter_offset = 3;
    }
    else if (argc == 6)
    {
        // Preserve the calling convention for earlier Python scripts and saved commands.
        initial = built_in_polygon(argv[1], argv[2]);
        parameter_offset = 3;
        input_detail = "invalid legacy curve or vertex count";
    }
    else
    {
        return input_error("invalid arguments");
    }
    if (!initial)
    {
        return input_error(input_detail);
    }

    std::uint64_t frame_count = 0;
    std::uint64_t steps_per_frame = 0;
    double exponent = 2.0;
    EnergyKind energy_kind = EnergyKind::scholtes;
    OptimizerSettings optimizer_settings;
    const bool named_options =
        parameter_offset < argc && std::string_view(argv[parameter_offset]).starts_with("--");
    if (named_options)
    {
        bool frames_seen = false;
        bool steps_seen = false;
        for (int index = parameter_offset; index < argc; ++index)
        {
            const std::string_view option(argv[index]);
            if (index + 1 >= argc)
            {
                return input_error("missing value for named option");
            }
            const char *value = argv[++index];
            if (option == "--frames")
            {
                frames_seen = parse_count(value, 2, 10'000, frame_count);
                if (!frames_seen)
                {
                    return input_error("--frames must lie in [2, 10000]");
                }
            }
            else if (option == "--steps-per-frame")
            {
                steps_seen = parse_count(value, 1, 10'000, steps_per_frame);
                if (!steps_seen)
                {
                    return input_error("--steps-per-frame must lie in [1, 10000]");
                }
            }
            else if (option == "--energy")
            {
                const auto parsed = energy_kind_from_name(value);
                if (!parsed)
                {
                    return input_error("invalid --energy value");
                }
                energy_kind = *parsed;
            }
            else if (option == "--exponent")
            {
                if (!parse_positive_double(value, exponent))
                {
                    return input_error("--exponent must lie in (0, 64]");
                }
            }
            else if (option == "--gradient-tolerance")
            {
                if (!parse_positive_double(value, optimizer_settings.gradient_tolerance) ||
                    optimizer_settings.gradient_tolerance > 1.0)
                {
                    return input_error("--gradient-tolerance must lie in (0, 1]");
                }
            }
            else if (option == "--relative-gradient-tolerance")
            {
                if (!parse_nonnegative_double(value,
                                              optimizer_settings.relative_gradient_tolerance))
                {
                    return input_error("--relative-gradient-tolerance must lie in [0, 1]");
                }
            }
            else if (option == "--method")
            {
                if (!optimizer_from_name(value, optimizer_settings))
                {
                    return input_error("invalid --method value");
                }
            }
            else if (option == "--fixed-step-size")
            {
                if (!parse_positive_double(value, optimizer_settings.fixed_step_size))
                {
                    return input_error("invalid --fixed-step-size value");
                }
            }
            else if (option == "--seed")
            {
                if (!parse_count(value, 0, std::numeric_limits<std::uint64_t>::max(),
                                 optimizer_settings.random_seed))
                {
                    return input_error("invalid --seed value");
                }
            }
            else if (option == "--initial-temperature")
            {
                if (!parse_positive_double(value, optimizer_settings.initial_temperature,
                                           std::numeric_limits<double>::max()))
                {
                    return input_error("invalid --initial-temperature value");
                }
            }
            else if (option == "--initial-temperature-scale")
            {
                if (!parse_nonnegative_double(value, optimizer_settings.initial_temperature_scale,
                                              std::numeric_limits<double>::max()))
                {
                    return input_error("invalid --initial-temperature-scale value");
                }
            }
            else if (option == "--cooling-rate")
            {
                if (!parse_positive_double(value, optimizer_settings.cooling_rate) ||
                    optimizer_settings.cooling_rate > 1.0)
                {
                    return input_error("--cooling-rate must lie in (0, 1]");
                }
            }
            else if (option == "--minimum-temperature")
            {
                if (!parse_positive_double(value, optimizer_settings.minimum_temperature,
                                           std::numeric_limits<double>::max()))
                {
                    return input_error("invalid --minimum-temperature value");
                }
            }
            else if (option == "--annealing-displacement-fraction")
            {
                if (!parse_positive_double(value,
                                           optimizer_settings.annealing_displacement_fraction) ||
                    optimizer_settings.annealing_displacement_fraction > 1.0)
                {
                    return input_error("--annealing-displacement-fraction must lie in (0, 1]");
                }
            }
            else
            {
                return input_error("unknown named option");
            }
        }
        if (!frames_seen || !steps_seen)
        {
            return input_error("--frames and --steps-per-frame are required");
        }
    }
    else
    {
        // Support the previous positional arguments for one release to keep saved commands usable.
        if (parameter_offset + 2 >= argc)
        {
            return input_error("missing FRAMES, STEPS, or EXPONENT");
        }
        const auto parsed_energy = energy_kind_from_name(argv[parameter_offset + 2]);
        const bool energy_is_explicit = parsed_energy.has_value();
        if (energy_is_explicit)
        {
            energy_kind = *parsed_energy;
        }
        const int exponent_offset = parameter_offset + (energy_is_explicit ? 3 : 2);
        const int tolerance_offset = exponent_offset + 1;
        if (exponent_offset >= argc ||
            !parse_count(argv[parameter_offset], 2, 10'000, frame_count) ||
            !parse_count(argv[parameter_offset + 1], 1, 10'000, steps_per_frame) ||
            !parse_positive_double(argv[exponent_offset], exponent) ||
            (tolerance_offset < argc &&
             (!parse_positive_double(argv[tolerance_offset],
                                     optimizer_settings.gradient_tolerance) ||
              optimizer_settings.gradient_tolerance > 1.0)))
        {
            return input_error("invalid FRAMES, STEPS, or EXPONENT");
        }
        if (tolerance_offset + 1 < argc &&
            !optimizer_from_name(argv[tolerance_offset + 1], optimizer_settings))
        {
            return input_error("invalid optimization method");
        }
        if (tolerance_offset + 2 < argc &&
            !parse_positive_double(argv[tolerance_offset + 2], optimizer_settings.fixed_step_size))
        {
            return input_error("invalid fixed step size");
        }
        if (tolerance_offset + 3 < argc &&
            !parse_count(argv[tolerance_offset + 3], 0, std::numeric_limits<std::uint64_t>::max(),
                         optimizer_settings.random_seed))
        {
            return input_error("invalid random seed");
        }
        if ((tolerance_offset + 4 < argc &&
             !parse_positive_double(argv[tolerance_offset + 4],
                                    optimizer_settings.initial_temperature,
                                    std::numeric_limits<double>::max())) ||
            (tolerance_offset + 5 < argc &&
             (!parse_positive_double(argv[tolerance_offset + 5], optimizer_settings.cooling_rate) ||
              optimizer_settings.cooling_rate > 1.0)) ||
            (tolerance_offset + 6 < argc &&
             !parse_positive_double(argv[tolerance_offset + 6],
                                    optimizer_settings.minimum_temperature,
                                    std::numeric_limits<double>::max())) ||
            (tolerance_offset + 7 < argc &&
             (!parse_positive_double(argv[tolerance_offset + 7],
                                     optimizer_settings.annealing_displacement_fraction) ||
              optimizer_settings.annealing_displacement_fraction > 1.0)) ||
            tolerance_offset + 8 < argc)
        {
            return input_error("invalid annealing parameters");
        }
    }
    if (!(optimizer_settings.minimum_temperature < optimizer_settings.initial_temperature))
    {
        return input_error("minimum temperature must be below initial temperature");
    }
    if (energy_kind == EnergyKind::scholtes && exponent != 2.0)
    {
        return input_error("Scholtes energy requires EXPONENT=2");
    }

    // Resolve strings and numbers here so the experiment receives typed settings.
    const EnergyFlowExperiment experiment(*initial, static_cast<std::size_t>(frame_count),
                                          static_cast<std::size_t>(steps_per_frame), energy_kind,
                                          exponent, optimizer_settings);
    return experiment.run(std::cout);
}
