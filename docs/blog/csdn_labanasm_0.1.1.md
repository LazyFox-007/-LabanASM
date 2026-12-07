# LabanASM：用编译器和符号执行，把拉班舞谱变成可执行的人体动作语言

> 从 Labanotation 语义、MotionIR 到 MUST/MAY 符号执行的一次垂直切片实践  
> 项目：LabanASM 0.1.1 · MIT License · Python 3.11+ · 89 个测试

---

## 前言：舞谱是给人看的，不是给机器执行的

舞蹈和机器人动作之间，长期存在一个断层。

编导用自然语言说“右手向前抬到中间高度，同时下蹲，两拍后跳起”，人能理解；但机器人需要的是坐标系、末端位姿、关节角、时间戳和支撑接触。中间缺一层**显式、可解析、可检查的动作语义**。

Labanotation（拉班舞谱）提供了非常丰富的人体动作描述体系：身体部位、方向、高度、时间、支撑、重心、旋转、屈伸、接触、关系、动态质感……但它首先是**图形记谱系统**，不是机器语言。图形符号的空白、列位置、符号长度、上下文规则，都依赖读者的专业判断。

于是有了这个项目：

> **LabanASM**：一种以 Labanotation 语义为参照的文本化、显式、可解析、可符号执行的人体动作汇编语言。

它不是“把舞谱符号翻译成英文单词”，而是试图为人体动作建立机器可检查的状态与转移语义。

项目地址：

- GitHub：<https://github.com/LazyFox-007/-LabanASM>
- License：MIT

本文介绍 0.1.1 版本的设计、语法、抽象机、符号执行和真实测试结果，也明确说明它**还不是什么**。

---

## 一、这个项目想解决什么问题

一个动作描述，至少要回答这些问题：

1. **谁在动**：左臂、右臂、左支撑、右支撑；
2. **怎么动**：方向、level、目标状态；
3. **什么时候动**：开始时间、持续时间、并行还是先后；
4. **是否承重**：支撑在不在、是否腾空、何时落地；
5. **不知道的部分怎么表示**：没写、不能确定、允许自由选择、明确不存在；
6. **错了怎么发现**：时间冲突、状态不连续、支撑冲突、未实现语义。

很多“动作语言”会把这些压成几个 float 或 null，短期能跑，长期会丢失语义。LabanASM 的第一原则是：**不把不同的“不知道”混成一个 null。**

---

## 二、它不是什么

先划清边界，避免过度宣传：

- 不是完整 Labanotation 实现；
- 不是图形舞谱转换器，不能从图形谱反汇编，也不生成图形谱；
- 不是物理仿真，不计算关节力矩、肌肉、碰撞、重心轨迹；
- 不是机器人控制器，目前不能直接驱动机器人；
- 不是 AI 动作生成模型；
- 0.1.1 只覆盖一个很小的垂直切片：两条手臂、两个支撑、9 个水平方向 × 3 个 level、静态 facing、简单腾空/落地。

它当前更像：

> **人体动作的高层语义层 + 编译器前端 + 符号验证器。**

---

## 三、整体架构

```text
LabanASM 源文件
    │
    ▼
词法 / 语法分析  →  AST
    │
    ▼
类型、时间、状态形状检查
    │
    ▼
MotionIR（不可变编译产物）
    │
    ▼
符号抽象机（事件排序 / 前置条件 / 状态效果 / 事务提交）
    │
    ├─ 人类可读语义时间线
    └─ JSON ExecutionTrace + 诊断
```

实现使用 **Python 3.11 + 标准库**，没有第三方依赖。

为什么先用 Python？

- 这一轮的核心是语义、编译器前端和符号执行，不是性能；
- 零依赖便于复现和写测试；
- 解析器、AST、IR、诊断都能快速迭代；
- Python 是**实现语言**，不是 LabanASM 的目标语言。未来实时运行时可以换 C++/Rust。

---

## 四、语言长什么样

一个完整例子：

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

语义：

- `init:` 在 t=0 之前建立初始状态；
- 同一时间标签下的指令并行；
- `move` 在 duration 结束时到达目标；
- `air` 在区间开始时释放双支撑；
- `land` 在区间结束时建立支撑；
- 未显式指定的路径、动力学、子环节保持 `UNSPECIFIED`。

### 方向与 level

- 水平方向：`F/B/L/R` + 四个斜方向 `FL/FR/BL/BR`；
- 垂直/位置：`P.low`、`P.high`；
- 三个 level：`low`、`mid`、`high`；
- 27 个方向格，其中 26 个是非零方向，`P.mid` 表示 place；
- `P.mid` 对肢体没有方向，因此 `move arm.L, P.mid` 会明确报错，而不是硬塞一个姿态。

### 支撑

```laba
set support.L, P.mid
set support.R, P.mid
```

表示两个支撑都在自己的 place 上承重，身体处于 middle level。

当前只支持 `P.level`，不支持 `step`/`travel`/重心转移。支撑平移会明确报：

```text
E_UNSUPPORTED_SUPPORT_TRANSLATION
```

### 静默、HOLD、NONE

- `init` 之后，未写动作的槽位保持上一状态；
- `hold` 是显式保持；
- `release` 是单脚释放；
- `air` 是双支撑释放；
- `land` 是恢复支撑。

文本语言没有图形谱的“空白支撑列”，所以不会把“没写”自动解释成“跳”；必须显式写 `air` 或 `release`。

---

## 五、五个不能混淆的概念

这是整个项目最核心的设计。

| 概念 | 类型 | 含义 | 例子 |
|---|---|---|---|
| `HOLD` | 操作符 | 显式保持当前值 | `hold arm.L, 2` |
| `NONE` | 支撑值 | 明确没有支撑 | `release support.L` |
| `ANY` | 有限选择域 | 执行者可以自由选择 | `set arm.L, ANY` |
| `UNKNOWN` | 值 | 信息缺失 | 未在 init 设置 |
| `UNSPECIFIED` | 属性状态 | 某属性未被约束 | 每个 move 的 path |

如果用 null 表示，它们会全部塌缩成同一个东西；但它们的机器行为完全不同：

- `hold NONE` 不合法；
- `hold UNKNOWN` 不合法；
- `hold ANY` 可以保留 ANY，但支撑 ANY 的域包含 NONE，所以只能是 `MAY`；
- `UNSPECIFIED` 不是身体槽的值，不能显式赋值；
- 路径没有约束时是 `UNSPECIFIED`，不会被自动补成直线。

---

## 六、ANY 的 MUST / MAY / INDETERMINATE

0.1.1 花最大力气修的地方，是 `ANY` 的量词语义。

手臂 `ANY` 的域是 26 个方向格；支撑 `ANY` 的域是：

```text
{ low contact, mid contact, high contact, NONE }
```

对每个动作，机器计算三种有效性：

| 结果 | 含义 |
|---|---|
| `MUST` | 所有允许选择都满足前置条件 |
| `MAY` | 至少一种选择满足，但不是所有 |
| `INDETERMINATE` | 涉及 `UNKNOWN`，无法枚举 |

例如：

```laba
set support.L, ANY
set support.R, P.mid
hold support.L, 2
```

支撑 ANY 的可能值包括 `NONE`，而 `HOLD NONE` 非法。因此它不是无条件 OK，而是：

```text
OK (MAY_VALID)
warning[W_MAY_VALID] ... support.L is ANY and the ANY domain includes NONE, which cannot be held
```

再比如：

```laba
set support.L, ANY
set support.R, NONE
air 1
```

4 个组合里有 3 个有支撑，所以 `air` 是 `MAY`；如果 `support.L = ANY`、`support.R = P.mid`，所有组合都有右支撑，所以是 `MUST`。

这不是多世界模型检查。它只是**有限域量词判定 + 单个允许选择的抽象执行**；`MAY` 不声称所有表演者选择都合法。

---

## 七、符号抽象机怎么执行

### 7.1 时间

- 精确有理数 tick；
- 区间半开 `[start, end)`；
- 同一时刻先应用 end，再应用 start；
- 同一部位的动作区间不能重叠；
- 不同部位可以重叠。

### 7.2 效果边界

| 指令 | 效果 |
|---|---|
| `MOVE` | end 时到达目标 |
| `HOLD` | 区间内保持 |
| `AIR` | start 时双支撑变 NONE |
| `RELEASE` | start 时单支撑变 NONE |
| `LAND` | end 时建立支撑 |

`LAND` 在区间内仍未接触，t=end 才建立支撑。这是本项目的明确约定，不是唯一可能的 Laban 时间边界。

### 7.3 事件级事务

0.1.1 之前，失败事件的效果会留在 `final_state` 里。现在改为：

1. 计算本时刻全部效果；
2. 检查组合状态和不变量；
3. 通过才提交；
4. 失败则回滚到事件前状态。

失败时：

- `final_state` = 最后有效状态；
- `partial_state` = 失败尝试的状态；
- `error_time` = 失败时刻；
- 动作状态区分 `scheduled / active / completed / failed / rolled_back`。

### 7.4 IR 与执行分离

MotionIR 在符号执行之前构建，是不可变编译产物：

- 不含 `status` / `failure_code`；
- 只存 body-relative 方向；
- room vector 由执行状态按当前 facing 解析；
- 运行失败不会把 IR 改成 invalid。

执行结果单独放在 ExecutionTrace 中，包含 guarantee、action_states、partial_state、timeline 和 diagnostics。

---

## 八、实际运行结果

测试：

```powershell
python -m unittest discover -s tests -t . -v
```

实际结果：

```text
Ran 89 tests in 0.680s

OK
```

89 个测试，0 failure / 0 error / 0 skip。

主示例：

```powershell
python -m labanasm run examples/vertical_slice.laba
```

输出节选：

```text
LabanASM symbolic execution
source: examples/vertical_slice.laba
status: OK (MUST_VALID)
duration: 4 ticks

Initial state @0
  arm.L = P.low [body=(0,0,-1) room=(0,0,-1)]
  support.L = P.mid (contact)
  support.R = P.mid (contact)
  body: airborne=False level=mid

[0, 2)
  body: airborne=False level=TRANSITION
  transition: arm.L P.low -> F.mid (path=UNSPECIFIED)
  transition: support.L P.mid -> P.low (path=NOT_APPLICABLE)

[2, 3)
  support.L = NONE
  support.R = NONE
  body: airborne=True

Final state @4
  support.L = P.low (contact)
  support.R = P.low (contact)
  body: airborne=False level=low
  unconstrained child segments: forearm.L, hand.L, forearm.R, hand.R (UNSPECIFIED)
```

注意几个细节：

- 重心高度是 `UNSPECIFIED`，没有从 support level 偷偷派生；
- 每个 move 的 path 是 `UNSPECIFIED`，没有伪造直线或 waypoints；
- 前臂/手始终是 `UNSPECIFIED`，上臂动作不会自动生成肘腕角度。

反例：

```text
error[E_PART_OVERLAP] examples/invalid_overlap.laba:15:5-25:
arm.L has overlapping actions: [0, 2) and [1, 2)
```

未支持语义：

```text
error[E_UNSUPPORTED_SEMANTICS] ...:
LabanASM 0.1.1 does not implement body rotation / facing change (statement 'turn')
```

---

## 九、语义基准与诚实边界

这个项目没有假装“完整实现 Labanotation”。

语义基准选择：

- Ann Hutchinson Guest, *Labanotation: The System of Analyzing and Recording Movement*, 4th ed., Routledge, 2005；
- 以 ICKL 公开会议记录作为标准化参照；
- 明确选择 LAB 传统，不混用 KIN；
- 规则标记为 `[S]`（资料明确）、`[F]`（本项目形式化）、`[U]`（未解决）。

资料限制：

- Guest 全书正文在付费墙后，本轮没有取得全文；
- 可核验的是出版社目录/章节摘要、ICKL 会议记录、CNEM 技术报告和同行评议二手研究；
- 不编造章节页码，不把未读到的规则冒充官方规则。

这也是为什么项目里会有 `[F]` 标记：`P.low/P.high` 对肢体的解释、终点语义、air/land 的时间边界，都是 LabanASM 的形式化选择，不是“Laban 官方规定”。

---

## 十、它和 LLM、机器人有什么关系

这是很多人最关心的问题。

### 10.1 对 LLM

LabanASM 是代码化、可解析、带诊断的，适合做 LLM 的中间层：

```text
自然语言
  ↓
LLM 生成 LabanASM
  ↓
解析 / 静态检查 / 符号执行
  ↓
错误反馈给 LLM 修
  ↓
MotionIR
```

`ANY` / `UNKNOWN` / `UNSPECIFIED` 可以让 LLM 的“猜”和“省略”显式化，而不是伪装成确定动作。

但现在还缺：

- 对象与世界引用；
- 任务成功条件；
- 度量空间；
- 感知反馈；
- 全身和接触语义；
- 多世界分支执行。

所以它更适合“动作代码生成 + 验证”的研究原型，不是通用 LLM-to-Robot 桥。

### 10.2 对机器人

架构上可以接：

```text
LabanASM → MotionIR → 机器人 profile / IK / 规划 → 轨迹控制器 → 硬件
```

但当前版本不能直接驱动机器人，因为缺少：

- 米/弧度/末端位姿；
- 关节链、IK、碰撞；
- 实时运行时；
- 安全监控；
- 步态和重心转移。

比较适合先做：**固定机械臂的上半身动作编排 + 符号检查 + 仿真**。  
不建议直接让 LLM 生成的动作绕过验证层上真机。

---

## 十一、当前覆盖与未实现

### 已实现

- 初始状态、状态连续性；
- 左右手臂、左右支撑；
- 9 个水平方向 × 3 level；
- 静态 facing / room 映射；
- 时间区间、并行、先后；
- 支撑释放、腾空、落地；
- HOLD / NONE / ANY / UNKNOWN / UNSPECIFIED；
- MotionIR、符号执行、时间线、诊断；
- MUST / MAY / INDETERMINATE；
- 事件级事务回滚；
- 89 个自动化测试。

### 未实现

- 前臂、手、肘、腕；
- 躯干、头、腿、脚；
- 转身、body cross、divided fronts；
- 步态、重心转移、支撑几何；
- 屈伸、旋转、倾斜；
- 路径形状、空间测量；
- 接触、身体关系；
- 动力学 / Effort；
- 重复、卡农、群体；
- 图形舞谱导入/导出；
- 物理仿真；
- 机器人硬件后端。

---

## 十二、怎么运行

要求 Python 3.11+，无第三方依赖。

```powershell
git clone https://github.com/LazyFox-007/-LabanASM.git
cd ./-LabanASM

python -m unittest discover -s tests -t . -v
python -m labanasm run examples/vertical_slice.laba
python -m labanasm check examples/may_valid.laba
python -m labanasm ir examples/vertical_slice.laba
```

项目结构：

```text
labanasm/       编译器前端、AST、IR、抽象机、CLI
tests/          89 个正例/反例/回归/模糊/schema 测试
examples/       LabanASM 示例
docs/           语义基准、覆盖表、机器定义、语法、测试结果
```

---

## 总结

LabanASM 0.1.1 还不是“完整拉班舞谱编译器”，更不是“机器人控制语言”。

它目前真正做成的是：

> 一个以 Labanotation 为语义参照的、文本化、可解析、可符号执行的人体动作语言垂直切片。

它把动作拆成：

- 对象、时间、前置条件、状态效果；
- 支撑、腾空、落地；
- HOLD / NONE / ANY / UNKNOWN / UNSPECIFIED；
- MUST / MAY / INDETERMINATE；
- 不可变 MotionIR 与可回滚的执行 trace。

下一步不是马上堆功能，而是先选一个方向：

1. **身体环节**：前臂/手/肘/腕与带随；
2. **支撑几何**：步态、重心转移、支撑点。

无论选哪个，都应该先补原典语义，再写代码，再写测试。

项目地址：<https://github.com/LazyFox-007/-LabanASM>  
License：MIT  
如果这个项目对你有启发，欢迎 Star 或提 Issue。

---

### 发布信息建议

**标题：** LabanASM：用编译器和符号执行，把拉班舞谱变成可执行的人体动作语言

**摘要：** 一个以 Labanotation 为语义参照的文本化动作语言，包含编译器前端、MotionIR、符号抽象机与 89 个测试。本文介绍其设计、语法、ANY 量词、事务回滚和真实运行结果，并明确它还不是完整 Labanotation，也不是机器人控制器。

**标签：** `编译原理` `DSL` `Labanotation` `符号执行` `机器人` `Python` `动作捕捉`

**原创类型：** 原创

**封面建议：** 左侧 Labanotation 风格的方向符号/时间线，右侧 MotionIR/JSON 与“MUST_VALID”状态，中间用箭头连接。
