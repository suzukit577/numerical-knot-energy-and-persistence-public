// Share gradient calculations, trial checks, vector operations and optimizer construction.
// Each algorithm defines its own direction and acceptance rule.

#include "optimizer.hpp"

#include "closed_polygon.hpp"
#include "conjugate_gradient.hpp"
#include "differentiable_energy.hpp"
#include "polygon_manifold.hpp"
#include "projected_gradient_descent.hpp"
#include "simulated_annealing.hpp"
#include "topology_guard.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <memory>

namespace phk::flow
{

    OptimizerBase::OptimizerBase(const DifferentiableEnergy &energy,
                                 const EquilateralPolygonManifold &manifold,
                                 const TopologyGuard &topology_guard, double edge_length,
                                 OptimizerSettings settings)
        : energy_(energy), manifold_(manifold), topology_guard_(topology_guard),
          edge_length_(edge_length), settings_(settings)
    {
    }

    double OptimizerBase::gradient_norm(const ClosedPolygon &polygon) const
    {
        EdgeVector gradient;
        // Compute the same diagnostics for annealing to keep comparison columns complete.
        return riemannian_gradient(polygon, gradient) ? vector_norm(gradient)
                                                      : std::numeric_limits<double>::quiet_NaN();
    }

    bool OptimizerBase::riemannian_gradient(const ClosedPolygon &polygon,
                                            EdgeVector &gradient) const
    {
        EdgeVector ambient;
        // The objective supplies the ambient derivative. The manifold extracts its tangent part.
        return energy_.ambient_edge_gradient(polygon, ambient) &&
               manifold_.project_tangent(polygon, ambient, gradient);
    }

    bool OptimizerBase::gradient_converged(double norm)
    {
        if (!initial_gradient_norm_)
        {
            // Use each optimizer's first Riemannian gradient as its relative stopping reference.
            initial_gradient_norm_ = norm;
        }
        const double relative_threshold =
            settings_.relative_gradient_tolerance * *initial_gradient_norm_;
        return norm <= std::max(settings_.gradient_tolerance, relative_threshold);
    }

    CandidateStatus
    OptimizerBase::check_candidate(const ClosedPolygon &polygon, const EdgeVector &direction,
                                   double step_size, ClosedPolygon &candidate,
                                   TransitionSafety &safety,
                                   RetractionStatistics &retraction_statistics) const
    {
        // Restore constraints, check residuals, then check the continuous deformation.
        // This order keeps invalid polygons out of the expensive distance test.
        if (!manifold_.retract(polygon, direction, step_size, candidate, &retraction_statistics) ||
            manifold_.constraint_error(candidate) > 1e-10 * edge_length_)
        {
            return CandidateStatus::retraction_failed;
        }
        safety = topology_guard_.inspect(polygon, candidate);
        return safety.accepted ? CandidateStatus::accepted : CandidateStatus::guard_rejected;
    }

    double OptimizerBase::inner_product(const EdgeVector &first, const EdgeVector &second)
    {
        if (first.size() != second.size())
        {
            // A zero on dimension mismatch could pass a stopping test or yield a misleading
            // coefficient.
            return std::numeric_limits<double>::quiet_NaN();
        }
        double result = 0.0;
        for (std::size_t index = 0; index < first.size(); ++index)
        {
            result += first[index].dot(second[index]);
        }
        return result;
    }

    double OptimizerBase::vector_norm(const EdgeVector &values)
    {
        const double squared_norm = inner_product(values, values);
        // Propagate NaN as a failure. Clamping to zero could imply spurious stationarity.
        return std::isfinite(squared_norm) && squared_norm >= 0.0
                   ? std::sqrt(squared_norm)
                   : std::numeric_limits<double>::quiet_NaN();
    }

    double OptimizerBase::max_vector_norm(const EdgeVector &values)
    {
        double result = 0.0;
        for (const Vec3 &value : values)
        {
            const double norm = value.norm();
            if (!std::isfinite(norm))
            {
                return std::numeric_limits<double>::quiet_NaN();
            }
            result = std::max(result, norm);
        }
        return result;
    }

    std::unique_ptr<PolygonOptimizer> make_optimizer(const DifferentiableEnergy &energy,
                                                     const EquilateralPolygonManifold &manifold,
                                                     const TopologyGuard &topology_guard,
                                                     double edge_length, OptimizerSettings settings)
    {
        // Only the factory selects concrete classes. All share the same experiment loop.
        switch (settings.method)
        {
        case OptimizationMethod::gradient_descent:
            return std::make_unique<ProjectedGradientDescent>(energy, manifold, topology_guard,
                                                              edge_length, settings);
        case OptimizationMethod::conjugate_gradient:
            return std::make_unique<RiemannianConjugateGradient>(energy, manifold, topology_guard,
                                                                 edge_length, settings);
        case OptimizationMethod::simulated_annealing:
            return std::make_unique<SimulatedAnnealing>(energy, manifold, topology_guard,
                                                        edge_length, settings);
        }
        return nullptr;
    }

} // namespace phk::flow
