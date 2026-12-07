# 04 · 实际测试与运行结果（0.1.1）

> 以下结果来自本机实际执行，不是“应该能通过”的声明。  
> 环境：Windows / PowerShell，Python 3.11.9，无第三方依赖。  
> 生成时间：2026-12-07（Asia/Shanghai）。

原始输出保存在：

- [`docs/outputs/test_run.txt`](outputs/test_run.txt) — 89 个测试的完整 `-v` 输出
- [`docs/outputs/vertical_slice.txt`](outputs/vertical_slice.txt) — 示例程序的完整人类时间线
- [`docs/outputs/invalid_overlap.txt`](outputs/invalid_overlap.txt) — 区间冲突反例
- [`docs/outputs/invalid_unsupported.txt`](outputs/invalid_unsupported.txt) — 未支持语义反例
- [`docs/outputs/epistemic_check.txt`](outputs/epistemic_check.txt) — HOLD/ANY/UNKNOWN 示例（INDETERMINATE）
- [`docs/outputs/may_valid.txt`](outputs/may_valid.txt) — 支撑 ANY 上 HOLD 的 MAY_VALID 回归例
- [`docs/outputs/facing_left.txt`](outputs/facing_left.txt) — facing=L 的 room 映射

---

## 1. 测试命令

```powershell
python -m unittest discover -s tests -t . -v
```

实际结尾：

```text
----------------------------------------------------------------------
Ran 89 tests in 0.680s

OK
```

- 失败：0
- 错误：0
- 跳过：0
- 预期失败：0

测试文件：

| 文件 | 测试数 | 重点 |
|---|---:|---|
| `tests/test_language.py` | 14 | 方向格、facing、语法、IR 确定性/不可变性、room 解析、同刻事件 |
| `tests/test_positive.py` | 15 | 单臂/多部件/下蹲/腾空/落地/单脚/连续性/ANY/UNKNOWN/路径 |
| `tests/test_negative.py` | 42 | 冲突、不连续、支撑错误、事务回滚、未支持、值域、时间、语法 |
| `tests/test_epistemic.py` | 11 | HOLD/NONE/ANY/UNKNOWN/UNSPECIFIED、MUST/MAY |
| `tests/test_cli.py` | 5 | CLI 退出码、人类报告、JSON、IR |
| `tests/test_robustness.py` | 1 | 500 例随机 ASCII 冒烟（不作为完备性证明） |
| `tests/test_json_contract.py` | 1 | schema 可解析、顶层字段/IR 无 runtime status |
| **合计** | **89** | |

---

## 2. 用户要求的 11 类测试对照

| 要求 | 测试方法 | 结果 |
|---|---|---|
| 1. 单个手臂状态转移 | `test_single_arm_transition` | 通过 |
| 2. 多部件同时执行 | `test_multiple_parts_parallel` | 通过 |
| 3. 下蹲与手臂动作并行 | `test_squat_and_arms_parallel_then_air_then_land` | 通过 |
| 4. 双脚腾空与恢复支撑 | `test_air_and_recover_support`, `test_land_on_one_support` | 通过 |
| 5. 起始状态与上一状态不连续 | `test_discontinuous_from_value` | 通过 |
| 6. 同一部件的时间区间冲突 | `test_same_part_overlap` | 通过 |
| 7. 支撑状态与非承重状态冲突 | `test_support_action_inside_air_interval_is_static_conflict`, `test_move_support_after_air_without_land`, `test_land_while_supported` | 通过 |
| 8. HOLD 与 NONE 的语义差异 | `test_hold_and_none_have_different_effects`, `test_hold_none_is_a_distinct_error` | 通过 |
| 9. ANY 与 UNKNOWN 的语义差异 | `test_any_and_unknown_are_not_the_same_value`, `test_support_any_hold_is_may_valid` | 通过 |
| 10. 未支持语义明确报错 | `test_turn_is_recognized_but_unsupported`, `test_forearm_is_recognized_but_unsupported`, `test_support_translation_is_unsupported` | 通过 |
| 11. 不自动补全路径/身体细节 | `test_path_and_child_segments_are_not_inferred`, `test_unspecified_is_derived_not_assigned` | 通过 |

0.1.1 新增回归：

| 审查问题 | 测试 | 结果 |
|---|---|---|
| ANY 支撑上 HOLD 不是无条件 OK | `test_support_any_hold_is_may_valid` | 通过（`MAY_VALID` + `W_MAY_VALID`） |
| ANY 手臂 move 的量词差异 | `test_any_limb_move_is_must_without_from_and_may_with_from` | 通过 |
| 失败事件回滚 | `test_dynamic_support_level_conflict`, `test_release_last_support` | 通过（`final_state` 不含失败效果） |
| IR/执行分离 | `test_ir_is_immutable_and_body_relative`, `test_runtime_error_does_not_change_motion_ir_status` | 通过 |
| 重心高度不派生 | `test_squat_and_arms_parallel_then_air_then_land` | 通过（`UNSPECIFIED`） |
| 同刻 end 先于 start | `test_end_effect_precedes_start_at_same_tick` | 通过 |
| 8 个 facing 的 room 解析 | `test_all_eight_facings_rotate_the_room_vector` | 通过 |
| JSON contract / schema | `test_schemas_parse_and_match_top_level_shape` | 通过 |
| 随机输入不崩溃 | `test_random_ascii_smoke_never_raises_uncaught` | 通过（500 例，非完备性证明） |

补充测试：

- 初始状态缺省 → `UNKNOWN`，不是中立姿势：`test_unknown_slot_is_reported_and_not_defaulted`
- 支撑 level 冲突（立即/完成时）：`test_initial_support_level_conflict`, `test_dynamic_support_level_conflict`
- 错开但收敛的支撑 transition：`test_staggered_support_level_transitions_converge`
- 方向格 27 格 / 26 个非零方向：`test_27_cells_and_26_orientations`
- facing 旋转：`test_facing_left_rotates_room_vector`
- IR 确定性：`test_motion_ir_is_deterministic`
- CLI 失败退出码：`test_invalid_returns_nonzero`

---

## 3. 正例：完整垂直切片

命令：

```powershell
python -m labanasm run examples/vertical_slice.laba
```

实际输出（节选，完整见 [`outputs/vertical_slice.txt`](outputs/vertical_slice.txt)）：

```text
LabanASM symbolic execution
source: examples/vertical_slice.laba
semantic profile: LAB-GUEST-2005+ICKL / LabanASM 0.1.1 subset
status: OK (MUST_VALID)
duration: 4 ticks

Initial state @0
  arm.L = P.low [body=(0,0,-1) room=(0,0,-1)]
  arm.R = P.low [body=(0,0,-1) room=(0,0,-1)]
  support.L = P.mid (contact)
  support.R = P.mid (contact)
  body: airborne=False level=mid
  centre of gravity: height=UNSPECIFIED horizontal=UNSPECIFIED
  support set: support.L, support.R
  facing = F

Semantic state timeline
[0, 2)
  actions: a01 MOVE support.L -> P.low [0,2); a02 MOVE support.R -> P.low [0,2); a03 MOVE arm.L -> F.mid [0,2); a04 MOVE arm.R -> F.mid [0,2)
  arm.L = P.low [body=(0,0,-1) room=(0,0,-1)]
  arm.R = P.low [body=(0,0,-1) room=(0,0,-1)]
  support.L = P.mid (contact)
  support.R = P.mid (contact)
  body: airborne=False level=TRANSITION
  centre of gravity: height=UNSPECIFIED horizontal=UNSPECIFIED
  support set: support.L, support.R
  path constraints: arm.L=UNSPECIFIED, arm.R=UNSPECIFIED
  facing = F
  transition: support.L P.mid -> P.low (path=NOT_APPLICABLE)
  transition: support.R P.mid -> P.low (path=NOT_APPLICABLE)
  transition: arm.L P.low -> F.mid (path=UNSPECIFIED)
  transition: arm.R P.low -> F.mid (path=UNSPECIFIED)

[2, 3)
  actions: a05 AIR [2,3)
  arm.L = F.mid [body=(0,1,0) room=(0,1,0)]
  arm.R = F.mid [body=(0,1,0) room=(0,1,0)]
  support.L = NONE (no support)
  support.R = NONE (no support)
  body: airborne=True level=UNSPECIFIED
  centre of gravity: height=UNSPECIFIED horizontal=UNSPECIFIED
  support set: none (no contact)
  facing = F
  transition: both supports released (airborne)

[3, 4)
  actions: a06 LAND support.L,support.R -> P.low [3,4)
  arm.L = F.mid [body=(0,1,0) room=(0,1,0)]
  arm.R = F.mid [body=(0,1,0) room=(0,1,0)]
  support.L = NONE (no support)
  support.R = NONE (no support)
  body: airborne=True level=UNSPECIFIED
  centre of gravity: height=UNSPECIFIED horizontal=UNSPECIFIED
  support set: none (no contact)
  facing = F
  transition: support.L, support.R establish P.low at t=4

Final state @4
  arm.L = F.mid [body=(0,1,0) room=(0,1,0)]
  arm.R = F.mid [body=(0,1,0) room=(0,1,0)]
  support.L = P.low (contact)
  support.R = P.low (contact)
  body: airborne=False level=low
  centre of gravity: height=UNSPECIFIED horizontal=UNSPECIFIED
  support set: support.L, support.R
  facing = F
  unconstrained child segments: forearm.L, hand.L, forearm.R, hand.R (UNSPECIFIED)
  path: UNSPECIFIED for every move; no straight or curved trajectory is inferred
  dynamics: UNSPECIFIED
  contacts/relations: UNSPECIFIED

Diagnostics: none
```

要点：

- [0,2) 是下蹲 + 手臂前平举的并行 transition；支撑仍是 P.mid（当前值），目标 P.low。
- [2,3) 双支撑为 `NONE`，body `airborne=True`，手臂已到 F.mid。
- [3,4) 是 landing transition；本项目规定接触在 t=4 建立，因此区间内仍显示 NONE。
- 最终支撑 P.low，身体 level low，手臂 F.mid。
- 子环节始终 `UNSPECIFIED`；路径始终 `UNSPECIFIED`，没有伪造 waypoints。

---

## 4. 反例：同部位区间冲突

命令：

```powershell
python -m labanasm check examples/invalid_overlap.laba
```

实际输出（退出码 1）：

```text
error[E_PART_OVERLAP] examples/invalid_overlap.laba:15:5-25: arm.L has overlapping actions: [0, 2) and [1, 2)
  related: examples/invalid_overlap.laba:12:5-25: previous action a01 starts here
  help: a body part can only execute one transition at a time; use a later time label or shorten the first action
```

- 同一部位同一时间只能有一个 transition。
- 不同部位可以重叠（见 `test_overlap_on_different_parts_is_allowed`）。

---

## 5. 反例：未支持语义显式报错

命令：

```powershell
python -m labanasm check examples/invalid_unsupported.laba
```

实际输出（退出码 1）：

```text
error[E_UNSUPPORTED_SEMANTICS] examples/invalid_unsupported.laba:13:5-14: LabanASM 0.1.1 does not implement body rotation / facing change (statement 'turn')
  note: this construct is recognized as Laban semantics but has no executable rule in the current slice
  help: remove the construct or keep it outside the executable score; it is never silently ignored
```

---

## 6. 认识论示例：HOLD / ANY / UNKNOWN

命令：

```powershell
python -m labanasm check examples/epistemic.laba
```

实际输出（退出码 0；4 warnings；整体 `INDETERMINATE`）：

```text
OK (INDETERMINATE): examples/epistemic.laba: 3 actions, 4 warning(s)
warning[W_INITIAL_UNKNOWN] examples/epistemic.laba:1:1: initial state is UNKNOWN for: arm.R
  note: no neutral standing pose, zero angle or default direction is assumed
warning[W_HOLD_ANY] examples/epistemic.laba:16:5-18: HOLD arm.L retains ANY (a performer choice), not a concrete value
warning[W_INDETERMINATE] examples/epistemic.laba:19:5-36: a03 is INDETERMINATE-valid: arm.R is UNKNOWN; continuity cannot be verified
warning[W_FROM_UNKNOWN] examples/epistemic.laba:19:5-36: arm.R is UNKNOWN; cannot verify declared from-value F.low
  note: the transition is accepted, but continuity is unverified
```

- `arm.L = ANY` 被 HOLD 保留为 ANY，而不是被具体化。
- `arm.R` 未设置，是 UNKNOWN；`from F.low` 无法验证，只给 warning；move 被执行但整体保证是 `INDETERMINATE`。
- 没有把 UNKNOWN 当作已知值。

---

## 7. 错误诊断示例：不连续

测试 `test_discontinuous_from_value` 的实际诊断（由测试断言检查）：

```text
E_DISCONTINUITY: arm.L is P.low at 0, but the move declares from B.high
```

- 源程序在 `@0` 声明 `from B.high`；
- 初始状态是 `P.low`；
- 错误定位到 `move` 行，`related` 指向前一状态；
- 退出码 1。

---

## 8. 支撑 level 冲突

| 场景 | 实际行为 |
|---|---|
| init: L=P.low, R=P.mid | `E_UNSUPPORTED_ASYMMETRIC_SUPPORT`（静态；明确是当前限制） |
| @0 只移动 L 到 P.low，R 保持 P.mid | 在 t=2 完成检查时报 `E_UNSUPPORTED_ASYMMETRIC_SUPPORT`；事件回滚，`final_state` 仍是 L/R=P.mid，`partial_state` 为 L=P.low |
| L 0–2 到 P.low，R 1–3 到 P.low | 通过；t=2 时 body level=TRANSITION，t=3 收敛为 low（`test_staggered_support_level_transitions_converge`） |
| 双支撑都 NONE | `airborne=True`；`air` 再开始 → `E_ALREADY_AIRBORNE` |
| 单脚释放后再 air | 通过（`test_release_one_foot_then_air_then_land`） |
| 释放最后一个已证实支撑 | `E_RELEASE_LAST_SUPPORT`；同刻先成功的 release 回滚 |
| `support.L = ANY`，`hold support.L` | 通过但 `MAY_VALID`；支撑 ANY 域含 NONE，`HOLD NONE` 不合法 |

### 8.1 ANY 回归：不再是“无条件 OK”

命令：

```powershell
python -m labanasm check examples/may_valid.laba
```

实际输出：

```text
OK (MAY_VALID): examples/may_valid.laba: 1 actions, 2 warning(s)
warning[W_HOLD_ANY] examples/may_valid.laba:12:5-22: HOLD support.L retains ANY (a performer choice), not a concrete value
warning[W_MAY_VALID] examples/may_valid.laba:12:5-22: a01 is MAY-valid: support.L is ANY and the ANY domain includes NONE, which cannot be held
```

- `MUST_VALID`：所有允许选择都满足；
- `MAY_VALID`：至少一种选择满足；
- `INDETERMINATE`：涉及 UNKNOWN，无法枚举；
- `INVALID`：有错误。

这不是多世界分支执行；MAY 只表示“存在一个允许的抽象选择”，并明确标注。

### 8.2 事务回滚

`test_dynamic_support_level_conflict` 的实际断言：

```text
error: E_UNSUPPORTED_ASYMMETRIC_SUPPORT
execution.final_state: support.L = P.mid, support.R = P.mid
execution.partial_state: support.L = P.low, support.R = P.mid
execution.action_states["a01"] = {"status": "rolled_back", ...}
```

`final_state` 不再包含导致错误的已提交效果。

---

## 9. 未支持/未自动补全的证据

### 9.1 路径

`examples/vertical_slice.laba` 的 IR 中每个 `MOVE`：

```json
"constraints": {
  "path": "UNSPECIFIED",
  "dynamics": "UNSPECIFIED",
  "child_segments": ["forearm.L", "hand.L"]
}
```

- 没有 `waypoints`、`trajectory`、`joint_angles` 字段。
- 测试 `test_path_and_child_segments_are_not_inferred` 明确断言这些字段不存在。

### 9.2 子环节

最终状态始终包含：

```json
"child_segments": {
  "forearm.L": "UNSPECIFIED",
  "hand.L": "UNSPECIFIED",
  "forearm.R": "UNSPECIFIED",
  "hand.R": "UNSPECIFIED"
}
```

- 上臂 `P.low -> F.mid` 不会生成肘/腕/手角度。
- 写入 `forearm.L` 会报 `E_UNSUPPORTED_BODY_PART`。

### 9.3 ANY 不展开为多世界

- 0.1.1 在有限域上判定 `MUST` / `MAY` / `INDETERMINATE`，但只执行一个允许的抽象选择。
- 这不是“已完成模型检查”；`MAY` 明确表示不是所有选择都合法。
- `UNKNOWN` 不展开，动作保证为 `INDETERMINATE`。

### 9.4 MotionIR / ExecutionTrace 分离

- `MotionIR.actions[*]` 没有 `status` / `failure_code`。
- 运行失败不会把 `motion_ir.status` 改成 `invalid`；IR status 只反映静态检查。
- 房间向量在 IR 中是 `null`；执行状态按当前 facing 解析。
- 契约见 [`docs/schema/`](schema/)。

---

## 10. 复现说明

在本目录执行：

```powershell
python -m unittest discover -s tests -t . -v
python -m labanasm run examples/vertical_slice.laba
python -m labanasm check examples/invalid_overlap.laba
python -m labanasm check examples/invalid_unsupported.laba
python -m labanasm check examples/epistemic.laba
python -m labanasm check examples/may_valid.laba
```

注意：

- `invalid_*` 示例的退出码应为 1；这是预期行为。
- `epistemic.laba` 退出码为 0，但有 4 个 warning，整体保证为 `INDETERMINATE`。
- `may_valid.laba` 退出码为 0，有 2 个 warning，整体保证为 `MAY_VALID`。
- 所有输出均为确定性；同一源文件重复运行应得到相同 JSON（`test_motion_ir_is_deterministic`）。
