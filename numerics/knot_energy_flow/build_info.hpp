#pragma once

// Write machine-readable JSON describing the C++ build.
// All CLIs share this provenance format independently of the numerical algorithms.

#if __has_include(<Eigen/Core>)
#include <Eigen/Core>
#define PHK_HAS_EIGEN 1
#else
#define PHK_HAS_EIGEN 0
#endif

#include <ostream>
#include <string_view>

#ifndef PHK_BUILD_FLAGS
#define PHK_BUILD_FLAGS "unknown"
#endif

namespace phk::flow
{
    inline void write_json_string(std::ostream &output, std::string_view value)
    {
        output << '"';
        for (const char character : value)
        {
            // Escape quotes and control characters even though most build strings are ASCII.
            switch (character)
            {
            case '"':
                output << "\\\"";
                break;
            case '\\':
                output << "\\\\";
                break;
            case '\n':
                output << "\\n";
                break;
            case '\r':
                output << "\\r";
                break;
            case '\t':
                output << "\\t";
                break;
            default:
                output << character;
            }
        }
        output << '"';
    }

    inline void write_build_info(std::ostream &output)
    {
#if defined(__clang__)
        constexpr std::string_view compiler = "Clang " __clang_version__;
#elif defined(__GNUC__)
        constexpr std::string_view compiler = "GCC " __VERSION__;
#else
        constexpr std::string_view compiler = "unknown";
#endif

#if defined(_LIBCPP_VERSION)
        constexpr std::string_view standard_library = "libc++";
        constexpr long standard_library_version = _LIBCPP_VERSION;
#elif defined(__GLIBCXX__)
        constexpr std::string_view standard_library = "libstdc++";
        constexpr long standard_library_version = __GLIBCXX__;
#else
        constexpr std::string_view standard_library = "unknown";
        constexpr long standard_library_version = 0;
#endif

        output << "{\"compiler\":";
        write_json_string(output, compiler);
        output << ",\"cplusplus\":" << __cplusplus << ",\"standard_library\":";
        write_json_string(output, standard_library);
        output << ",\"standard_library_version\":" << standard_library_version << ",\"eigen\":";
#if PHK_HAS_EIGEN
        output << '"' << EIGEN_WORLD_VERSION << '.' << EIGEN_MAJOR_VERSION << '.'
               << EIGEN_MINOR_VERSION << '"';
#else
        output << "null";
#endif
        output << ",\"build_flags\":";
        write_json_string(output, PHK_BUILD_FLAGS);
        output << "}\n";
    }
} // namespace phk::flow

#undef PHK_HAS_EIGEN
