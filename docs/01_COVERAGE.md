# 01 · Laban 语义覆盖登记表（v0.1.1）

> 这不是“完整 Labanotation 已实现”的清单，而是一份**可检查的覆盖账本**。  
> 状态只有四种：`IMPLEMENTED` / `PARTIAL` / `UNSUPPORTED` / `OUT OF SCOPE`。  
> `UNSUPPORTED` 必须对应显式报错或显式“无语法入口”，不能静默忽略。  
> 参考来源编号见 `00_SEMANTIC_BASELINE.md` §7。

---

## 1. 状态与证据约定

| 状态 | 含义 | 代码行为 |
|---|---|---|
| `IMPLEMENTED` | 在本轮定义域内可解析、检查、执行、测试 | 有 IR、状态效果、测试 |
| `PARTIAL` | 只实现了定义域的一个受控子集 | 超出子集必须报错或标 `UNSPECIFIED`，不能猜 |
| `UNSUPPORTED` | 资料中存在/项目承认的 Laban 语义，但本轮不可执行 | 已知语句头/目标/值 → 显式错误；无语法入口 → 文本说明 |
| `OUT OF SCOPE` | 明确不在本轮目标 | 文档声明，不实现 |
| `RESEARCH` | 资料不足或版本冲突，先登记问题 | 不写成“官方规则” |

**证据标记：**

- `[S]` 资料明确写出（见 baseline 的短引文）。
- `[F]` 本项目形式化解释。
- `[U]` 未解决/上下文依赖。
- `[N]` 本轮未直接核验。

---

## 2. 当前垂直切片：用户要求逐项对照

| # | 用户要求 | LabanASM 实现 | 状态 | 测试 |
|---|---|---|---|---|
| 1 | 初始状态 | `init:` + `set`；未设置槽位 = `UNKNOWN` | `IMPLEMENTED` | `test_base_init_has_no_errors`, `test_unknown_slot_is_reported_and_not_defaulted` |
| 2 | 左右手臂 | `arm.L` / `arm.R`，整段方向状态 | `PARTIAL`（无前臂/手/肘/腕） | `test_single_arm_transition`, `test_multiple_parts_parallel` |
| 3 | 左右支撑 | `support.L` / `support.R`，接触 / `NONE` / `ANY` / `UNKNOWN` | `PARTIAL`（仅 P level） | `test_release_one_support`, `test_land_on_one_support` |
| 4 | P/F/B/L/R + 四斜向 | 9 个水平格 × 3 level；`P.low/high` 可作肢体垂直方向 | `PARTIAL`（无 pins/中间方向/精确角度） | `test_27_cells_and_26_orientations`, `test_facing_rotates_body_frame` |
| 5 | low/mid/high | 定性 level；IR 中为字符串，不伪造角度 | `PARTIAL` | `test_single_arm_transition`, `test_squat_and_arms_parallel_then_air_then_land` |
| 6 | 时间区间/持续时间 | 精确有理数 tick；半开区间 `[start,end)` | `IMPLEMENTED`（在本语法内） | `test_decimal_duration_is_exact`, `test_decimal_duration_and_phase_boundary` |
| 7 | 并行/先后 | 同 label 并行；label 严格递增；不同部位可跨 label 重叠 | `IMPLEMENTED` | `test_multiple_parts_parallel`, `test_overlap_on_different_parts_is_allowed` |
| 8 | 状态连续性 | 沉默保持；`from` 显式检查；同部位区间冲突 | `IMPLEMENTED`（在 F8 语义内） | `test_discontinuous_from_value`, `test_same_part_overlap` |
| 9 | 支撑消失/腾空/恢复 | `air`（双支撑释放）、`release`（单支撑）、`land`（恢复） | `PARTIAL`（无重心转移/步态） | `test_air_and_recover_support`, `test_release_one_foot_then_air_then_land` |
| 10 | HOLD/NONE/ANY/UNKNOWN/UNSPECIFIED | 五个不同的机器概念；`ANY` 有 MUST/MAY/INDETERMINATE 量词；非法使用有独立错误 | `IMPLEMENTED`（在本轮定义域内） | 见 §3.F |
| 11 | 明确错误诊断 | 稳定错误码 + 行/列 + note/help | `IMPLEMENTED` | 全部 `test_negative.py` |
| 12 | MotionIR + 符号执行输出 | `MotionIR` JSON + 语义状态时间线 + JSON trace | `IMPLEMENTED` | `test_motion_ir_has_explicit_constraints`, `test_run_json` |

> 结论：第 1–12 项都有可运行实现，但第 2/3/4/5/9 项是**受控子集**，不是完整 Laban 语义。

---

## 3. 完整覆盖登记

### A. 身体部位与身体环节

| ID | 语义类别 | 参考来源 | 资料中的含义 | LabanASM 表示 | 执行规则 | 状态 | 测试 | 未解决歧义 |
|---|---|---|---|---|---|---|---|---|
| A1 | 左右手臂 | S1 ch. “Arm Gestures”; S2 “Parts of the Limbs” | 手臂是独立 gesture 列；可细分上臂/前臂/手 | `arm.L` / `arm.R`，方向 + level | 状态槽；`MOVE` 在区间末到目标；`HOLD` 保持 | `PARTIAL`（整段） | `test_single_arm_transition` | 手臂方向是“自由端目的地”还是“运动方向”；见 B15 |
| A2 | 左右支撑（脚/腿承重） | S2 “Aerial Steps”; S3 1959; S5 KIN/LAB | 支撑列分左右；承重/离地有专门语义 | `support.L` / `support.R`；contact / `NONE` / `ANY` / `UNKNOWN` | `MOVE` 改 level；`RELEASE`/`AIR`/`LAND` 改接触 | `PARTIAL`（不建模脚/腿段） | `test_release_one_support`, `test_land_on_one_support` | 支撑点、脚形、重心投影未建模 |
| A3 | 重心 / 支撑基底 | S1 ch. “Equilibrium, Loss of Balance”; S2 “Supporting…” | 重心与支撑基底的关系是平衡语义核心 | `body.center_of_gravity` 存在但 `height`/`horizontal` 均为 `UNSPECIFIED` | 不派生；不假设支撑高度=重心高度 | `UNSUPPORTED`（仅保留槽位） | `test_squat_and_arms_parallel_then_air_then_land` | 不计算投影/支撑多边形；见 D9 |
| A4 | 躯干 / 全身 | S1 ch. “Parts of the Torso; Inclusions” | 躯干可作为整体或分部动作 | 无槽位；`torso` 等目标显式报错 | 不执行 | `UNSUPPORTED` | `test_forearm_is_recognized_but_unsupported`（同机制） | 躯干分部、inclusion、带随 |
| A5 | 前臂 / 手 / 手指 / 肘 / 腕 | S2 “Parts of the Limbs”; S1 ch. “Specific Parts of the Limbs; Movements of Hands” | 关节符号可指近端环节；手部有专门动作 | 仅作为 `UNSPECIFIED` 子环节槽位；写入报 `E_UNSUPPORTED_BODY_PART` | 永不因上臂动作自动补角度 | `UNSUPPORTED` | `test_path_and_child_segments_are_not_inferred`, `test_forearm_is_recognized_but_unsupported` | 刚性带随/世界方向保持/独立指定；见 E10 |
| A6 | 腿 / 膝 / 踝 / 脚 / 脚趾 | S1 ch. “Leg Gestures”, “Positions of the Feet” | 腿 gesture 与支撑不同；脚的位置有符号 | 仅 `support.L/R` 抽象接触；`leg.L` 等报错 | 不执行 | `UNSUPPORTED` | `test_forearm_is_recognized_but_unsupported`（同机制） | 腿 gesture、脚形、膝/踝角度 |
| A7 | 头 / 颈 / 胸 / 骨盆 / 肩 | S1 ch. “Parts of the Torso”, “Rotation of the Torso and Head” | 躯干/头可分部位、可旋转 | 无槽位；报错 | 不执行 | `UNSUPPORTED` | —（错误机制同 A4） | 分部 front、躯干旋转、肩带 |
| A8 | 关节符号 / 肩/髋预符号 | S2 “Parts of the Limbs” | 关节符号指示近端环节的空间放置；肩/髋例外 | 无语法入口 | 不执行 | `UNSUPPORTED` | — | 关节与段的方向关系；肩/髋的例外规则 |
| A9 | body cross of axes / carrying along | S5 CNEM; S6 ICKL 2015（片段） | LAB 的带随/身体十字轴与 KIN 不同 | 只有静态 `facing`；无 body cross | 不执行 | `UNSUPPORTED` | — | LAB/KIN 默认 hold 差异；见 B6 |
| A10 | 在身体其他部位上支撑 | S1 ch. “Supporting on Various Parts of the Body” | 可跪、坐、卧、以身体其他部位承重 | 无 | 不执行 | `UNSUPPORTED` | — | 支撑集合的域；空白支撑列上下文；见 D7 |

### B. 空间、方向、参照系

| ID | 语义类别 | 参考来源 | 资料中的含义 | LabanASM 表示 | 执行规则 | 状态 | 测试 | 未解决歧义 |
|---|---|---|---|---|---|---|---|---|
| B1 | 8 个水平方向 + place | S1 TOC; S2 “Tilting”; S8 27-sector | 前/后/左/右 + 四斜 + place | `F,B,L,R,FL,FR,BL,BR,P` | 身体坐标格；`facing` 映射到 room | `PARTIAL`（定性格，无精确角度） | `test_27_cells_and_26_orientations` | 方向符号的目的地/运动歧义；见 B15 |
| B2 | low / mid / high | S1 TOC; S8 | 三个定性高度层 | `.low/.mid/.high` | 只作定性分量；不换算角度 | `PARTIAL` | `test_single_arm_transition` | 具体角度、不同部位/流派差异 |
| B3 | 27 个方向格 | S8 二手描述；S1 TOC | 9 水平 × 3 level = 27 格 | 3×3×3；`P.mid` 对肢体无方向 | 26 个非零向量 + place | `PARTIAL` | `test_27_cells_and_26_orientations` | 27 格不是唯一官方坐标化；pins/中间方向未做 |
| B4 | 四个水平斜方向 | S1 TOC; S2 | 斜前/斜后等 | `FL,FR,BL,BR` + level | 同 B1 | `IMPLEMENTED`（格内） | `test_facing_rotates_body_frame` | 角度、长度 |
| B5 | facing / front / 参照系 | S2 “Systems of Reference” | 方向必须说明相对于什么参照系 | `set facing, F`（仅 init）；`FacingSpec` | body → room 的 45° 离散旋转 | `PARTIAL` | `test_facing_left_rotates_room_vector`, `test_horizontal_direction_requires_facing` | 转身、body/constant cross、divided fronts |
| B6 | standard / body / constant cross of axes | S5 CNEM; S1 ch. “Systems of Reference” | 不同十字轴决定方向如何随身体/空间变化 | 仅 standard/room + 静态 body；无 cross 符号 | 不执行 | `UNSUPPORTED` | — | LAB/KIN 的 cross 规则；带随 |
| B7 | 转身 / turns / rotation of whole body | S1 ch. “Turns”; S5 | 全身转向、旋转轴、度数 | `turn` 等语句头报 `E_UNSUPPORTED_SEMANTICS` | 不执行 | `UNSUPPORTED` | `test_turn_is_recognized_but_unsupported` | 旋转轴、front、度数、与支撑的关系 |
| B8 | tilting / inclining | S1 ch. “Tilting” | 部位离开正常位置的方向倾斜 | 无语法入口 | 不执行 | `UNSUPPORTED` | — | 倾斜与方向/level 的耦合 |
| B9 | paths / floor patterns | S1 ch. “Floor Patterns, Paths”; S7 | 路径是独立语义；符号不描述轨迹 | `path = UNSPECIFIED`（所有 MOVE） | 不生成 waypoints/直线/弧线 | `UNSUPPORTED`（仅保留 UNSPECIFIED） | `test_path_and_child_segments_are_not_inferred` | 未指定路径的含义；路径符号语法 |
| B10 | space measurement / distance | S1 ch. “Space Measurement; Flexion, Extension” | 距离/空间测量是独立记号 | 无 | 不执行 | `UNSUPPORTED` | — | 距离、支撑点几何 |
| B11 | pins / intermediate directions / 精确方向 | S1 ch. “Variations in Positions, Paths, and Steps” | pins 可给更细方向/位置 | 无 | 不支持 | `UNSUPPORTED` | — | pins 的平面/脚关系；黑/白 pin |
| B12 | divided fronts | S5 | LAB 可考虑 4 个 front；KIN 2 个 | 无 | 不执行 | `UNSUPPORTED` | — | 躯干/骨盆/胸/头 fronts |
| B13 | addressing / group formations / floor plan | S1 TOC; S5 | 群体/舞台调度/面向 | 无 | 不执行 | `UNSUPPORTED` | — | 群体坐标系；见 F14 |
| B14 | support translation / steps / travel | S1 ch. “Variations in Steps”; S2 | 步、走、跑、跳的支撑转移 | `MOVE support` 只允许 `P.level`；其他方向报 | 不执行平移 | `UNSUPPORTED` | `test_support_translation_is_unsupported` | step 的距离/方向/重心转移 |
| B15 | 方向符号：目的地 vs 运动方向 | S2 “Tilting” 摘要；S6 ICKL 2015 片段 | 摘要支持“自由端目的地”；会议讨论提示支撑/gesture 可能不同 | 统一采用终点语义（F2） | `MOVE` 在 end 设置目标 | `PARTIAL` | `test_single_arm_transition` | **关键开放问题**：支撑是否表示 motion；不同部位是否不同 |

### C. 时间、顺序、节奏

| ID | 语义类别 | 参考来源 | 资料中的含义 | LabanASM 表示 | 执行规则 | 状态 | 测试 | 未解决歧义 |
|---|---|---|---|---|---|---|---|---|
| C1 | duration / 符号长度 | S1 TOC; S7 | 符号长度表示持续时间 | 显式 `duration`；Fraction | 半开区间；end 时达目标 | `IMPLEMENTED`（语法内） | `test_decimal_duration_is_exact` | 图形长度如何映射到 tick；tempo |
| C2 | 并置 = 同时 | S2 “Fundamentals” | 并排动作同时发生 | 同一 `@t:` block | 同 label 并行 | `IMPLEMENTED` | `test_multiple_parts_parallel` | 同一部位同 label 冲突 |
| C3 | 先后 | S2 “Fundamentals” | 前后动作按时间先后 | label 严格递增；区间可重叠 | 事件排序；同部位互斥 | `IMPLEMENTED` | `test_overlap_on_different_parts_is_allowed` | 不同 label 是否应强制等待前动作结束（本实现不强制） |
| C4 | rhythm / measure / music | S1 TOC; S6? | 节拍、小节、速度 | 无 | 不执行 | `UNSUPPORTED` | — | tick 与拍/秒；rubato |
| C5 | hold / pause / retention | S2 “Aerial Steps”; S5 | 保留重量/位置，直到取消 | `hold target, duration` | 显式保持；不等于“没写动作” | `PARTIAL` | `test_hold_retains_previous_value`, `test_hold_none_is_a_distinct_error` | 开放式 hold；body/space/spot hold |
| C6 | repeat / canon | S1 ch. “Repeat and Analogy Signs”; S5 | 重复、卡农、类比 | 无；`repeat`/`canon` 报错 | 不执行 | `UNSUPPORTED` | — | 计数、相位、群体 |
| C7 | inclusion / inclusion bow | S1 ch. “Parts of the Torso; Inclusions”; S5 | 某部位在一段时间内被纳入动作 | 无；`include` 报错 | 不执行 | `UNSUPPORTED` | — | 包含的起止时间与部位 |
| C8 | open-ended intervals | [F] | 图形可用符号长度/上下文；文本需有限区间 | 所有动作必须显式 duration | 无开放区间 | `PARTIAL` | `test_zero_duration` | 是否允许“直到下一次改变”的 HOLD |

### D. 支撑、重心、腾空

| ID | 语义类别 | 参考来源 | 资料中的含义 | LabanASM 表示 | 执行规则 | 状态 | 测试 | 未解决歧义 |
|---|---|---|---|---|---|---|---|---|
| D1 | support columns / weight bearing | S3 1959; S2 “Aerial Steps” | 左右支撑列；承重/离地 | 两个 support 槽；`body.airborne` 派生 | 接触/`NONE`；`air` 释放双支撑 | `PARTIAL` | `test_release_one_support` | 支撑列的图形位置/脚形 |
| D2 | support set / one-foot / two-foot | S3; [F] | 支撑集合可变化 | `support_set`；单脚释放/单脚落地 | `release` 单脚；`land support.L` | `PARTIAL` | `test_release_one_foot_then_air_then_land` | 支撑转移过程；重心在脚间移动 |
| D3 | jumps / airborne | S2 “Aerial Steps”; S3 | 双支撑空白 = 跳；可单脚起跳 | `air d` | 区间开始双支撑 `NONE`；保持到 land | `PARTIAL` | `test_air_and_recover_support` | 离地时刻；腾空高度/轨迹 |
| D4 | landing | S2; [F] | 落地建立支撑 | `land [support,] P.level, d` | 区间结束建立接触 | `PARTIAL` | `test_land_on_one_support` | 接触是在开始还是结束；缓冲 |
| D5 | weight transfer / steps | S1 ch. “Variations in Steps”; S2 | 重心从一个支撑转移到另一个 | 无 | 报 `E_UNSUPPORTED_SUPPORT_TRANSLATION` 或语法错 | `UNSUPPORTED` | `test_support_translation_is_unsupported` | step 的方向/距离/重心路径 |
| D6 | support level | S1 TOC; [F] | 支撑高度/身体 level | `P.low/mid/high`；双支撑 level 必须一致；错开但收敛的 transition 允许 | 末端改 level；不一致报错 | `PARTIAL` | `test_squat_and_arms_parallel_then_air_then_land`, `test_staggered_support_level_transitions_converge` | 单脚不同 level；膝/踝角度 |
| D7 | 支撑列空白的上下文 | S2; S5; S6 | 站立时空白=离地；坐卧/其他部位承重时不一定 | 不继承图形空白；必须 `air`/`release` | 文本无“空白列” | `PARTIAL` | `test_air_with_unknown_support_is_not_treated_as_none` | **关键开放问题**；见 §5.2 |
| D8 | equilibrium / loss of balance | S1 ch. “Equilibrium, Loss of Balance” | 平衡/失衡有专门语义 | 无 | 不执行 | `UNSUPPORTED` | — | 支撑多边形、重心投影、失衡 |
| D9 | support/COG timing | [F] | 重心与支撑的时间关系 | `body.center_of_gravity` 为 `UNSPECIFIED` | 不求解；不把 body level 当重心高度 | `UNSUPPORTED` | `test_squat...` | 重心转移的连续轨迹 |
| D10 | support on other body parts | S1 ch. “Supporting on Various Parts of the Body” | 跪/坐/卧等 | 无 | 报错 | `UNSUPPORTED` | — | 支撑集合、空白语义 |

### E. 身体动作、接触、关系、动态

| ID | 语义类别 | 参考来源 | 资料中的含义 | LabanASM 表示 | 执行规则 | 状态 | 测试 | 未解决歧义 |
|---|---|---|---|---|---|---|---|---|
| E1 | arm gesture | S1 ch. “Arm Gestures” | 手臂方向/level/路径 | `MOVE arm.*` | 到目标；path UNSPECIFIED | `PARTIAL` | `test_single_arm_transition` | 方向是目的地/运动；肘腕 |
| E2 | flexion / extension | S1 ch. “Space Measurement; Flexion, Extension”; “Specific Flexion…” | 屈/伸是独立动作语义 | 无；`flex`/`extend` 报错 | 不执行 | `UNSUPPORTED` | — | 角度、部位、与方向符号组合 |
| E3 | contraction / bending | S1 ch. “Specific Flexion… Contracting, Bending” | 收缩/弯曲 | 无；`contract`/`bend` 报错 | 不执行 | `UNSUPPORTED` | — | 与屈伸的区别 |
| E4 | rotation of limbs | S1 ch. “Turning (Rotation) of the Limbs” | 肢体绕自身轴旋转 | 无；`rotate`/`twist` 报错 | 不执行 | `UNSUPPORTED` | — | 旋转轴、度数、掌向 |
| E5 | rotation of torso/head | S1 ch. “Rotation of the Torso and Head” | 躯干/头旋转 | 无；`turn`/`twist` 报错 | 不执行 | `UNSUPPORTED` | — | 与 front/cross 的关系 |
| E6 | touch / slide | S1 ch. “Touch and Slide for the Legs” | 触碰/滑动是接触语义 | 无 | 不执行 | `UNSUPPORTED` | — | 接触点、滑动路径、重量 |
| E7 | contact | S1 ch. “Touch and Slide”; [F] | 身体部位与他人/物体/地面的接触 | 状态仅有 `contacts.status=UNSPECIFIED` | 不执行 | `UNSUPPORTED` | — | 接触对象、持续时间、压力 |
| E8 | relationship | S1 ch. “Relationship” | 部位之间/人与人之间的关系 | 状态仅有 `relations.status=UNSPECIFIED` | 不执行 | `UNSUPPORTED` | — | 关系类型、距离、保持/释放 |
| E9 | dynamics / Effort | S1 ch. “Types of Revolutions; Dynamics; Miscellaneous” | 动态质感/Effort | `dynamics.status=UNSPECIFIED`；`with` 修饰报错 | 不执行 | `UNSUPPORTED` | `test_unsupported_dynamics_modifier_is_explicit` | Effort 要素、时间/空间/重量/流动 |
| E10 | hands / fingers / palm facing | S1 ch. “Specific Parts of the Limbs; Movements of Hands”; S5 | 手部细节、掌向 | 子环节 `UNSPECIFIED`；写入报错 | 不执行 | `UNSUPPORTED` | `test_path_and_child_segments_are_not_inferred` | 掌向、手指、接触 |
| E11 | manner of performing gestures | S1 ch. “Specific Parts…” | 动作执行方式 | 无 | 不执行 | `UNSUPPORTED` | — | 质感、路径、速度曲线 |

### F. 记谱结构、认识论、版本

| ID | 语义类别 | 参考来源 | 资料中的含义 | LabanASM 表示 | 执行规则 | 状态 | 测试 | 未解决歧义 |
|---|---|---|---|---|---|---|---|---|
| F1 | initial state | S1; [F] | 谱面起始状态 | `init:`；未设 = `UNKNOWN` | 在 t=0 前建立 | `IMPLEMENTED` | `test_base_init_has_no_errors` | 图形起始位置/第一姿势 |
| F2 | state continuity | [F] | 状态在未被改变时保持 | 沉默保持；`from` 检查 | 同部位互斥；不连续报错 | `IMPLEMENTED` | `test_discontinuous_from_value` | 与 Laban 默认 hold 的关系 |
| F3 | HOLD | S2 “Aerial Steps”; S5; [F] | hold/retention 的概念 | `hold target, duration` | 要求已知值；保持；`NONE`/`UNKNOWN` 报错 | `PARTIAL`（仅显式、有限） | `test_hold_retains_previous_value` | body/space/spot hold；开放式 |
| F4 | NONE | [F] | 本项目定义：明确无支撑 | `NONE` 仅 support；`release`/`air` | 显式空集；不是未知 | `IMPLEMENTED`（域受限） | `test_none_is_explicit_absence_of_support` | Laban 没有单独“NONE”符号 |
| F5 | ANY | [F] | 本项目定义：有限选择域 | `ANY` 可作初始值；不能作 move 目标 | 有限枚举；动作 MUST/MAY/INDETERMINATE；不展开多世界 | `PARTIAL` | `test_any_and_unknown_are_not_the_same_value`, `test_support_any_hold_is_may_valid` | 与 motif/indeterminacy 的映射 |
| F6 | UNKNOWN | [F] | 信息缺失，不是自由 | 未设/显式 `UNKNOWN` | 不能用于 air/land/hold；转移可警告继续 | `IMPLEMENTED` | `test_unknown_slot_is_reported_and_not_defaulted` | “谱面未提供”与“机器不知”的区分 |
| F7 | UNSPECIFIED | [F] | 属性未被约束 | 只用于 path/dynamics/contacts/relations/child segments | 不能赋给身体槽；不生成默认 | `IMPLEMENTED` | `test_unspecified_is_derived_not_assigned` | 与 ANY/UNKNOWN 的边界 |
| F8 | 沉默 / gap | S2; S5; [F] | 图形空白有特殊语义 | 文本沉默 = 保持；不继承支撑列空白=跳 | 支撑必须显式 air/release | `PARTIAL` | `test_air_with_unknown_support_is_not_treated_as_none` | **关键开放问题**；LAB/KIN 默认 |
| F9 | 未设初始值 | [F] | 不假设中立姿势 | `UNKNOWN` + warning | 不能证明支撑/不能 hold | `IMPLEMENTED` | `test_unknown_slot_is_reported_and_not_defaulted` | 是否应从第一姿势推默认 |
| F10 | LAB/KIN 版本 | S5; S6 | 两套规则有差异 | 选 LAB；不混用 | 不支持 KIN 特定规则 | `PARTIAL`（声明层面） | — | 版本/标准化的最新状态 |
| F11 | motif / 不确定性 / 可选 | S1 ch. “Repeat and Analogy Signs”; S5 | Laban 体系有不同确定性层次 | ANY/UNKNOWN/UNSPECIFIED 三分 | 不声称等价于 motif | `PARTIAL` | `test_any_and_unknown_are_not_the_same_value` | 与 motif/optional 的正式映射 |
| F12 | pre-sign / caret / 列 | S5; S3 | 图形用预符号/插入符/列定位部位 | 显式 `arm.L` 等 target | 不需要 caret | `IMPLEMENTED`（文本层面） | — | 与图形列的一一对应 |
| F13 | graphical import/export | S1; 非目标 | 图形谱是原始媒介 | 无 | 不执行 | `OUT OF SCOPE` | — | 未来工作 |
| F14 | group / canon / formations | S1; S5 | 群体、卡农、队形 | 无 | 不执行 | `UNSUPPORTED` | — | 多主体状态与同步 |
| F15 | physical simulation | 非目标 | 动力学/肌肉/力矩 | 无 | 不执行 | `OUT OF SCOPE` | — | 未来可接物理引擎，但语义层不应依赖 |
| F16 | video / AI motion generation | 非目标 | 视觉识别/生成 | 无 | 不执行 | `OUT OF SCOPE` | — | — |
| F17 | 执行有效性 / 分支量词 | [F] | 项目元语义：程序“可执行”需要区分 must/may/indeterminate | `MUST_VALID` / `MAY_VALID` / `INDETERMINATE` / `INVALID`；动作 `MUST`/`MAY`/`INDETERMINATE` | 有限域判定；单项抽象执行 | `IMPLEMENTED` | `test_support_any_hold_is_may_valid`, `test_any_limb_move_is_must_without_from_and_may_with_from` | 未做多世界模型检查 |
| F18 | 状态提交 / 事务 | [F] | 失败事件不能把未验证效果留给调用方 | `final_state` = 最后有效；`partial_state`/`error_time`；action status `rolled_back` | 事件级事务 | `IMPLEMENTED`（单事件粒度） | `test_dynamic_support_level_conflict`, `test_release_last_support` | 无跨事件事务日志 |
| F19 | 参照系求值时机 | S2 “Systems of Reference”; [F] | 方向依赖参照系；room 坐标应在动作时解析 | IR body-relative；执行状态按当前 facing 解析 | 静态 facing 下当前等价 | `PARTIAL`（为转身预留） | `test_ir_is_immutable_and_body_relative`, `test_all_eight_facings_rotate_the_room_vector` | 转身/十字轴未实现 |

### G. Guest 2005 目录的章节级对照

下面按出版社目录逐章登记，防止“只挑了容易的类别”。存在章节 ≠ 已实现；状态以本轮代码为准。

| Guest 2005 章节 | 状态 | 本轮说明 |
|---|---|---|
| A Brief History of Dance Notation | `OUT OF SCOPE` | 历史背景，不执行 |
| Introduction to Labanotation | `OUT OF SCOPE` | 导论，不执行 |
| The Approach to Movement Notation | `OUT OF SCOPE` | 方法论背景 |
| Fundamentals of Labanotation | `PARTIAL` | 时间/并置/列的基本思想；其余图形规则未实现 |
| Variations in Steps | `UNSUPPORTED` | 步态/支撑转移未实现 |
| Positions of the Feet | `UNSUPPORTED` | 脚位几何未实现 |
| Aerial Steps (Springing) | `PARTIAL` | `air`/`land`；无跳跃高度/脚形 |
| Turns | `UNSUPPORTED` | 转身被拒绝 |
| Arm Gestures | `PARTIAL` | 整条手臂方向；无肘腕 |
| Leg Gestures | `UNSUPPORTED` | 腿 gesture 未实现 |
| Space Measurement; Flexion, Extension | `PARTIAL` | 方向/level 的部分；屈伸/测量未实现 |
| Floor Patterns, Paths | `UNSUPPORTED` | 路径永远 `UNSPECIFIED` |
| Touch and Slide for the Legs | `UNSUPPORTED` | 接触/滑动未实现 |
| Parts of the Limbs | `UNSUPPORTED` | 子环节只有 UNSPECIFIED 槽 |
| Parts of the Torso; Inclusions | `UNSUPPORTED` | 躯干/包含未实现 |
| Tilting (Inclining) | `UNSUPPORTED` | 倾斜未实现 |
| Turning (Rotation) of the Limbs | `UNSUPPORTED` | 肢体旋转未实现 |
| Rotation of the Torso and Head | `UNSUPPORTED` | 躯干/头旋转未实现 |
| Specific Flexion and Extension; Contracting, Bending | `UNSUPPORTED` | 屈伸/收缩/弯曲未实现 |
| Relationship | `UNSUPPORTED` | 关系只有 UNSPECIFIED 槽 |
| Repeat and Analogy Signs | `UNSUPPORTED` | 重复/类比未实现 |
| Scoring | `UNSUPPORTED` | 音乐/小节/总谱组织未实现 |
| Supporting on Various Parts of the Body | `UNSUPPORTED` | 坐/跪/卧支撑未实现 |
| Equilibrium, Loss of Balance | `UNSUPPORTED` | 平衡/失衡未实现 |
| Systems of Reference | `PARTIAL` | 静态 facing + room 映射；无十字轴/转身 |
| Variations in Positions, Paths, and Steps | `UNSUPPORTED` | pins/路径/步态变化未实现 |
| Specific Parts of the Limbs; Movements of Hands; Manner | `UNSUPPORTED` | 手部/执行方式未实现 |
| Types of Revolutions; Dynamics; Miscellaneous | `UNSUPPORTED` | 动力学/Effort 未实现 |
| A Alternate Versions | `RESEARCH` | 版本差异登记，不混用 |
| B Old Versions | `RESEARCH` | 旧版本规则未采用 |
| C Orthography and Autography | `OUT OF SCOPE` | 图形书写系统，非目标 |
| D Upper Body Movement | `UNSUPPORTED` | 上体运动未实现 |
| E Terminology | `OUT OF SCOPE` | 术语参考，不执行 |

---

## 4. 覆盖结论

### 4.1 已覆盖（在本轮定义域内）

- 两个手臂（整段）与两个支撑。
- 9 个水平格 × 3 个 level；26 个非零方向 + place。
- 静态 initial facing；身体坐标 → room 的离散旋转。
- 精确有理 duration；并行/先后；半开区间；同部位冲突检测。
- 支撑的接触/`NONE`/`ANY`/`UNKNOWN`；单脚释放；腾空；落地。
- HOLD / NONE / ANY / UNKNOWN / UNSPECIFIED 的机器区分；ANY 的 MUST/MAY/INDETERMINATE 量词。
- 事件级事务提交：失败事件回滚，`final_state` 为最后有效状态，`partial_state` 保留失败尝试。
- MotionIR 不可变；执行状态、runtime status 与 IR 分离。
- body level 与重心高度分开；重心高度保持 `UNSPECIFIED`。
- 显式 unsupported；显式不补路径/身体细节。
- MotionIR + 时间线 + 诊断 + JSON schema。

### 4.2 明确未覆盖（本轮）

- 前臂/手/肘/腕、躯干、头、腿/脚等身体细分。
- 转身、body cross、divided fronts、tilt。
- 步态、重心转移、支撑平移、支撑面/平衡。
- 屈伸、旋转、接触、滑动、关系、动力学。
- 路径形状、空间测量、pins、floor pattern。
- 节奏/音乐、重复/卡农、inclusion、群体。
- 图形谱导入/导出、物理仿真、视频/AI。

### 4.3 最关键的两个语义缺口

1. **支撑/重心/步态**：没有它，LabanASM 只能描述原地 level 变化和简单腾空，不能描述行走、转移、平衡。
2. **身体环节细分与带随**：没有它，手臂只是一个整段方向，无法表达肘/腕/手，也无法表达“上臂动、前臂保持世界方向”。

这两项应作为下一阶段的第一优先级；详见 `05_NEXT.md`。
