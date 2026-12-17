# Provenance, reruns and recovery

[日本語](ja/data-engineering-practice.md) · [Documentation](README.md)

## Authoritative references

See [output data](data-analysis.md) for file contracts, [setup](getting-started.md) for commands, [input shapes](input-data.md) for usage conditions and [bundled runs](../examples/README.md) for versions and regeneration.

`compute_pd.py` records the SHA-256 of the exact input bytes, point count, dimensions, homology degree, conventions and Python, NumPy and HomCloud versions in `metadata.json`. Verify the coordinate normalization. Birth and death use radii, not squared radii. Finite pairs and essential births go to separate files.

Distinguish runs, frames and vertices. Check the keys and point counts before joining vertex rows in `trajectory.csv` to frame rows in `summary.csv`. A frame without finite pairs is different from a missing frame. Neither `time` nor an iteration index gives the acquisition date.

## Recompute in a fresh directory

Runs reject existing directories. Identify the inputs, arguments and code revision and recompute the full dataset in a fresh directory. Keep corrections and parameter changes as separate versions. Matching input hashes alone tell you nothing about dependencies, precision or other settings.

Compare finite pairs and invariants within tolerances. Equivalent numerical results may have different output paths, environment records or binary encodings. To test overwrite protection specifically, check that every byte in the rejected destination is unchanged.

## Recover from a partial run

1. Check exit status, expected files and frame counts. A directory alone cannot establish completion.
2. The runner writes `metadata.json` and `results.json` late in the process. Neither write commits the directory atomically or guarantees file integrity.
3. Keep incomplete directories for diagnosis. Check inputs, dependencies and arguments, then rerun in a fresh location. Avoid filling gaps from a different run or assuming automatic resume.
4. Verify input hashes, radius convention, finite values, frame and vertex counts and model invariants. Select the reader's directory explicitly. Preserving old results does not provide automatic switchover or uninterrupted service.

Use the temporary area under `.build/analysis-check` for failure tests. Loading a run in the viewer cannot validate the science or certify knot type.

## Verification and interpretation

```sh
make format-check
make check-analysis
git diff --check
```

The three-point circle test in `scripts/check-analysis.py` checks a known finite pair, input hash, preservation of existing output and agreement after recomputing in a fresh directory. It does not test large studies, power loss or manual recovery of real data.

To check understanding, ask what each row represents, which keys identify it, how to match inputs and settings, what would make a result incomplete and why a rerun needs a fresh destination. Record understanding only after receiving an explanation.
