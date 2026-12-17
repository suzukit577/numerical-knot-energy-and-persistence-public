// 使用法: sample-circle N R
// 半径 R の円周上の等間隔 N 点を、x y の 2 列データとして出力する
// PH の半径規約を既知例で検査するため、最適化コードから独立させる
// 最初の点は (R, 0) とし、反時計回りに並べる

#include "knot_energy_flow/build_info.hpp"

#include <charconv>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <locale>
#include <numbers>
#include <sstream>
#include <string>
#include <string_view>
#include <system_error>

namespace
{

    constexpr std::uint64_t max_points = 1'000'000;

    int input_error(std::string_view message)
    {
        std::cerr << "sample-circle: " << message << '\n'
                  << "Usage: sample-circle N R\n"
                  << "  N: integer from 3 to 1000000\n"
                  << "  R: finite positive radius\n";
        return EXIT_FAILURE;
    }

} // 名前空間

int main(int argc, char *argv[])
{
    if (argc == 2 && std::string_view(argv[1]) == "--build-info")
    {
        phk::flow::write_build_info(std::cout);
        return EXIT_SUCCESS;
    }
    if (argc != 3)
    {
        return input_error("both N and R are required.");
    }

    // 標準出力へ点を一つでも書く前に、全引数を検証する
    const std::string_view count_text(argv[1]);
    std::uint64_t count = 0;
    const auto count_result =
        std::from_chars(count_text.data(), count_text.data() + count_text.size(), count);
    if (count_result.ec != std::errc{} ||
        count_result.ptr != count_text.data() + count_text.size() || count < 3 ||
        count > max_points)
    {
        return input_error("N must be an integer from 3 to 1000000.");
    }

    std::istringstream radius_input{std::string(argv[2])};
    radius_input.imbue(std::locale::classic());
    double radius = 0.0;
    radius_input >> std::noskipws >> radius;
    if (radius_input.fail() || !radius_input.eof() || !std::isfinite(radius) || radius <= 0.0)
    {
        return input_error("R must be a finite positive number.");
    }

    // ロケール非依存で往復変換可能な十進表現を使い、NumPy への入力を安定させる
    std::cout.imbue(std::locale::classic());
    std::cout << std::defaultfloat << std::setprecision(std::numeric_limits<double>::max_digits10);

    const double point_count = static_cast<double>(count);
    for (std::uint64_t i = 0; i < count; ++i)
    {
        const double angle =
            2.0 * std::numbers::pi_v<double> * (static_cast<double>(i) / point_count);
        std::cout << radius * std::cos(angle) << ' ' << radius * std::sin(angle) << '\n';
        if (!std::cout)
        {
            std::cerr << "sample-circle: failed to write point data.\n";
            return EXIT_FAILURE;
        }
    }

    std::cout.flush();
    if (!std::cout)
    {
        std::cerr << "sample-circle: failed to flush point data.\n";
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
