# 03 · LabanASM 0.1.1 文本语法

> 设计目标：文本显式、易解析、可检查；不为“好看”牺牲语义。  
> 语法是 LabanASM 自己的语言，不是 Labanotation 图形的逐符号转写，也不是 YAML。

---

## 1. 一个完整例子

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

运行：

```powershell
python -m labanasm run examples/vertical_slice.laba
```

---

## 2. 词法

### 2.1 行、缩进、注释

- 源文件是 UTF-8 文本。
- 一行一条语句；没有分号分隔。
- `#` 到行尾是注释。
- 空行和纯注释行被忽略。
- 顶层 block header 必须从第 1 列开始。
- block 内的语句必须比 header 缩进更深；缩进使用空格。缩进深度不构成嵌套语义，只表示“属于这个 block”。
- 制表符出现在行首缩进 → `E_LEX_TAB`。

### 2.2 token

| token | 形式 | 例子 |
|---|---|---|
| `IDENT` | `[A-Za-z_][A-Za-z0-9_]*` | `move`, `arm`, `L`, `P`, `ANY` |
| `NUMBER` | `\d+(\.\d+)?` | `0`, `2`, `1.5` |
| `COMMA` | `,` | |
| `DOT` | `.` | `arm.L`, `F.mid` |
| `COLON` | `:` | |
| `AT` | `@` | |
| `EQUAL` | `=` | 仅用于识别 `path=...` 这类未支持修饰，不会执行 |

- 关键字区分大小写：命令小写，方向/level/特殊值按表中大小写。
- 数字没有负号；duration 必须 > 0。
- 没有字符串字面量。

---

## 3. 语法（EBNF）

```ebnf
program      ::= init_block timed_block*
               | timed_block+ ;

init_block   ::= "init" ":" NEWLINE { indented_statement } ;
timed_block  ::= "@" NUMBER ":" NEWLINE { indented_statement } ;

indented_statement ::= INDENT statement NEWLINE ;

statement    ::= set_stmt | move_stmt | hold_stmt
               | air_stmt | land_stmt | release_stmt ;

set_stmt     ::= "set" target "," value ;
move_stmt    ::= "move" target "," destination "," duration
                 [ "from" value ] ;
hold_stmt    ::= "hold" target "," duration ;
air_stmt     ::= "air" duration ;
land_stmt    ::= "land" ( support "," destination
                        | "both" "," destination
                        | destination )
                 "," duration ;
release_stmt ::= "release" support ;

target       ::= limb | support | "facing" ;
limb         ::= "arm" "." side ;
support      ::= "support" "." side ;
side         ::= "L" | "R" ;

destination  ::= direction "." level ;
value        ::= destination | "P" "." level | special | facing_dir ;
special      ::= "HOLD" | "NONE" | "ANY" | "UNKNOWN" | "UNSPECIFIED" ;
facing_dir   ::= "F" | "B" | "L" | "R" | "FL" | "FR" | "BL" | "BR" ;
direction    ::= "P" | facing_dir ;
level        ::= "low" | "mid" | "high" ;
duration     ::= NUMBER ;        (* > 0 *)
```

### 3.1 `land` 的三种形式

```laba
land P.low, 1                  # 双支撑；语法糖 = both
land both, P.low, 1            # 显式双支撑
land support.L, P.low, 1       # 只有左脚
```

- `land P.low, 1` 和 `land both, P.low, 1` 等价。
- `land support.L, ...` 只恢复左脚；右脚保持 `NONE`，因此最终是单脚支撑。
- `land support.R, ...` 对称。

### 3.2 target 的合法集合

| target | 当前状态 | 说明 |
|---|---|---|
| `arm.L`, `arm.R` | 支持 | 整条手臂；不含前臂/手 |
| `support.L`, `support.R` | 支持 | 支撑槽 |
| `facing` | 仅 `set`，仅 `init` | 朝向；不是身体部位 |
| `forearm.L`, `hand.L`, `leg.L`, `torso`, `head` 等 | 显式 unsupported | 报 `E_UNSUPPORTED_BODY_PART` |

### 3.3 value 的合法集合

| 形式 | 用于 | 含义 |
|---|---|---|
| `F.mid`, `FL.low`, `P.high` | arm destination / init | 方向 + level |
| `P.low`, `P.mid`, `P.high` | support | 支撑在自己的 place，身体处于该 level |
| `HOLD` | 只用于 `hold` 语句（不是值） | 保持当前值 |
| `NONE` | 只用于 support | 明确无支撑 |
| `ANY` | 只用于 init 值 | 有限选择域（手臂 26 / 支撑 4）；执行者自由选择 |
| `UNKNOWN` | 只用于 init 值 | 信息缺失 |
| `UNSPECIFIED` | 不作为可赋值 value | 属性状态；显式赋值报错 |
| `F`（裸方向） | 仅 `set facing, F` | 朝向 |

- `P.mid` 对 arm 是 `E_AMBIGUOUS_PLACE`。
- 水平方向（`F/B/L/R/FL/FR/BL/BR`）需要 `facing`；`P.low/P.high` 不需要。
- `F.mid` 和 `F` 不同：前者是手臂目标，后者是 facing。

---

## 4. 时间与 block 语义

### 4.1 block

```laba
init:
    set arm.L, P.low
    set arm.R, P.low

@0:
    move arm.L, F.mid, 2

@2:
    hold arm.R, 1
```

- `init:` 在 t=0 之前执行；只允许 `set`。
- `@0:`、`@2:` 是 timed block。
- 同一 block 内的语句在 block 的 `time` 同时开始。
- block 的 `time` 必须严格递增。
- 不同 block 的动作可以重叠；例如 `@0 move arm.L ... 3` 和 `@1 move arm.R ... 2` 是不同部位的并行。
- 同一部位的重叠动作 → `E_PART_OVERLAP`。

### 4.2 效果时刻

| 语句 | 区间 | 何时生效 |
|---|---|---|
| `move` | `[t, t+d)` | `t+d` 时到达目标 |
| `hold` | `[t, t+d)` | 区间内保持；不改变值 |
| `air` | `[t, t+d)` | `t` 时双支撑变为 `NONE` |
| `release` | `{t}` | `t` 时该支撑变为 `NONE` |
| `land` | `[t, t+d)` | `t+d` 时指定支撑变为 contact |
| `set` | init | t=0 前建立初值 |

### 4.3 状态连续性

- `init` 之后，未被指令触及的槽位保持上一状态。
- `hold` 是显式断言；它要求上一值已知。
- 不允许在 timed block 用 `set` 瞬时改值；要改值必须用 `move`/`hold`/`air`/`land`/`release`。
- `move ... from <value>` 是本项目扩展：声明“动作开始时应该是这个值”，用于检查不连续。

```laba
@0:
    move arm.L, F.mid, 2 from B.high
```

如果 arm.L 在 t=0 是 `P.low`，报：

```
E_DISCONTINUITY arm.L is P.low at 0, but the move declares from B.high
```

---

## 5. 命令参考

### 5.1 `set`

```laba
set support.L, P.mid
set arm.L, P.low
set arm.R, ANY
set facing, F
```

- 仅 `init`。
- 同一 target 不能重复赋值。
- support 初值：`P.low/P.mid/P.high`、`NONE`、`ANY`、`UNKNOWN`。
- arm 初值：方向 + level、`ANY`、`UNKNOWN`。
- `facing`：`F/B/L/R/FL/FR/BL/BR`；本轮不能 `ANY`/`P`。

### 5.2 `move`

```laba
move arm.L, F.mid, 2
move arm.R, B.high, 1.5 from P.low
move support.L, P.low, 2
```

- `move` 的目标必须是 concrete direction/level（不能 `ANY`/`UNKNOWN`/`HOLD`/`NONE`）。
- 支撑的 move 只允许 `P.level`；`F.low` 等显式报 `E_UNSUPPORTED_SUPPORT_TRANSLATION`。
- 手臂的目标不能是 `P.mid`。
- `from` 可选；不是 Laban 符号，是本项目的连续性断言。

### 5.3 `hold`

```laba
hold arm.L, 2
hold support.L, 1
```

- 必须给 duration。
- 不能 hold `NONE` 或 `UNKNOWN`。
- 可以 hold `ANY`，但保留 `ANY`，并 warning；手臂 ANY 是 MUST，支撑 ANY（域含 NONE）是 MAY。

### 5.4 `air`

```laba
air 1
```

- 双支撑释放。
- 前置：任一支撑为 `UNKNOWN` 则失败；`ANY` 按有限域枚举，全部有支撑→MUST，部分→MAY；双 NONE→已腾空。
- 结束后仍无支撑；必须 `land` 才能恢复。

### 5.5 `land`

```laba
land P.low, 1
land both, P.mid, 1
land support.L, P.mid, 1
```

- 前置：任一 `UNKNOWN` 则失败；`ANY` 按有限域枚举，全部 NONE→MUST，部分→MAY；没有 NONE 组合→已接触。
- 区间结束建立指定支撑。
- 单脚落地时另一个支撑保持 `NONE`。

### 5.6 `release`

```laba
release support.L
```

- 只释放一个支撑；不能释放最后一个已证实支撑（用 `air`）。
- 目标 `ANY` 时只有 contact 选择可执行，动作是 MAY。
- 如果另一个是 `ANY`/`UNKNOWN`，允许但 warning；后者是 INDETERMINATE。

### 5.7 `set facing`

```laba
init:
    set facing, F
```

- 只允许在 `init`；timed block 中改朝向报 `E_UNSUPPORTED_FACING_CHANGE`。
- 水平方向必须有 facing；没有默认 front。

---

## 6. 未实现语法的明确处理

### 6.1 已知的 Laban 语句头

以下语句头会被识别为“已知但本轮不支持”，报 `E_UNSUPPORTED_SEMANTICS`，不会被当作未知标识符静默丢弃：

```
turn, turns, rotate, rotation, twist, tilt, incline,
flex, flexion, extend, extension, contract, bend,
travel, step, path, circle, arc,
contact, touch, slide, relation, relate, relationship,
quality, dynamics, effort, swing, fall, rise,
repeat, canon, include, inclusion, cancel,
front, cross, address, lift, carry, support, group
```

### 6.2 已知的修饰语

如果 `move`/`hold` 等后面跟：

```
via, path, with, dynamics, effort, quality, relation, contact
```

会报 `E_UNSUPPORTED_SEMANTICS`，feature 对应 path/dynamics/relationship/contact。

### 6.3 未知语句

未知语句头报 `E_SYNTAX_UNKNOWN_STATEMENT`，并给出支持的命令列表。

### 6.4 身体部位

已知但未实现的部位（`forearm.L`, `hand.L`, `torso`, `head`, `leg.L`, `foot.L` 等）报 `E_UNSUPPORTED_BODY_PART`。

---

## 7. 设计理由

### 7.1 为什么是行式 + 缩进，而不是 YAML

- 不引入 YAML 依赖，也不把 YAML 的隐式类型/锚点/嵌套语义带进来。
- 缩进只表达 block 归属，不表达嵌套语法。
- 解析器可以给出稳定的行/列诊断。
- 与竖向 Laban staff 的“时间从上/下排列”直观接近；但时间方向由 `@` 标签显式给出。

### 7.2 为什么 `set` 只能在 init

- timed block 的瞬时赋值会绕过连续性/区间检查，容易把“跳变”伪装成合法动作。
- 要改状态必须经过一个动作区间，或使用有明确前置条件的 `release`/`land`。
- `from` 可以显式检查动作开始状态。

### 7.3 为什么动作必须显式 duration

- Laban 的符号长度承载 duration；文本语言没有图形长度，必须显式。
- 不给默认 duration，避免“1 tick 默认”这种捏造。
- 开放式 hold 本轮不支持；见 `05_NEXT.md`。

### 7.4 为什么 `land P.low, 1` 被解释为双支撑

- 这是文本语法糖，不是 Laban 规则。
- 用户的示例就是 `land P.low, 1`；把它定义为“双支撑”最自然。
- 需要单脚时用 `land support.L, ...`。

### 7.5 为什么 `P` 对 arm 和 support 含义不同

- 对 support：`P` 是“自己的 place”，level 是身体高度；不涉及肢体朝向。
- 对 arm：`P.low/P.high` 被形式化为垂直向下/向上；`P.mid` 无方向，禁用。
- 这是 F3/F4 的形式化选择，不是 Laban 官方统一规则。

---

## 8. 语法错误示例

```laba
@0:
    move arm.L F.mid 1
```

```
error[E_SYNTAX] <source>:9:5: expected ',' after target
  note: found IDENT 'F'
```

```laba
@0:
    move arm.L, P.mid, 1
```

```
error[E_AMBIGUOUS_PLACE] ... P.mid denotes place in Labanotation, not a limb orientation; ...
```

```laba
@0:
    turn F, 1
```

```
error[E_UNSUPPORTED_SEMANTICS] ... does not implement body rotation / facing change ...
```

---

## 9. 语法边界

- 不支持多行语句、数组、对象、字符串、表达式、变量、函数。
- 不支持一个 block 内嵌套另一个 block。
- 不支持同名 time label 的合并；请把并行语句放在同一 block。
- 不支持注释块 `/* ... */`；只用 `#`。
- 不支持科学计数法；duration 用十进制或整数。
- 不支持 `1/2` 分数写法；用 `0.5`（内部仍转为精确有理数）。
- 不支持负 duration / 负 time。

这些限制是为了让第一轮垂直切片的语法和语义都可完全检查；不是长期语言设计的最终边界。
