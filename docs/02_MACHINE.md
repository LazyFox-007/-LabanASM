# 02 · 人体动作符号抽象机（0.1.1）

> 本文件定义 LabanASM 0.1.1 的“人体动作符号抽象机”。  
> 它**不做**动力学、肌肉、关节力矩、碰撞或轨迹插值。它只维护符号状态、区间和约束，并在每个事件点检查前置条件。

实现：`labanasm/machine.py`；检查器：`labanasm/checker.py`。

---

## 1. 机器边界

### 1.1 会做什么

- 维护每个身体槽位的符号值。
- 维护支撑接触集合、身体朝向、支撑高度；重心高度**不派生**，保持 `UNSPECIFIED`。
- 维护时间区间；支持并行、先后、重叠、半开区间。
- 在动作开始/结束时检查前置条件，并以事件为事务提交状态。
- 区分 `HOLD` / `NONE` / `ANY` / `UNKNOWN` / `UNSPECIFIED`。
- 在有限域上把 `ANY` 判定为 `MUST` / `MAY` / `INDETERMINATE`。
- 对未实现语义给出显式错误。
- 输出人类可读时间线和 JSON trace。

### 1.2 不会做什么

- 不计算关节角度、角速度、力矩、肌肉激活。
- 不计算质心轨迹、地面反力、碰撞。
- 不生成动画。
- 不把 `UNSPECIFIED` 路径补成直线/弧线。
- 不把上臂动作推成前臂/手的姿态。
- 不做图形 Labanotation 的解析或生成。
- 不做视频识别或 AI 动作生成。

---

## 2. 状态定义

### 2.1 记号

```
T   = { q ∈ Q | q >= 0 }                 时间（精确有理数 tick）
A   = { arm.L, arm.R }                    手臂槽
S   = { support.L, support.R }            支撑槽
F   = { F, FR, R, BR, B, BL, L, FL, UNKNOWN }   朝向
L   = { low, mid, high }                  定性高度
D   = { P, F, B, L, R, FL, FR, BL, BR }   水平/位置方向
```

机器状态：

```
σ = (t, a, s, f, p, c, r, d, u)
```

| 分量 | 类型 | 含义 |
|---|---|---|
| `t` | `T` | 当前符号时间 |
| `a` | `A → V_limb` | 左右手臂状态 |
| `s` | `S → V_support` | 左右支撑状态 |
| `f` | `F` | 身体朝向（静态；本轮不允许转身） |
| `p` | `A∪S ⇀ {UNSPECIFIED}` | 活跃动作的路径约束；本轮只有 UNSPECIFIED |
| `c` | `{UNSPECIFIED}` | 接触状态；本轮未实现具体接触 |
| `r` | `{UNSPECIFIED}` | 身体间关系；本轮未实现 |
| `d` | `{UNSPECIFIED}` | 动态质感；本轮未实现 |
| `u` | `ChildSegment → {UNSPECIFIED}` | 子环节未约束信息 |

派生量：

```
support_set(σ) = { x ∈ S | s(x) 是 Contact }
airborne(σ) =
    True      if support_set = ∅ 且两个槽都是 NONE
    False     if support_set ≠ ∅
    Unknown   otherwise（存在 ANY/UNKNOWN 且没有已证实接触）
body_level(σ) =
    单一定性 level   if 所有接触 level 相同
    TRANSITION       if 活跃 support MOVE 正在改变 level
                     或不同支撑正在收敛到同一 level
    UNSPECIFIED      if 双支撑 NONE（腾空高度不由谱面给出）
    UNKNOWN / ANY    if 支撑槽包含 UNKNOWN / ANY
    CONFLICT         if 已完成的接触 level 不一致（程序错误）
```

### 2.2 值域

#### 手臂值 `V_limb`

```
V_limb = { (d, l) | d ∈ D, l ∈ L, (d,l) ≠ (P,mid) }
       ∪ { ANY, UNKNOWN }
```

- `(d,l)` 是定性方向格；`body_vector(d,l) ∈ {-1,0,1}³`。
- `(P,low)` = 向下；`(P,high)` = 向上；`(P,mid)` 对肢体没有方向，禁用。
- `ANY` = 执行者可以在有限域中自由选择：
  - 手臂域 = 26 个非零方向格；
  - 支撑域 = 3 个 contact level + `NONE` = 4 个选择。
- `UNKNOWN` = 信息缺失，机器不知道值；不是有限选择域。
- 手臂没有 `NONE`：肢体永远有某个位置。
- 手臂没有 `UNSPECIFIED` 值：`UNSPECIFIED` 只用于属性，不用于槽位。

#### 支撑值 `V_support`

```
V_support = { Contact(P,l) | l ∈ L } ∪ { NONE, ANY, UNKNOWN }
```

- `Contact(P,l)` = 该支撑在自己的 place 上承重，身体处于定性 level `l`。
- `NONE` = 明确没有支撑（不是“忘记写”）。
- `ANY` = 是否有支撑/什么 level 由执行者选择；域是 `{low, mid, high, NONE}`。
- `UNKNOWN` = 机器不知道。
- 支撑没有 `UNSPECIFIED` 值。

#### 朝向 `f`

```
f ∈ { F, FR, R, BR, B, BL, L, FL, UNKNOWN }
```

- 只在 `init` 设置；本轮无转身。
- `UNKNOWN` 时，任何水平方向动作/初始水平姿态都报 `E_FACING_UNKNOWN`。
- 仅 `P.low/P.high` 的肢体姿态不需要水平朝向。

#### 属性约束

| 属性 | 本轮取值 | 说明 |
|---|---|---|
| `path` | `UNSPECIFIED`（仅活跃 MOVE） | 不生成轨迹 |
| `dynamics` | `UNSPECIFIED` | 无 Effort |
| `contacts` | `UNSPECIFIED` | 未实现接触 |
| `relations` | `UNSPECIFIED` | 未实现关系 |
| `child_segments` | `UNSPECIFIED` | 前臂/手永远不被推断 |

### 2.3 状态 JSON 形状（节选）

```json
{
  "time": "2",
  "facing": {"kind": "FACING", "direction": "F", "room_degrees": 0},
  "arms": {
    "arm.L": {
      "kind": "LIMB_POSITION", "text": "F.mid",
      "direction": "F", "level": "mid",
      "vector_body": [0, 1, 0], "vector_room": [0, 1, 0]
    }
  },
  "supports": {
    "support.L": {"kind": "NONE", "text": "NONE"},
    "support.R": {"kind": "NONE", "text": "NONE"}
  },
  "support_set": [],
  "body": {
    "airborne": true,
    "level": "UNSPECIFIED",
    "center_of_gravity": {
      "height": "UNSPECIFIED",
      "horizontal": "UNSPECIFIED",
      "basis": "NOT_DERIVED"
    }
  },
  "contacts": {"status": "UNSPECIFIED", "items": []},
  "relations": {"status": "UNSPECIFIED", "items": []},
  "dynamics": {"status": "UNSPECIFIED"},
  "unspecified": {
    "child_segments": {
      "forearm.L": "UNSPECIFIED", "hand.L": "UNSPECIFIED",
      "forearm.R": "UNSPECIFIED", "hand.R": "UNSPECIFIED"
    }
  }
}
```

---

## 3. 时间模型

### 3.1 区间

每个动作占据半开区间：

```
[start, end)        end = start + duration
```

- `duration > 0`（`RELEASE` 是瞬时动作，`end = start`）。
- 同一时刻 `end` 先于 `start` 应用：如果动作 A 在 t 结束、动作 B 在 t 开始，B 的前置条件看到 A 的 end effect。
- 同一 label 下的动作同时开始；`start` 相同。
- label 严格递增；不允许重复 label。
- 不同部位的动作可以跨 label 重叠；同一部位的动作区间不能重叠。

### 3.2 效果边界

| 指令 | 效果时刻 | 说明 |
|---|---|---|
| `set` | init，t=0 前 | 只建立初始值 |
| `MOVE` | `end` | 区间内是过渡；end 时槽位等于目标 |
| `HOLD` | 区间内恒等 | 不改变值；要求已知值 |
| `RELEASE` | `start` | 立即把该支撑设为 `NONE` |
| `AIR` | `start` | 立即把双支撑设为 `NONE`；区间结束仍为 `NONE`，直到 `LAND` |
| `LAND` | `end` | 区间内仍未接触；end 时指定支撑变为 `Contact(P,level)` |

> `LAND` 的“区间内仍未接触”是本项目的明确选择（F9），不是 Laban 官方时间边界。它使时间线可检查：`[3,4)` 是 landing transition，`t=4` 才出现接触。

### 3.3 程序结束

```
program_end = max(end of every timed action)
```

- 只有 init、没有 timed action：`program_end = 0`。
- 结束仍腾空：warning `W_ENDS_AIRBORNE`，不是 error。
- 结束仍有 `UNKNOWN` 槽：warning `W_ENDS_UNKNOWN`。

---

## 4. 指令语义

### 4.1 `set target, value`（仅 `init`）

**前置条件：**

- 只能出现在 `init` block。
- target 属于 `arm.L/R`、`support.L/R` 或 `facing`。
- value 属于该 target 的值域。
- 同一 target 只能赋值一次。
- `HOLD` 不能在 init 使用（没有 previous value）。
- `NONE` 只能赋给 support。
- `UNSPECIFIED` 不能赋给任何身体槽。
- 两个初始支撑如果都是 contact，level 必须相同。

**效果：**

- 建立 t=0 的初始状态。
- 未赋值的槽位是 `UNKNOWN`，不是中立姿势。

### 4.2 `move target, destination, duration [from value]`

#### 手臂

**前置：**

- `a(target)` 不是 `NONE`。
- 如果给了 `from`：
  - 当前值是 concrete：必须等于 `from`，否则 `E_DISCONTINUITY`。
  - 当前值是 `ANY`：只有匹配的 1/26 个选择满足 → `MAY`，warning `W_FROM_ANY`。
  - 当前值是 `UNKNOWN`：`INDETERMINATE`，warning `W_FROM_UNKNOWN`（无法验证）。
- 如果当前值是 `UNKNOWN` 且没有 `from`：`INDETERMINATE`，warning `W_TRANSITION_FROM_UNKNOWN`。
- 如果当前值是 `ANY` 且没有 `from`：26 个选择都能移动到目标 → `MUST`，记 note。

**效果：**

- 区间内：记录 `current -> destination` 过渡；路径 `UNSPECIFIED`。
- `end` 时：`a(target) := destination`。
- 不改变其他槽位。
- 不计算中间角度/轨迹。

#### 支撑

**前置：**

- `s(target)` 是 concrete contact 或 `ANY`；`NONE` → `E_MOVE_NO_SUPPORT`；`UNKNOWN` → `E_SUPPORT_UNKNOWN`。
- 如果 `s(target)` 是 `ANY`，只有 contact 选择可执行 → 动作 `MAY`-valid。
- 如果给了 `from`，concrete 当前值必须匹配，否则 `E_DISCONTINUITY`。

**效果：**

- `end` 时：`s(target) := Contact(P, destination.level)`。
- end 后检查两个支撑的有效 level 是否收敛；不对称 → `E_UNSUPPORTED_ASYMMETRIC_SUPPORT`。
- 只允许 `P.level`；其他方向 → `E_UNSUPPORTED_SUPPORT_TRANSLATION`。

### 4.3 `hold target, duration`

**前置：**

- `arm` / `support` target。
- 当前值不是 `NONE`（否则 `E_HOLD_NONE`）。
- 当前值不是 `UNKNOWN`（否则 `E_HOLD_UNKNOWN`）。
- 当前值可以是 concrete 或 `ANY`；`ANY` 保持为 `ANY`，warning `W_HOLD_ANY`。
- 手臂 `ANY`：26 个选择都能 HOLD → `MUST`。
- 支撑 `ANY`：域包含 `NONE`，而 `HOLD NONE` 不合法，只有 contact 选择能 HOLD → `MAY`，并给 `W_MAY_VALID`。这是 0.1.1 对“ANY 包含 NONE 却仍无条件 OK”的修正。

**效果：**

- 区间内值不变。
- 结束不产生新值。
- `HOLD` 不“制造”知识：不能把 `UNKNOWN` 变成已知。

### 4.4 `air duration`

**前置：**

- 任一支撑为 `UNKNOWN` → `E_SUPPORT_UNKNOWN`。
- 对两个支撑的 `ANY` 域做组合枚举：
  - 所有组合都至少有一个 contact → `MUST`；
  - 部分组合有 contact → `MAY`（例如 ANY + NONE）；
  - 所有组合都没有 contact → `E_ALREADY_AIRBORNE`。

**效果：**

- `start`：两个 support 都设为 `NONE`。
- 区间内 `airborne = true`，`body_level = UNSPECIFIED`。
- `end`：仍是 `NONE`；必须由后续 `land` 恢复。
- 程序结束仍腾空 → warning。

### 4.5 `land [support,] P.level, duration`

**前置：**

- 任一支撑为 `UNKNOWN` → `E_SUPPORT_UNKNOWN`。
- 对两个支撑的 `ANY` 域做组合枚举：
  - 所有组合都是 `NONE` → `MUST`；
  - 只有部分组合是 `NONE` → `MAY`；
  - 没有组合是 `NONE` → `E_LAND_WHILE_SUPPORTED`（例如 ANY + concrete）。

**效果：**

- 区间内：仍未接触（landing transition）。
- `end`：指定的 support（默认两个）变为 `Contact(P,level)`。
- 单脚落地：另一个 support 保持 `NONE`；`airborne = false`，因为至少一个 contact。

### 4.6 `release support.L|support.R`

**前置：**

- 目标 support 是 concrete contact 或 `ANY`；`NONE` → `E_RELEASE_NO_SUPPORT`；`UNKNOWN` → `E_SUPPORT_UNKNOWN`。
- 目标 `ANY`：域包含 `NONE`，只有 contact 选择可执行 → `MAY`。
- 如果另一个 support 也是 `NONE`，拒绝 `E_RELEASE_LAST_SUPPORT`（用 `air` 表示整体腾空）。
- 如果另一个 support 是 `ANY`，允许，但 `MAY` + warning `W_RELEASE_INDETERMINATE`。
- 如果另一个 support 是 `UNKNOWN`，`INDETERMINATE` + warning。

**效果：**

- `start`：目标 support 变为 `NONE`。
- 瞬时动作，无 duration。
- 不改变另一个 support。

---

## 5. 不变量

| ID | 不变量 | 违反时 |
|---|---|---|
| I1 | 每个槽位值属于其定义域 | 静态错误 |
| I2 | 同一部位的非瞬时动作区间不能重叠 | `E_PART_OVERLAP` |
| I3 | `air`/`land` 区间不能与任何支撑动作/释放重叠 | `E_SUPPORT_CONFLICT` |
| I4 | 已完成 transition 的所有 contact 支撑 level 必须一致；正在收敛的支撑按目标 level 判断 | `E_UNSUPPORTED_ASYMMETRIC_SUPPORT`（静态或运行时） |
| I5 | 不允许自动补值：未写就是 `UNKNOWN`/`UNSPECIFIED`，不是默认姿态/路径 | 由构造保证；显式错误 |
| I6 | 水平方向必须有 concrete `facing` | `E_FACING_UNKNOWN` |
| I7 | `air`/`land` 前置条件使用有限域判定：`UNKNOWN` 拒绝；`ANY` 可 `MAY` | `E_SUPPORT_UNKNOWN` / `E_ALREADY_AIRBORNE` / `E_LAND_WHILE_SUPPORTED` |
| I8 | 静态错误时阻断符号执行 | `static_blocked = true`，无 timeline |
| I9 | 运行时错误时事件级回滚 | `final_state` 是最后有效状态；`partial_state`/`error_time` 单独保存；`final_time` 是最后有效/失败事件时刻 |

> I4 是一个**本项目的限制**，不是 Laban 规则：真实动作可以一只脚低、一只脚高。本轮没有足够语义解释这种不对称支撑，因此显式报错，而不是猜一个重心高度。错误码特意叫 `E_UNSUPPORTED_ASYMMETRIC_SUPPORT`，不是“语义冲突”。

> I9 的事务粒度是**单个事件点**，不是整个程序。失败事件的所有效果（包括同一时刻先成功的 release）都会回滚；跨事件的回滚日志/嵌套事务尚未实现。

---

## 6. 五个认识论概念

这是本项目最容易被误解的部分。它们不是五个同义词，也不都是“值”。

| 概念 | 类型 | 定义 | 例子 | 机器行为 | 非法使用 | 测试 |
|---|---|---|---|---|---|---|
| `HOLD` | **操作符** | 显式保持当前槽位值一段时间 | `hold support.L, 2` | 要求已知值；不改变值；`ANY` 保持 `ANY`；支撑 ANY → `MAY` | `hold` `NONE` → `E_HOLD_NONE`；`hold` `UNKNOWN` → `E_HOLD_UNKNOWN`；init 中 → `E_HOLD_IN_INIT` | `test_hold_retains_previous_value`, `test_support_any_hold_is_may_valid` |
| `NONE` | **支撑值** | 明确没有支撑（空集），不是未知 | `release support.L` 后 | `support.L = NONE`；`airborne` 可变为 true | 赋给 arm → `E_VALUE_NONE_NOT_ALLOWED`；作为目标 → `E_DESTINATION_NONE` | `test_none_is_explicit_absence_of_support` |
| `ANY` | **值 / 有限选择域** | 执行者可以在有限域中自由选择 | `set arm.L, ANY` | 有限枚举；动作可为 MUST/MAY；不展开多世界 | 作为 move 目标 → `E_DESTINATION_EPISTEMIC` | `test_any_and_unknown_are_not_the_same_value`, `test_any_limb_move_is_must_without_from_and_may_with_from` |
| `UNKNOWN` | **值** | 信息缺失，不是自由 | 未在 init 设置的 arm | 不能证明支撑；hold 失败；move 可继续但 `INDETERMINATE` | `hold UNKNOWN` → `E_HOLD_UNKNOWN`；air/land 前置 → `E_SUPPORT_UNKNOWN` | `test_unknown_slot_is_reported_and_not_defaulted` |
| `UNSPECIFIED` | **属性状态** | 某属性没有被约束 | 每个 move 的 path | 不生成默认；只记录 UNSPECIFIED | 赋给身体槽 → `E_VALUE_UNSPECIFIED_IS_DERIVED` | `test_unspecified_is_derived_not_assigned` |

### 6.1 为什么不用 null

- `null` 无法区分“没有”“不知道”“任意”“没约束”“保持”。
- 例如：
  - 支撑列没有支撑 → `NONE`
  - 没有写 initial arm → `UNKNOWN`
  - 执行者可自由选择 → `ANY`
  - 路径没约束 → `UNSPECIFIED`
  - 保持上一状态 → `HOLD`
- 五者导出的检查结果不同：
  - `hold NONE` 和 `hold UNKNOWN` 都失败，但错误码不同。
  - `air` 在 `ANY` 与 `UNKNOWN` 下：`ANY` 可能是 `MAY`，`UNKNOWN` 是 `E_SUPPORT_UNKNOWN`。
  - `UNSPECIFIED` 不会让 `air` 失败，因为它不是支撑槽的值。

### 6.2 ANY 的量词模型（0.1.1）

`ANY` 的域是有限的：手臂 26 个方向格；支撑 4 个选择（3 contact + NONE）。

对每个动作计算 `validity`：

| 结果 | 含义 | 机器行为 |
|---|---|---|
| `MUST` | 所有允许选择都满足前置条件 | 执行；`status = ok`，`guarantee = MUST_VALID` |
| `MAY` | 至少一种选择满足，但不是所有 | 执行一个允许的抽象选择；`status = ok`，`guarantee = MAY_VALID` |
| `INDETERMINATE` | 涉及 `UNKNOWN`，无法枚举 | 记录不确定性；`guarantee = INDETERMINATE`；不声称所有选择 |
| `INVALID` | 没有选择满足，或静态错误 | 错误；无成功执行 |

关键例子：

- `hold support.L`，`support.L = ANY`：支撑域包含 `NONE`，`HOLD NONE` 非法 → `MAY`，不是无条件 OK。
- `air`，`support.L = ANY`、`support.R = NONE`：4 个组合中 3 个有 contact → `MAY`。
- `air`，`support.L = ANY`、`support.R = P.mid`：所有组合都有 `support.R` → `MUST`。
- `move arm.L`，`arm.L = ANY` 且没有 `from`：26 个选择都能移动 → `MUST`。
- 同一 move 带 `from P.low`：只有 1/26 个选择匹配 → `MAY`。

> **限制：** 这是“有限域上的量词判定 + 单项抽象执行”，不是多世界分支模型检查。`MAY` 的结果是一个允许的抽象选择，不代表所有表演者选择都合法。`UNKNOWN` 不展开。

---

## 7. 错误与诊断

### 7.1 诊断结构

```json
{
  "code": "E_DISCONTINUITY",
  "severity": "error",
  "message": "arm.L is P.low at 0, but the move declares from B.high",
  "span": {"line": 9, "column": 5, "end_line": 9, "end_column": 35},
  "notes": [],
  "related": [],
  "help": "..."
}
```

### 7.2 主要错误码

| 类别 | 代码 | 含义 |
|---|---|---|
| 词法/语法 | `E_LEX_TAB`, `E_LEX_CHAR`, `E_SYNTAX`, `E_HEADER_EXPECTED`, `E_TIME_LABEL`, `E_TRAILING_INPUT` | 源文本无法解析 |
| 结构 | `E_PROGRAM_EMPTY`, `E_EMPTY_BLOCK`, `E_DUPLICATE_INIT`, `E_INIT_NOT_FIRST`, `E_DUPLICATE_TIME`, `E_TIME_ORDER` | block 结构错误 |
| 目标/值 | `E_UNKNOWN_TARGET`, `E_UNSUPPORTED_BODY_PART`, `E_UNKNOWN_DIRECTION`, `E_LEVEL_REQUIRED`, `E_AMBIGUOUS_PLACE`, `E_VALUE_NONE_NOT_ALLOWED`, `E_VALUE_UNSPECIFIED_IS_DERIVED` | 值域错误 |
| 不支持 | `E_UNSUPPORTED_SEMANTICS`, `E_UNSUPPORTED_SUPPORT_TRANSLATION`, `E_UNSUPPORTED_FACING_CHANGE` | 识别的 Laban 语义，但本轮不可执行 |
| 时间/冲突 | `E_DURATION`, `E_PART_OVERLAP`, `E_SUPPORT_CONFLICT` | 区间错误 |
| 支撑 | `E_MOVE_NO_SUPPORT`, `E_SUPPORT_UNKNOWN`, `E_ALREADY_AIRBORNE`, `E_LAND_WHILE_SUPPORTED`, `E_RELEASE_NO_SUPPORT`, `E_RELEASE_LAST_SUPPORT`, `E_UNSUPPORTED_ASYMMETRIC_SUPPORT` | 支撑状态错误/限制 |
| 连续性 | `E_DISCONTINUITY`, `E_HOLD_NONE`, `E_HOLD_UNKNOWN` | 前置状态不满足 |
| 朝向 | `E_FACING_UNKNOWN` | 缺 front |
| 认识论 | `E_DESTINATION_EPISTEMIC`, `E_VALUE_UNSPECIFIED_IS_DERIVED` | 把属性/选择误当值 |

### 7.3 警告

| 代码 | 含义 |
|---|---|
| `W_INITIAL_UNKNOWN` | 某些初始槽位未设置，按 `UNKNOWN` 开始 |
| `W_TRANSITION_FROM_UNKNOWN` | 从 UNKNOWN 开始 move，连续性无法验证 |
| `W_FROM_UNKNOWN` | `from` 声明无法验证 |
| `W_FROM_ANY` | 从 ANY 开始，`from` 只是存在性满足 |
| `W_HOLD_ANY` | HOLD 保留了 ANY，不是具体值 |
| `W_MAY_VALID` | 该动作只是 MAY-valid（部分允许选择可执行） |
| `W_INDETERMINATE` | 该动作涉及 UNKNOWN，无法枚举验证 |
| `W_RELEASE_INDETERMINATE` | 释放一只脚时另一只脚是 ANY/UNKNOWN |
| `W_ENDS_AIRBORNE` | 程序结束时仍腾空 |
| `W_ENDS_UNKNOWN` | 程序结束时仍有 UNKNOWN 槽 |

---

## 8. 执行算法

```
compile(source):
    program, parse_diags = parse(source)
    analysis = lower_and_static_check(program, parse_diags)
    motion_ir = build_ir(analysis)          # 不可变；不运行、不带 runtime status

    if analysis.errors:
        return Execution(status=invalid, guarantee=INVALID, timeline=[], ...)

    σ = initial_state(analysis)
    last_valid = σ
    schedule = {}
    times = {0, program_end} ∪ starts ∪ ends

    for t in sorted(times):
        pre_event = σ.clone()
        try:
            apply_end_effects_at(t)       # 先结束
            for action starting at t:
                check_preconditions(action, σ)   # MAY / INDETERMINATE / fail
                apply_start_effects(action, σ)
                schedule_end(action)
            if some action ended at t:
                check_support_level_invariant(t)  # 按目标 level 判断收敛
        except RuntimeError:
            partial_state = σ.clone()
            σ = pre_event                    # 事件级回滚
            mark touched non-failing actions rolled_back
            break

        last_valid = σ.clone()
        record_phase([t, next_t), active_actions)

    check_end_warnings()
    guarantee = MUST_VALID | MAY_VALID | INDETERMINATE | INVALID
    return Execution(status, guarantee, final_state=σ,
                     partial_state, action_states, timeline, diagnostics)
```

**确定性：** 给定源文件、初始值和 `ANY` 的单项抽象选择策略，输出是确定的。`set` 迭代、JSON key 顺序、事件顺序都固定。

**IR/执行分离：** `motion_ir` 在 `execute` 之前构建；`Action` 是不可变 dataclass，没有 `status`/`failure_code`。运行状态存在于 `Execution.action_states`。

**事件级事务：** 同一时刻的全部效果先应用，再检查不变量；失败则回滚到事件前状态。`final_state` 是最后有效状态，`partial_state` 保留失败尝试，`error_time` 给出失败时刻。

---

## 9. 本机器的已知限制

1. **没有多世界/模型检查**：`ANY` 在有限域上做 MUST/MAY/INDETERMINATE 判定，但只执行一个允许的抽象选择。
2. **没有路径语义**：所有 move 的 path 是 `UNSPECIFIED`。
3. **没有身体细分**：前臂/手永远 `UNSPECIFIED`。
4. **没有支撑几何**：`P` 不映射到坐标；重心高度保持 `UNSPECIFIED`，不由支撑 level 派生。
5. **没有步态/重心转移**：支撑只能改 level，不能平移。
6. **没有转身**：facing 静态；room vector 在每次状态输出时按当时 facing 解析。
7. **没有接触/关系/动力学**：状态槽存在，但只取 `UNSPECIFIED`。
8. **没有图形互操作**：文本与 Labanotation 图形之间没有自动转换。
9. **没有物理正确性**：所有时间/支撑/落地语义都是符号约定，不是物理仿真。
10. **LAB/KIN 差异未完全处理**：明确选 LAB，但只实现了极小的 LAB 子集。
11. **回滚粒度是事件级**：没有跨事件事务日志或嵌套事务。

---

## 10. 给审查者的检查点

请重点审查：

1. `MOVE` 的终点语义（F2）是否符合你对 Laban 方向符号的理解。
2. `P.low/P.high` 作为肢体垂直方向、`P.mid` 禁用，是否合理。
3. 支撑 `P.level` 表示身体 level、双支撑 level 必须一致的约束是否过强。
4. `air` 在区间开始释放、`land` 在区间结束接触（F9）是否符合你的时间直觉。
5. 沉默 = 保持（F8）是否应改为“支撑列默认离地”。
6. `ANY` 的 MUST/MAY/INDETERMINATE 量词模型与“单项抽象选择执行”是否可接受。
7. `UNSPECIFIED` 只用于属性、不用于槽位，是否覆盖了你说的“未指定路径”。
