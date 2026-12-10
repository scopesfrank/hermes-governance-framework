# Testing

The framework is dependency-free; everything runs with a stock Python 3.

## Run the gate demo (all four states)

```bash
python examples/demo_gate.py
```

Expected: the four transitions are observed - `BASELINE`, `CLOSED`, `OPEN`, `ERROR`.

## Run the compliance gate runner

```bash
python compliance/gates.py
```

Expected: exit `0` when every configured gate passes (workflow + artifact checks over the
examples in `compliance/examples/`); exit `1` if any gate blocks.

## CI

`.github/workflows/ci.yml` runs both commands above on a clean runner.
