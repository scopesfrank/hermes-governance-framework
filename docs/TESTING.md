# Testing

The framework is dependency-free; everything runs with a stock Python 3.

## Run the gate demo (all four states)

```bash
python examples/demo_gate.py
```

Expected: the four transitions are observed - `BASELINE`, `CLOSED`, `OPEN`, `ERROR`.

## Run the gate selftests

```bash
python compliance/workflow_gate.py selftest
python compliance/prepublish_gate.py selftest
```

Expected: both print one line per case plus `SELFTEST=PASS` and exit `0`.

## Run the compliance gate runner

```bash
python compliance/gates.py
```

Expected: exit `0` when every configured gate passes (workflow + artifact checks over the
examples in `compliance/examples/`); exit `1` if any gate blocks.

## Run the blocking path

```bash
python compliance/gates.py --config compliance/examples/gates-block.config.json
```

Expected: exit `1` and a line starting with `BLOCK`. The config points at
`compliance/examples/manifest-block.json`, which deliberately omits the AI disclosure
and the lektorat, so the runner must fail closed.

## CI

`.github/workflows/ci.yml` runs the demo, both selftests, the gate runner and the
blocking-path check on a clean runner.
