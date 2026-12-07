# 05 · 已知歧义、未支持语义与下一阶段建议（0.1.1 后）

> 本轮在“可运行垂直切片 + 0.1.1 语义加固”处停止。以下不是承诺清单，而是审查后的扩展路线。  
> 任何扩展都必须先补资料、再补语义、再写测试；不能为了动画或演示跳过符号语义验证。

---

## 0. 0.1.1 已完成的审查修复

| 审查点 | 处理 |
|---|---|
| ANY 量词语义不闭环 | 有限域 MUST/MAY/INDETERMINATE；支撑 ANY 域含 NONE，HOLD 为 MAY；不再是无条件 OK |
| 重心高度被错误派生 | `center_of_gravity.height` 改为 `UNSPECIFIED`，与 `body.level` 分离 |
| 失败后 final_state 含未验证效果 | 事件级事务；`final_state` 为最后有效状态，`partial_state`/`error_time` 单独保存 |
| MotionIR 与执行结果耦合 | IR 在 execute 前构建；Action 不可变，无 runtime status；ExecutionTrace 单独 |
| room vector 绑定初始 facing | IR 只存 body-relative；执行状态按当时 facing 解析 |
| 错误名像“语义冲突” | 改为 `E_UNSUPPORTED_ASYMMETRIC_SUPPORT`，明确是当前限制 |
| 缺少回归/模糊测试 | 新增 ANY、事务、facing、同刻事件、schema、500 例随机输入测试 |

---

## 1. 本轮明确保留的歧义（按风险排序）

| 优先级 | 歧义 | 当前选择 | 影响 |
|---|---|---|---|
| P0 | 方向符号是“目的地”还是“运动方向”；支撑与手势是否不同 | 统一终点语义（F2） | 支撑步态、gesture、路径 |
| P0 | 支撑列空白的上下文：站立/坐卧/其他部位承重 | 文本语言不继承空白；显式 `air`/`release` | 地面动作、支撑集合 |
| P0 | LAB vs KIN 默认 hold：body hold / space hold | 选 LAB；沉默=保持 | 躯干/手臂带随、转身 |
| P1 | 支撑 release/contact 的时间边界 | air 开始释放；land 结束接触 | 跳跃、落地、重心时间线 |
| P1 | “place” 与重心/支撑点的几何关系 | 不建坐标；`P` = 自身 place | 步长、平衡、支撑面 |
| P1 | 未指定路径的含义 | `UNSPECIFIED`，不补直线 | 空间意图、路径符号 |
| P1 | 身体环节的带随规则 | 子环节永远 `UNSPECIFIED` | 肘/腕/手、接触 |
| P2 | high/mid/low 的角度/中间方向 | 3×3×3 定性格 | 动画/机器人量化 |
| P2 | ANY 是否应展开为多世界 | 有限域 MUST/MAY/INDETERMINATE，单项抽象执行 | 符号执行的完备性 |
| P2 | 2005 之后 ICKL 规则变化 | 以 2005 为基准 | “最新”声明 |
| P3 | 图形 pre-sign/caret 与文本 target 的一一对应 | 显式 target | 图形互操作 |

这些问题的详细来源与选择见 `00_SEMANTIC_BASELINE.md` §5。

---

## 2. 下一阶段建议（按依赖顺序）

### 阶段 2A：身体环节与父子链（最高优先）

**为什么先做：**

- 没有前臂/手/肘/腕，手臂语义仍然是“整段方向”，无法覆盖 Guest 的 “Parts of the Limbs”。
- 这是后续接触、手部动作、身体关系的前置。

**需要研究：**

- Guest 2005, “Parts of the Limbs”, “Specific Parts of the Limbs; Movements of Hands”。
- LAB 的 “carrying along the arms” 与 KIN 差异（CNEM）。
- 关节符号与“近端环节”的对应；肩/髋例外。
- 方向符号作用于关节还是段；肘/腕的屈伸如何与方向符号组合。

**建议实现：**

- 状态：`upper_arm.L`, `forearm.L`, `hand.L`（以及右侧）。
- 父子关系：`upper_arm -> forearm -> hand`。
- 三种模式必须显式区分：
  1. `CARRY`：子环节随父环节刚性带随（具体几何仍不模拟）。
  2. `WORLD_HOLD`：子环节保持世界方向（space hold）。
  3. `INDEPENDENT`：子环节独立指定。
- 不允许默认选择其中一种；未指定 → `UNSPECIFIED` 或显式错误。
- 测试：
  - 上臂动、前臂 CARRY vs WORLD_HOLD 的状态差异。
  - 手/腕独立动作。
  - 子环节未指定时不被自动补角度。
  - 与支撑/接触的冲突。

**风险：** 这会引入父子状态传播，必须避免“看起来合理”的默认几何。

---

### 阶段 2B：支撑几何、步态、重心转移

**为什么：**

- 当前支撑只能改 level，不能走、不能转移重心；这限制了“支撑/重心”语义的真实覆盖。

**需要研究：**

- Guest 2005, “Variations in Steps”, “Positions of the Feet”, “Supporting on Various Parts of the Body”, “Equilibrium, Loss of Balance”。
- ICKL 1959 关于支撑列空白/pause sign 的讨论。
- Knust/KIN 的 place = 重心正下方（KIN 资料，不能直接当 LAB 规则）。
- 支撑点、脚形、步长、方向、重心投影、支撑多边形。

**建议实现：**

- 支撑槽增加：`place`（抽象坐标/相对位置）、`contact_shape`、`weight_fraction`（若资料支持）。
- 新动作：
  - `step support.L, <direction/place>, duration`（转移重心/落脚）
  - `transfer weight, from support.L, to support.R, duration`
  - `shift center, <direction>, duration`（若资料支持）
- 支撑集合可包含脚以外部位（膝、坐骨、手等），但必须先解决上下文空白规则。
- 测试：
  - 单脚支撑 → 另一脚落地 → 重心转移。
  - 走两步的支撑集合与重心时间线。
  - 支撑面/重心投影的一致性检查（符号层面，不做物理）。
  - 坐/卧支撑的空白语义。

**风险：** 一旦引入几何，必须明确“符号几何”与“物理真实”的边界；不能悄悄开始做物理仿真。

---

### 阶段 2C：参照系与转身

**为什么：**

- 当前 facing 静态；任何 `turn` 都被拒绝。方向语义依赖参照系，必须补齐。

**需要研究：**

- Guest 2005, “Turns”, “Systems of Reference”。
- LAB 的 standard/body/constant cross of axes；CNEM 的 KIN 差异。
- front signs、divided fronts、addressing。
- 转身时方向符号的参照系切换；支撑/重心的关系。

**建议实现：**

- `turn <direction>, <degrees/qualitative>, duration`；但度数与方向必须先有资料依据。
- `facing` 变为时间函数；方向解析使用动作开始时的参照系。
- 支持 `standard` / `body` / `constant` 三种 frame，并要求显式选择；不默认。
- 测试：
  - 转身 90° 后同一 `F.mid` 的 room 向量变化。
  - 转身期间方向符号的参照系。
  - body cross 与 standard cross 的差异。
  - 与支撑的冲突。

**风险：** 这是语义正确性高风险区；没有 page-level 规则不要做“角度插值”。

---

### 阶段 2D：屈伸、旋转、倾斜

**为什么：**

- 当前只有方向/level；关节角度、肢体旋转、躯干倾斜都没有。

**需要研究：**

- Guest 2005, “Space Measurement; Flexion, Extension”, “Specific Flexion and Extension; Contracting, Bending”, “Turning (Rotation) of the Limbs”, “Rotation of the Torso and Head”, “Tilting (Inclining)”。
- 方向符号与屈伸符号的组合；角度是定性还是定量；pins 的作用。

**建议实现：**

- 定性角度：`straight`, `slight`, `moderate`, `great`（仅当资料支持这些词/层级）。
- 旋转：轴 + 方向 + 度数/定性量。
- 倾斜：部位 + 方向 + level。
- 测试：
  - 屈/伸与方向目标的组合。
  - 肢体旋转的轴/度数。
  - 躯干倾斜时子环节的参照系。
  - 未指定角度保持 `UNSPECIFIED`。

**风险：** 不要用动画插值代替符号规则；不要把“屈伸”简化成改变一个方向向量。

---

### 阶段 2E：路径、空间测量、接触、关系

**为什么：**

- 当前 path 永远是 `UNSPECIFIED`；接触/关系状态是空槽。

**需要研究：**

- Guest 2005, “Floor Patterns, Paths”, “Space Measurement; Flexion, Extension”, “Touch and Slide for the Legs”, “Relationship”, “Variations in Positions, Paths, and Steps”。
- 路径符号（直线、弧线、圆形）、方向与路径的关系、距离/测量。
- 接触对象、接触点、滑动、保持/释放；人与人/物之间的关系。

**建议实现：**

- `path` 属性：`DIRECT` / `ARC` / `CIRCLE` / `UNSPECIFIED`，但必须有资料依据，不能默认 `DIRECT`。
- `contact <part>, <target>, duration`；`release_contact`。
- `relate <partA>, <partB>, <relation>, duration`。
- 测试：
  - 未指定路径时没有 waypoints。
  - 指定弧线路径时只记录约束，不生成几何。
  - 接触的建立/保持/释放。
  - 关系在移动中的保持/取消。

**风险：** 路径/接触很容易滑向物理仿真；保持“符号约束”边界。

---

### 阶段 2F：动力学 / Effort

**为什么：**

- 当前 dynamics 只有 `UNSPECIFIED`；Laban 的质感语义完全未覆盖。

**需要研究：**

- Guest 2005, “Types of Revolutions; Dynamics; Miscellaneous”。
- Laban Movement Analysis / Effort 的 Weight/Space/Time/Flow；与 Labanotation 的关系。
- 是否属于 Labanotation 核心，还是独立层；不能把 LMA 直接当 Labanotation。

**建议实现：**

- 独立的 `dynamics` 层，不改变身体几何状态。
- 修饰动作区间：`with <effort combination>`。
- 测试：
  - dynamics 不影响位置状态。
  - 未指定 dynamics 保持 `UNSPECIFIED`。
  - 不支持时显式报错。

**风险：** LMA 与 Labanotation 不是同一体系；必须明确引用来源。

---

### 阶段 2G：重复、卡农、群体、图形互操作

这些依赖多主体状态、时间对齐、图形语法，建议后置：

- `repeat` / `canon` / `group`：多主体、相位、同步。
- 图形 Labanotation 导入/导出：非目标，但未来可做。
- 物理仿真/动画：非目标；语义层不应依赖。

---

## 3. 下一轮建议的验收标准

在进入下一轮前，建议先审查本轮：

1. 五个认识论概念是否定义正确。
2. F2/F4/F5/F8/F9 是否可接受。
3. 时间线/IR 是否足以支持下一阶段。
4. 覆盖表是否遗漏了你认为关键的 Laban 类别。
5. 是否同意“先语义、后图形/动画”的路线。

下一轮开始时，建议只选 **2A 身体环节** 或 **2B 支撑/重心** 其中之一，不要同时展开；否则很容易再次变成“大设计、浅实现”。

---

## 4. 本轮停止点

本轮已完成：

- 语义基准与来源说明。
- 抽象机状态与指令语义。
- 文本语法与实现。
- MotionIR 与符号执行。
- 正例/反例测试。
- 覆盖表与已知歧义。
- 0.1.1：ANY 量词、事务回滚、IR/执行分离、重心高度回退、参照系求值时机、回归/模糊/schema 测试。

本轮**不**继续扩展，等待审查。
