#pragma once

// Provide fixed-dimensional linear algebra types shared by knot energy flows.
// Use the same Eigen types for geometry, constraints and optimization to avoid conversions.

#include <Eigen/Core>

#include <vector>

namespace phk::flow
{

    using Vec3 = Eigen::Vector3d;
    // Keep edges in cyclic order, including all N components before imposing closure.
    using EdgeVector = std::vector<Vec3>;

} // namespace phk::flow
