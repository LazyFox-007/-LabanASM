# LabanASM

**一种以 Labanotation 语义为参照的、文本化、可解析、可符号执行的人体动作汇编语言。**

> 当前版本：`0.1.1`（语义加固版：ANY 量词、事务式提交、IR/执行分离）  
> 这不是完整 Labanotation 实现，也不是图形舞谱转换器、动画工具或物理仿真器。  
> 本轮目标：语义基准、抽象执行机、文本语言、编译器前端、符号执行验证。

---

## 1. 这是什么

LabanASM 把“身体部位 + 方向/高度 + 时间 + 支撑状态 + 认识论状态”写成可检查的文本程序，并在一台**人体动作符号抽象机**上执行。

它维护：

- 初始状态与后续状态转移；
- 左右手臂、左右支撑；
- 9 个水平方向 × 3 个 level（26 个非零方向 + place）；
- 静态 facing / 身体参照系；
- 时间区间、并行、先后、重叠；
- 支撑接触、单脚释放、腾空、落地；
- `HOLD` / `NONE` / `ANY` / `UNKNOWN` / `UNSPECIFIED` 的严格区分；
- 路径/动力学/接触/关系/子环节的 `UNSPECIFIED` 状态。

它**不**维护：

- 真实关节角度、力矩、肌肉、碰撞、重心轨迹；
- 前臂/手/肘/腕、躯干、头、腿/脚（本轮）；
- 转身、屈伸、旋转、路径形状、接触、关系、动力学（本轮）；
- 图形 Labanotation 的导入/导出；
- 视频识别、AI 动作生成、动画渲染。

完整的语义覆盖和未实现项见 [`docs/01_COVERAGE.md`](docs/01_COVERAGE.md)。

---

## 2. 快速开始

要求：Python 3.11+；**无第三方依赖**。

```powershell
# 检查 + 符号执行 + 人类可读时间线
python -m labanasm run examples/vertical_slice.laba

# 只做检查和状态检查
python -m labanasm check examples/vertical_slice.laba

# 输出 MotionIR JSON
python -m labanasm ir examples/vertical_slice.laba

# 人类报告 + MotionIR + execution trace 的 JSON
python -m labanasm run examples/vertical_slice.laba --json
```

示例程序：

```laba
# 下蹲 + 双臂前平举；腾空；落地
init:
    set support.L, P.mid
    set support.R, P.mid
    set arm.L, P.low
    set arm.R, P.low
    set facing, F

@0:
    move support.L, P.low, 2
    move support.R, P.low, 2
    move arm.L, F.mid, 2
    move arm.R, F.mid, 2

@2:
    air 1

@3:
    land P.low, 1
```

实际输出（节选；完整输出见 [`docs/04_TEST_RESULTS.md`](docs/04_TEST_RESULTS.md)）：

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
  actions: a01 MOVE support.L -> P.low [0,2); ...
  arm.L = P.low [body=(0,0,-1) room=(0,0,-1)]
  body: airborne=False level=TRANSITION
  transition: support.L P.mid -> P.low (path=NOT_APPLICABLE)
  transition: arm.L P.low -> F.mid (path=UNSPECIFIED)
...
[2, 3)
  arm.L = F.mid [body=(0,1,0) room=(0,1,0)]
  support.L = NONE (no support)
  body: airborne=True level=UNSPECIFIED
...
Final state @4
  support.L = P.low (contact)
  support.R = P.low (contact)
  body: airborne=False level=low
  unconstrained child segments: forearm.L, hand.L, forearm.R, hand.R (UNSPECIFIED)
  path: UNSPECIFIED for every move; no straight or curved trajectory is inferred
```

---

## 3. 语言一眼看懂

| 语句 | 含义 |
|---|---|
| `init:` | 建立 t=0 前的初始状态；只允许 `set` |
| `@0:` | 时间标签；同一标签内并行 |
| `set support.L, P.mid` | 支撑.L 在自身 place、身体 mid level 承重 |
| `set arm.L, P.low` | 左臂向下（形式化：place low） |
| `set arm.R, ANY` | 右臂由执行者自由选择 |
| `set facing, F` | 建立静态身体朝向；水平方向必需 |
| `move arm.L, F.mid, 2` | 2 ticks 内到达身体坐标 F.mid |
| `move support.L, P.low, 2` | 2 ticks 内把身体降到 low；支撑保持同 place |
| `hold arm.L, 1` | 显式保持 1 tick；要求已知值 |
| `air 1` | 双支撑释放 1 tick |
| `land P.low, 1` | 1 tick 落地；默认双支撑 |
| `release support.R` | 瞬时释放右脚；不能释放最后一个已证实支撑 |
| `move ... from B.high` | 本项目的连续性断言（扩展） |

详细语法：[`docs/03_LANGUAGE.md`](docs/03_LANGUAGE.md)。

### 3.1 五个不能混淆的概念

| 概念 | 是什么 | 不是什么 |
|---|---|---|
| `HOLD` | 显式保持上一值 | 不是“没有写动作”的同义词 |
| `NONE` | 明确没有支撑 | 不是未知 |
| `ANY` | 有限选择域，执行者可自由选择 | 不是未知 |
| `UNKNOWN` | 信息缺失 | 不是自由 |
| `UNSPECIFIED` | 某属性没有被约束 | 不是身体槽的值 |

`ANY` 在 0.1.1 中有量词语义：

- `MUST_VALID`：所有允许选择都满足检查；
- `MAY_VALID`：至少一种选择可执行，但不是所有；
- `INDETERMINATE`：涉及 `UNKNOWN`，无法枚举验证。

例如：

```laba
set arm.R, UNKNOWN     # 不知道右臂在哪
set arm.L, ANY         # 左臂可以任意，但由执行者选择
hold support.L, 2      # 保持已知支撑
release support.R      # 明确撤销支撑
# 每个 move 的 path 是 UNSPECIFIED，不是直线
```

因此，`hold support.L` 在 `support.L = ANY` 时不再是无条件 OK：支撑 ANY 的域包含 `NONE`，而 `HOLD NONE` 不合法，所以该动作是 `MAY_VALID`，并给出 `W_MAY_VALID`。

---

## 4. 编译器流水线

```text
LabanASM source
    │  lexer / parser（行式 + 缩进 block）
    ▼
AST
    │  target/value 域检查、时间顺序、区间冲突、facing 前置
    ▼
MotionIR（不可变编译产物：body-relative 值 / constraints / diagnostics）
    │  符号抽象机：事件排序、前置条件、状态效果、事务式提交
    ▼
ExecutionTrace（phases + final/partial state + action_states + diagnostics）
    │
    ├─ human-readable semantic timeline
    └─ deterministic JSON（见 docs/schema/）
```

### 4.1 状态

```json
{
  "facing": {"kind": "FACING", "direction": "F"},
  "arms": {"arm.L": {"kind": "LIMB_POSITION", "text": "F.mid"}},
  "supports": {"support.L": {"kind": "NONE", "text": "NONE"}},
  "body": {
    "airborne": true,
    "center_of_gravity": {"height": "UNSPECIFIED", "horizontal": "UNSPECIFIED"}
  },
  "contacts": {"status": "UNSPECIFIED"},
  "relations": {"status": "UNSPECIFIED"},
  "dynamics": {"status": "UNSPECIFIED"},
  "unspecified": {"child_segments": {"forearm.L": "UNSPECIFIED"}}
}
```

### 4.2 每条指令的语义

- **作用对象**：`arm.L/R`、`support.L/R`；`facing` 仅 init。
- **执行时间**：显式 time label + duration；半开区间。
- **前置条件**：已知值、支撑接触、airborne、from 匹配、facing 已知等。
- **状态效果**：末态赋值 / 释放 / 建立接触。
- **附加约束**：path/dynamics/child segments 的 `UNSPECIFIED`。

完整定义：[`docs/02_MACHINE.md`](docs/02_MACHINE.md)。

---

## 5. 语义基准

**主基准：**

> Ann Hutchinson Guest, *Labanotation: The System of Analyzing and Recording Movement*, 4th ed., Routledge, 2005.  
> DOI: <https://doi.org/10.4324/9780203823866>

**标准化参照：**

> International Council of Kinetography Laban（ICKL），公开会议记录。

**明确选择：**

- 选 **LAB / Guest** 传统，不混用 KIN。
- 不用“Laban 官方语义”自称；本项目是 `LAB-GUEST-2005+ICKL` 的**形式化子集**。
- 所有规则标 `[S]`（资料明确）/ `[F]`（本项目形式化）/ `[U]`（未解决）。
- 完整来源、短引文、可达性限制：[`docs/00_SEMANTIC_BASELINE.md`](docs/00_SEMANTIC_BASELINE.md)。

关键限制：Guest 全书正文付费墙，未取得全文；可核验的是出版社目录/章节摘要、ICKL 公开会议记录、CNEM 技术报告和同行评议二手研究。**不编造章节页码或未读到的规则。**

---

## 6. 测试

```powershell
python -m unittest discover -s tests -t . -v
```

当前：**89 个测试，全部通过**（Python 3.11.9 / Windows；无第三方依赖）。

测试覆盖：

- 单手臂状态转移；
- 多部件并行；
- 下蹲 + 手臂并行；
- 腾空与恢复支撑；
- 起始状态与上一状态不连续；
- 同部位时间区间冲突；
- 支撑状态与非承重状态冲突；
- `HOLD` 与 `NONE` 的差异；
- `ANY` 与 `UNKNOWN` 的差异；
- 未支持语义显式报错；
- 不自动补全路径/关节/手部细节；
- 语法/时间/支撑/认识论错误；
- CLI、MotionIR 确定性、方向格/参照系。

实际运行输出与逐项对照：[`docs/04_TEST_RESULTS.md`](docs/04_TEST_RESULTS.md)。

---

## 7. 目录结构

```text
LabanLang/
├── labanasm/
│   ├── ast.py            # 表面 AST
│   ├── checker.py        # 类型/时间/状态形状检查 + IR lowering
│   ├── cli.py            # 命令行
│   ├── compiler.py       # source → analysis → execution → IR
│   ├── diagnostics.py    # 错误码/span/诊断
│   ├── ir.py             # MotionIR 数据结构与 JSON
│   ├── machine.py        # 符号抽象机
│   ├── parser.py         # 行式 parser
│   ├── report.py         # 人类可读时间线
│   ├── semantics.py      # 方向/level/target/value 定义
│   └── syntax.py         # 行/缩进/token
├── tests/
│   ├── test_language.py
│   ├── test_positive.py
│   ├── test_negative.py
│   ├── test_epistemic.py
│   └── test_cli.py
├── examples/
│   ├── vertical_slice.laba
│   ├── epistemic.laba
│   ├── facing_left.laba
│   ├── invalid_overlap.laba
│   └── invalid_unsupported.laba
├── docs/
│   ├── 00_SEMANTIC_BASELINE.md
│   ├── 01_COVERAGE.md
│   ├── 02_MACHINE.md
│   ├── 03_LANGUAGE.md
│   ├── 04_TEST_RESULTS.md
│   ├── 05_NEXT.md
│   └── schema/            # MotionIR / ExecutionTrace JSON contract
└── README.md
```

---

## 8. 已知限制（最重要的）

1. **不是完整 Labanotation**：没有前臂/手/躯干/头/腿/脚、转身、屈伸、旋转、路径、接触、关系、动力学、群体。
2. **支撑只支持 P level 变化**：不能 step/travel/转移重心。
3. **facing 静态**：不能转身。
4. **path 永远 `UNSPECIFIED`**：不补直线、弧线或 waypoints。
5. **子环节永远 `UNSPECIFIED`**：上臂动不会自动生成肘/腕/手姿态。
6. **ANY 不展开为多世界**：只做有限域上的 MUST/MAY/INDETERMINATE 判定，不做分支模型检查。
7. **没有物理正确性**：所有时间/支撑/落地都是符号约定。
8. **没有图形互操作**：不能从图形谱反汇编，也不能生成图形谱。
9. **LAB/KIN 未统一**：明确选 LAB，且只实现极小 LAB 子集。
10. **资料可达性有限**：没有 Guest 全文；不声称覆盖未读到的规则。
11. **状态提交是事件级的**：失败事件回滚到最后有效状态，但不实现跨事件的回滚日志或事务嵌套。

下一阶段建议：[`docs/05_NEXT.md`](docs/05_NEXT.md)。

---

## 9. 请审查什么

1. `MOVE` 的终点语义（F2）是否符合你对 Laban 方向符号的理解。
2. `P.low/P.high` 作为肢体垂直方向、`P.mid` 禁用是否合理。
3. 支撑 `P.level` / 双支撑 level 约束是否过强。
4. `air` 开始释放、`land` 结束接触的时间边界。
5. 沉默 = 保持（F8）是否应改为“支撑列默认离地”。
6. `ANY` 的 MUST/MAY/INDETERMINATE 量词模型与“单项选择执行”是否可接受。
7. 覆盖表是否遗漏关键 Laban 类别。

本轮到此停止；审查通过后再进入下一批语义。

---

## 10. License

MIT License. See [LICENSE](LICENSE).

Copyright (c) 2026 LazyFox-007.
