# JSON schema / contract

- [`motionir.schema.json`](motionir.schema.json) — immutable compile product.
- [`execution.schema.json`](execution.schema.json) — one symbolic execution trace.

These schemas are intentionally descriptive for 0.1.1. The test suite checks
that they parse and that the emitted JSON has the required top-level fields; it
does **not** vendor a JSON-Schema validator (the project has no third-party
dependencies).

Important separation:

- `MotionIR` has no action runtime `status`/`failure_code`. It is built before
  execution and is never mutated by it.
- `ExecutionTrace` carries `status`, `guarantee`, `action_states`,
  `partial_state` and `error_time`.
- `vector_room` is `null` in MotionIR limb destinations: MotionIR is
  body-relative. The execution state resolves room vectors using the frame in
  effect at that point.
