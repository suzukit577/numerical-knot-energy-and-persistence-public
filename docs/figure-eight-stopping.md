# Why do the figure-eight runs stop at different energies?

[日本語](ja/figure-eight-stopping.md) · [Bundled comparison](numerical-results.md#sensitivity-to-the-starting-shape)

Increasing the iteration budget widened the energy spread at 32 vertices. After 16 steps the three energies were 121.378, 116.560 and 121.796. The middle start took another 54 accepted steps, reaching 96.445. The outer starts gained less than 0.03 each. All three eventually ran out of acceptable steps while their gradients were still large.

## Change one budget at a time

The December 28, 2026 experiment used the solver at `49d76ed`. For each vertex count we held the three starting polygons fixed across budgets. Their deformation parameters were −0.15, 0 and +0.15, in that order. We used unit length, equilateral constraints, [Scholtes energy](scholtes-mobius-energy.md) with exponent 2 and projected gradient descent with backtracking. The absolute gradient tolerance was 1e-8 and the relative tolerance was zero.

Each row summarizes three starts. Spread is 100 × (maximum energy − minimum energy) / minimum energy at the last saved frame. The gradient column gives the largest terminal norm. The bound is the smallest recorded transition clearance lower bound. The guard column counts all rejected candidate steps attributed to the clearance test. The last column gives the largest pairwise bottleneck distance between terminal H1 diagrams of the vertex clouds. Changing the vertex count also changes the PH sample.

| Vertices | Budget | Final energy | Spread | Max. gradient | Min. bound | Guard | H1 diameter |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | 16 | 116.560–121.796 | 4.492% | 1,489.7 | 2.325e-6 | 43 | 0.003745 |
| 32 | 256 / 4096 | 96.445–121.773 | 26.261% | 1,492.5 | 1.000e-12 | 2,058 | 0.007829 |
| 48 | 16 | 116.960–119.135 | 1.860% | 1,010.3 | 3.593e-3 | 0 | 0.001022 |
| 48 | 256 / 4096 | 99.184–110.653 | 11.562% | 2,282.0 | 1.000e-12 | 1,945 | 0.005933 |
| 64 | 16 | 120.294–122.050 | 1.460% | 792.2 | 5.619e-5 | 1 | 0.001226 |
| 64 | 256 / 4096 | 100.425–105.519 | 5.073% | 3,977.0 | 1.000e-12 | 2,150 | 0.003901 |

All nine short runs reached their budget. At both larger budgets each start ended at the same coordinates and energy as its counterpart, with the same stop reason and rejection counts. Each combined row reports one budget's counts. The saved frames differ in spacing, and some PH distances differ in the last decimal places. No run met the gradient tolerance.

## What prevented another step?

For each larger budget we replayed the three starts with one iteration per frame. Subtracting successive counters isolated the 50 backtracking attempts in the last iteration of each run. The counts below use the 256-iteration budget once, in deformation order.

| Vertices | Stopping iteration | Rejected by guard | Rejected by energy |
| ---: | --- | --- | --- |
| 32 | 38, 71, 40 | 48, 50, 50 | 2, 0, 0 |
| 48 | 41, 79, 43 | 50, 48, 50 | 0, 2, 0 |
| 64 | 57, 87, 60 | 50, 50, 49 | 0, 0, 1 |

The [clearance guard](../numerics/knot_energy_flow/topology_guard.cpp) requires both the candidate's lower bound and the current lower bound minus twice the maximum vertex displacement to exceed 1e-12 times the longer polygon length. The recorded bounds approached that margin from above. Of 450 last-iteration attempts, 445 failed this test. The remaining five failed the [strict energy decrease test](../numerics/knot_energy_flow/projected_gradient_descent.cpp). None failed retraction. A failed sufficient clearance test does not establish an intersection.

At 96 vertices the batch stopped during initialization. Testing the three inputs separately gave transition bounds of −0.00372591 and −0.00410714 for the two rejected outer starts. The middle start reached step rejection at iteration 136. A single surviving start cannot measure spread. The observed decrease from 26.261% to 5.073% across the three completed resolutions leaves open both the refinement limit and the existence of distinct local minima.

## Reproduce the comparison

Follow the [setup guide](getting-started.md) first. The eight frame intervals give budgets of 16, 256 and 4,096 attempts.

```sh
set -e
make numerics analysis-setup
grid=$(mktemp -d)
for n in 32 48 64; do
  for stride in 2 32 512; do
    out="$grid/$n-$stride"
    sh scripts/analysis-env.sh .venv/bin/python analysis/run_multistart_experiment.py \
      "$out" --knot figure-eight --points "$n" --starts 3 --frames 9 --steps-per-frame "$stride"
    cat "$out/knot-summary.csv"
    sh scripts/analysis-env.sh .venv/bin/python analysis/inspect_multistart_stops.py "$out"
  done
done
```

The [replay script](../analysis/inspect_multistart_stops.py) checks the recorded iteration, accepted count, termination code, energy, gradient norm and cumulative rejections before reporting differences. A mismatch stops the comparison. Repeat with the original executable and inputs if the build has changed. To inspect the incomplete condition separately, keep the same shell and use the three input files written before descent.

```sh
sh scripts/analysis-env.sh .venv/bin/python analysis/run_multistart_experiment.py \
  "$grid/96-2" --knot figure-eight --points 96 --starts 3 --frames 9 --steps-per-frame 2 || echo "Incomplete grid cell"
for start in "$grid"/96-2/starts/figure-eight/start-*.txt; do
  .build/numerics/knot-energy-flow points "$start" --frames 257 --steps-per-frame 1 \
    --energy scholtes --exponent 2 --gradient-tolerance 1e-8 --relative-gradient-tolerance 0 \
    --method gradient-descent > "$start.csv" || echo "Failed initialization or descent for $start"
done
```

## Can the endpoints alone certify a step?

Take an axis-aligned square of side 2s in the xy-plane, centered at the origin. Reverse the signs of all y coordinates. The two endpoint squares are simple, but the horizontal edges coincide halfway through linear interpolation. Now translate the original square by 1.5s along z. Every distance stays constant, yet subtracting twice the displacement from the initial clearance gives a negative bound. Translating by only 0.25s passes the test.

The geometry check runs all three transitions at s = 10⁻⁶, 1 and 10⁶. The two rejections have different geometric explanations. The examples cannot classify any individual rejection in the figure-eight run. Run `make check-native` to repeat the checks.
