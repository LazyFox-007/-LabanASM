# 00 · 语义基准与资料来源

> 本研究的目标不是把 Labanotation 图形“翻译成英文单词”，而是为人体动作建立可解析、可检查、可符号执行的机器语义。  
> **本轮只交付一个可运行的垂直切片，不宣称覆盖完整 Labanotation。**

访问日期：2026-12-07（Asia/Shanghai）。  
项目：LabanASM 0.1.1（第一轮语义加固版）。  
实现：`labanasm/`；测试：`tests/`；语义登记：`docs/01_COVERAGE.md`。

---

## 1. 结论先行

### 1.1 选定基准

**主基准：**

> Ann Hutchinson Guest, *Labanotation: The System of Analyzing and Recording Movement*, 4th edition, Routledge, 2005, 502 pp.  
> DOI: <https://doi.org/10.4324/9780203823866>

也就是 **Labanotation（LAB / Dance Notation Bureau 传统）**，而不是 Kinetography Laban（KIN）的规则体系。

**标准化参照：**

> International Council of Kinetography Laban（ICKL）。ICKL 2013 年会议开幕词明确称其为 “the guardian of the dance notation system known as Labanotation and Kinetography Laban”，并称其 “oversees the evolution of the system and maintains its standardization throughout the world”。

因此本项目把 Guest 2005 当作**语义基准文本**，把 ICKL 的公开会议记录当作**版本差异与标准化状态的证据**；不把二者混成一个不存在的“唯一官方规范”。

### 1.2 为什么必须选一个版本

Labanotation 不是一份已经机器化的形式规范。至少存在四类差异：

1. **LAB 与 KIN 的规则差异**：支撑列、身体十字轴、retention、front 等都有不同用法。CNEM 的技术报告标题就是 “Principal KIN usages and rules differing from LAB usages and rules”。
2. **历史差异**：1959 年 ICKL 第一次会议仍在就“支撑列空白是否等于跳”进行表决；今天看到的教材规则是长期统一的结果，不是单次定义。
3. **上下文差异**：站立时支撑列空白通常表示离地；但在坐、卧或由身体其他部位承重时，空白不一定表示跳。这个区别在支撑语义中必须保留。
4. **图形/文本差异**：图形谱的空白、符号长度、列位置本身携带语义；文本语言没有“空白列”，所以不能把图形惯例无条件继承。

**所以本项目明确选择 LAB/Guest 传统，并把所有无法从资料直接读出的规则标成 `[F]`（形式化解释）或 `[U]`（未解决）。**

---

## 2. 资料等级与可达性

| 标记 | 含义 | 本项目中的使用方式 |
|---|---|---|
| **[S]** | 资料明确写出 | 可直接作为规则依据；尽量给出短引文和定位 |
| **[F]** | 本文的形式化解释 | 不是“官方规则”；在 `01_COVERAGE.md` 和 `02_MACHINE.md` 中逐条登记 |
| **[U]** | 资料不足、版本冲突或上下文依赖 | 不替用户补写成官方规则；列入未解决项 |
| **[N]** | 本轮未能直接核验 | 只作为线索，不据此建立规则 |
| **[X]** | 非目标 | 图形互操作、物理仿真等 |

### 2.1 实际取得的资料

| 编号 | 资料 | 类型 | 本轮可达性 |
|---|---|---|---|
| S1 | Guest 2005, *Labanotation*, 4th ed., Routledge | 权威教材（LAB） | 出版社元数据、目录、章节摘要可读；**全书正文付费墙，未取得全文** |
| S2 | Guest 2005 章节摘要：Fundamentals / Aerial Steps / Parts of the Limbs / Tilting / Systems of Reference / Supporting on Various Parts | 权威教材的出版社摘要 | 可读；摘要不是正文全章 |
| S3 | ICKL 1959–1977 Proceedings（含 1959 第一次会议报告） | 标准化机构历史记录 | PDF 全文可读（OCR） |
| S4 | ICKL 2013 / 2022 Proceedings | 标准化机构会议记录 | PDF 全文可读 |
| S5 | Jacqueline Challet-Haas, *Principal “KIN” Usages and Rules Differing from “LAB” Usages and Rules*, CNEM, 1999/2020 | KIN 技术报告 | PDF 全文可读；**用于说明差异，不作为 LAB 规则来源** |
| S6 | ICKL 2015 Proceedings（匈牙利舞蹈大学） | 会议记录 | 本轮只取得部分/检索片段；用于提示 LAB/KIN 的 hold 差异，标 `[N]` 细节 |
| S7 | Springer IJCV 2018, “Describing Upper-Body Motions Based on Labanotation…” | 同行评议二手研究 | 摘要/正文片段可读；用于“符号不描述轨迹”的旁证 |
| S8 | ICAT 2004 workshop, “A Framework of Mocap Data Editing with Labanotation” | 二手研究 | PDF 可读；用于 27 个方向扇区的旁证 |
| S9 | Britannica, “Labanotation” | 三级概览 | 直接访问 403；只用于一般性背景，不承担关键规则 |
| N1 | Dance Notation Bureau 网站 | 机构资料 | 本轮连接超时，未取得页面；不引用其具体规则 |
| N2 | Guest 2005 全书正文 | 权威教材 | 未取得；因此不编造章节页码和未读到的规则 |

> **重要限制：** 本项目的依据不是“我读过 Guest 全书”。可核验的是出版社目录/摘要、ICKL 公开会议记录、CNEM 技术报告和同行评议二手研究。凡超出这些材料的规则，一律标为 `[F]` 或 `[U]`，不冒充官方。

### 2.2 出版社与书目信息

出版社页面给出的书目信息：

- 作者：Ann Hutchinson Guest
- 书名：*Labanotation: The System of Analyzing and Recording Movement*
- 版次：4th edition
- 出版：Routledge，2005（Taylor & Francis 页面另标 2015 电子版）
- 页数：502
- 章节数：31
- DOI：10.4324/9780203823866

目录中与本轮直接相关的章节包括：

- Fundamentals of Labanotation
- Aerial Steps (Springing)
- Arm Gestures
- Parts of the Limbs
- Parts of the Torso; Inclusions
- Tilting (Inclining)
- Relationship
- Supporting on Various Parts of the Body
- Equilibrium, Loss of Balance
- Systems of Reference
- Variations in Positions, Paths, and Steps
- Types of Revolutions; Dynamics; Miscellaneous

这些章节标题只证明“这些是 Labanotation 的语义类别”，不证明我已经掌握其全部规则。

---

## 3. 关键资料到底说了什么

下面只列本项目实际用到的、可以引用的句子。短引文用于精确对照；完整上下文仍需查原书。

### 3.1 时间：并置 = 同时，前后 = 先后

Guest 2005，章节 “Fundamentals of Labanotation” 的出版社摘要：

> “Note that when two action strokes are written one after the other on the page, they happen one after the other in time. When they are written side by side, they occur at the same time.”

**[S]** 这是本项目“同一时间标签下的指令并行；不同时间标签按时间推进”的直接依据。  
**[F]** 但本轮不实现图形上的 action stroke，而用 `@<time>:` 标签和显式 duration 表达；不同标签允许不同身体部位的时间区间重叠。

### 3.2 方向符号表示“自由端的新目的地”

Guest 2005，章节 “Tilting (Inclining)” 的出版社摘要：

> “Instead direction symbols state the new destination for the free end of the part of the body concerned. This part moves as a unit from its base, or point of attachment, the point of reference from which directions and levels are judged.”

**[S]** 方向符号可以被解释为身体部位自由端的**目标位置/目标方向**；方向和高度从该部位的基部/附着点判断。  
**[F]** 因此本轮 `move arm.L, F.mid, 2` 被形式化为“在 2 ticks 内到达身体坐标系的 F.mid 目标”，而不是“以 F 方向匀速平移 2 个单位”。这不是说 Laban 只允许终点解释；而是本项目选择了一个可检查的终点语义。  
**[U]** 支撑方向符号是否也总是“目的地”而不是“运动方向”，资料中存在不同讨论；见 §5.6。

### 3.3 支撑列的空白与 hold sign

Guest 2005，章节 “Aerial Steps (Springing)” 的出版社摘要：

> “A gap between movement symbols means an absence of movement. In the support column, however, a special convention is applied: a gap between movement symbols means an absence of support. Where no movement symbol is written in the support column and there is to be no spring, the hold sign: ‘0’ is written to keep the weight on the ground.”

**[S]** 在支撑列中，空白表示“没有支撑”；若要保留重量，要写 hold sign。  
**[F]** 文本语言没有“图形空白列”，所以 LabanASM **不**把“没写支撑动作”自动解释成跳。必须显式写 `air` / `release` 才能移除支撑。这是刻意的语义映射，不是 Laban 图形规则。  
**[U]** 该规则在坐、卧、身体其他部位承重时并不无条件成立；见 §5.7。

### 3.4 1959 年 ICKL 的表决：空白支撑列 = 跳

ICKL 1959 第一次会议报告，“Jumps or no jumps” 小节记录：

> “Final proposal:  
> 1) Nothing written in both support columns means a jump.  
> 2) No jump as pause sign is written in the weight column after the leg gesture is completed.  
> 3) When in a jump one leg gesture follows the other both will be written.”

同一节还记录了 Knust、Szentpál、Lisa Ullmann、Ann Hutchinson 等人对“空白”“pause sign”“leg gesture 期间是否仍承重”的不同意见。

**[S]** 这是支撑列空白语义的历史标准化证据。  
**[U]** 它是 1959 年的会议决议，不是 2005 年教材的全部现行规则；后续版本、上下文和 LAB/KIN 差异仍需核对。本项目只借用“显式释放 / 显式恢复”的思想，不声称复刻全部历史规则。

### 3.5 身体环节：关节符号指向近端环节

Guest 2005，章节 “Parts of the Limbs” 的出版社摘要：

> “For directional movement indications, with the exception of the shoulder and hip signs, each joint symbol indicates a spatial placement for the segment of the limb immediately ‘above’ it, i.e. the proximal limb.”

**[S]** 身体环节可以被细分到关节与近端/远端环节，而不是只有“整条手臂”。  
**[F]** 本轮只实现 `arm.L` / `arm.R` 整段，`forearm.L`、`hand.L` 等仅作为**永远 UNSPECIFIED 的子环节槽位**存在；对它们写入会显式报 `E_UNSUPPORTED_BODY_PART`。本轮绝不把“上臂动了”自动推成“前臂/手也跟着以某个角度动”。

### 3.6 参照系必须被说明

Guest 2005，章节 “Systems of Reference” 的出版社摘要：

> “When actions are described in terms of direction, be it spatial destination or motion toward a direction, the reader must know what system of reference is in effect. How will a command such as ‘Hands up!’ be interpreted?”

**[S]** 方向语义依赖参照系；不能在没有 front/facing 的情况下假装知道“前”在哪里。  
**[F]** 本轮只实现一个静态的、初始 `facing` 决定的身体参照系，并把它映射到 qualitative room frame。没有转身、没有 body cross of axes、没有 divided fronts。缺 `facing` 时，水平方向显式报 `E_FACING_UNKNOWN`。

### 3.7 LAB 与 KIN 不是同一套规则

CNEM 技术报告（Jacqueline Challet-Haas，1999 年 ICKL 发表，2020 修订）开头：

> “The purpose of this present paper is to explain the KIN usages and rules as developed by Albrecht Knust … as different from LAB usages and rules developed by Ann Hutchinson.”

报告中列出的差异包括：

- 双支撑上的 hold sign 写法；
- 支撑列空白与 retention；
- body cross of axes 与 standard cross of axes；
- LAB “carrying along the arms” 规则在 KIN 中不存在；
- LAB 考虑 4 个 front，KIN 只考虑 2 个 front；
- divided fronts、palm facing、black pins 等。

**[S]** 不能无说明地混用 LAB 与 KIN。  
**[F]** 本项目选 LAB；因此不采用 KIN 的 space hold、body cross of axes 等规则。CNEM 只作为“差异存在”的证据，不作为本轮 LAB 规则的替代来源。

### 3.8 27 个方向格是二手传统，不是本项目的“官方定义”

本项目采用 9 个水平格（8 方向 + place）× 3 个 level = 27 个格；排除 `P.mid` 的零向量后得到 26 个非零方向向量。

- Guest 2005 目录包含 “Space Measurement; Flexion, Extension” 与 “Variations in Positions, Paths, and Steps”，说明方向/位置/路径是分开的语义类别。
- ICAT 2004 workshop 论文给出一个常见的工程化描述：水平 9 个 orientation（含 place），垂直 3 个 orientation，因此把空间分为 27 个三维扇区。

**[S]** “8 个水平方向 + place、3 个 level”是广泛使用的 Laban 空间组织方式；27 格是常见工程化表述。  
**[F]** 本项目把每个格形式化为 `{-1,0,1}³` 中的一格；这**不是**说 Laban 规定 high/mid/low 是精确的 45° 角，也不是说所有 Laban 传统都用同一个 27 格坐标化。  
**[U]** 具体角度、pins、intermediate directions、以及不同流派对 level 的处理，本轮不实现。

### 3.9 符号不描述轨迹

Springer IJCV 2018 论文（二手研究）在解释 Labanotation 时写：

> “Labanotation symbols do not describe the trajectory between the start and the end poses.”

**[S]** 这是二手研究的明确表述，不是 Guest 原文。它支持一个保守结论：不能把未写路径自动补成直线。  
**[F]** 本轮把每个 `move` 的 `path` 记为 `UNSPECIFIED`，不生成 waypoints、角度或直线/弧线断言。  
**[U]** “未指定路径”在 Laban 中到底是“允许任意路径”还是“未约束、读者可自由解释”，需要更细的原始文献核对；本轮选择“未约束（UNSPECIFIED）”，不选择“任意（ANY）”。

### 3.10 ICKL 的标准化角色

ICKL 2013 Proceedings 开幕词：

> “ICKL serves as the guardian of the dance notation system known as Labanotation and Kinetography Laban. The Council oversees the evolution of the system and maintains its standardization throughout the world.”

**[S]** ICKL 是标准化机构；但这不意味着它的每一次会议记录都是完整规则手册。  
**[F]** 本项目把 ICKL 当作差异/版本证据，把 Guest 2005 当作 LAB 语义基准；两者角色不同。

---

## 4. 形式化决策（本项目自己的规则）

以下都是 **`[F]`**：为了做出可执行垂直切片而作的设计决定。它们不是 Laban 官方规则，也不能被引用为“Laban 规定”。

| ID | 决策 | 理由与影响 |
|---|---|---|
| F1 | 时间是精确有理数 tick；区间半开 `[start, end)` | 避免浮点漂移；同一时刻结束/开始可以无缝衔接 |
| F2 | `move` 采用终点语义：在 duration 结束时到达指定方向/level | 有 Guest “destination for the free end” 摘要支撑；仅用于手臂 gesture。支撑只做 level 变化，不把“终点 vs 运动方向”推广到支撑平移 |
| F3 | 方向使用 3×3×3 定性格；不计算角度、长度、速度 | 避免伪造 Laban 没有给出的度量；26 个非零方向 + place |
| F4 | 手臂 `P.low` = 向下，`P.high` = 向上；`P.mid` 对肢体无方向，报错 | 把 place 的垂直格形式化；不把 place middle 硬塞成某个姿态 |
| F5 | 支撑只允许 `P.low/mid/high`；`P` 表示“同一支撑点”，level 表示身体高度 | 本轮不做 step/travel；支撑平移显式报 unsupported |
| F6 | 支撑在文本语言中**持续存在**，除非显式 `air`/`release` | 文本没有“支撑列空白”；不继承图形空白=跳的规则 |
| F7 | `init` 未赋值的槽位是 `UNKNOWN`，不是中立姿势、不是零角度 | 不凭空补全初始状态；缺信息必须可见 |
| F8 | `init` 之后，未被指令触及的槽位保持上一状态（状态连续性） | 对应“动作/位置持续到被改变”的保守读法；HOLD 是显式断言 |
| F9 | `air` 在区间开始时释放双支撑；`land` 在区间结束时建立支撑 | 明确效果边界；见 F1 |
| F10 | 双支撑承重时 level 必须一致；不对称 level 报错 | 本轮没有能力解释混合支撑高度；显式报 unsupported 而不是猜 |
| F11 | `NONE` 只用于支撑槽；`UNSPECIFIED` 只用于属性约束，不能赋给身体槽 | 防止把“明确没有”“不知道”“无约束”压成同一个 null |
| F12 | 路径、动力学、接触、关系、子环节默认 `UNSPECIFIED` | 不自动补直线、角度、动力学或手部姿态 |
| F13 | `facing` 只能在 `init` 设置；转身不支持 | 没有转身/身体十字轴规则时，不伪造朝向变化 |
| F14 | 同一身体部位的动作区间不得重叠 | 一个部位同一时刻只能有一个主动过渡；不同部位可并行 |
| F15 | `from` 是本项目扩展：声明动作开始时的期望值 | 用来检查“起始状态与上一状态不连续”；不是 Laban 符号 |
| F16 | `release` 与 `land <place>, <duration>` 的 both 形式是本项目语法糖 | 文本语言需要显式表达单脚释放/双脚落地；不声称等价于某个具体 Laban 符号 |
| F17 | `HOLD` 必须给 duration；不支持开放式 hold | 时间线必须有限、可检查；开放式 hold 列入下一阶段 |
| F18 | 程序结束仍腾空只给 warning，不给 error | 符号上可以以腾空结束；物理上是否合理不在本项目范围 |
| F19 | 发现未实现语义时阻断执行并报 `E_UNSUPPORTED_*` | 不允许静默忽略、改写或假装执行 |
| F20 | 不实现图形 Labanotation 的导入/导出 | 本轮核心是语义、机器、编译器前端与符号执行；图形互操作是非目标 |
| F21 | `ANY` 是有限选择域：手臂 26 个方向格，支撑 4 个选择（3 contact + NONE） | 不做多世界模型检查；对有限域计算 MUST/MAY/INDETERMINATE |
| F22 | 动作有效性分为 `MUST` / `MAY` / `INDETERMINATE`；程序有 `MUST_VALID` / `MAY_VALID` / `INDETERMINATE` / `INVALID` | 修复“ANY 有时存在、有时原子”的不闭环；MAY 只表示存在一个可执行抽象选择 |
| F23 | 事件级事务：同一时刻效果先应用，检查不变量，失败回滚到事件前状态 | `final_state` = 最后有效状态；`partial_state` 保留失败尝试；不是全程序事务 |
| F24 | MotionIR 不可变，执行状态分离 | IR 只含静态计划；runtime status/validity 在 ExecutionTrace；IR 不因执行失败而改写 |
| F25 | body level 与重心高度分开；重心高度保持 `UNSPECIFIED` | 支撑 level 不自动等于重心高度；不做未证明的派生 |
| F26 | room vector 在状态输出时按当前 facing 解析，IR 只存 body-relative 方向 | 为后续转身预留；当前 facing 静态，但求值时机在机器而非 lowering |

---

## 5. 尚未解决的问题

这些不是“以后随便补”的 TODO，而是会影响语义正确性的开放问题。当前实现用明确的 `[F]` 选择绕开它们，但没有声称解决。

### 5.1 方向符号：目的地还是运动方向？

Guest 的摘要支持“自由端的新目的地”，但 ICKL 2015 的讨论记录（本轮只取得检索片段，未读全文）提到：支撑的方向符号可能表示 motion，而手势的方向符号更接近 destination；不同实践者对同一符号的读法有争论。

- 本项目的选择：`move` 一律终点语义（F2）。
- 未解决：支撑的 `P.low` 是否应解释为“身体高度变化的过程”而非“到达低 level”；单脚支撑移动是否应允许。
- 影响：支撑步态、重心转移、连续行走的语义。

### 5.2 支撑列空白的上下文

Guest 的 “Aerial Steps” 摘要说支撑列空白 = absence of support；但坐、卧、由身体其他部位承重时，空白不一定表示跳。另有技术资料（未全文核验）引用 Guest p.395 说明这一点。

- 本项目只实现“双足站立/单足支撑/腾空”，并显式用 `air` 表示离地；不实现坐卧支撑。
- 未解决：支撑集合应该包含哪些身体部位；不同支撑配置下“空白”的默认规则。
- 影响：地面动作、breakdance、地板技巧、坐姿动作。
- 旁证（`[N]`，未全文核验）：Kinetography 技术资料 *Scan_Paper12* 在讨论 retention 时引用 Guest p.395：“A space in the support column no longer means absence of support. Springing into the air, jumping up from sitting or lying must be specifically written.” 本轮未取得该 PDF 全文，因此不把它当作已核实规则，只作为“上下文差异存在”的线索。链接：<http://www.kinetography.eu/Scan_Paper12.pdf>。

### 5.3 LAB 与 KIN 的默认 hold

ICKL 2015 的检索片段称：LAB 在躯干/手势列无符号时默认 body hold，KIN 默认 space hold。CNEM 也明确说两者在 retention/body cross 上有差异。

- 本项目选 LAB，并把“沉默 = 保持上一状态”写进 F8。
- 未解决：支撑列是否也适用同一默认；body hold 与 space hold 在文本语言中如何区分；是否应提供显式 `space_hold`。
- 影响：转身、躯干倾斜、手臂随身体转动的语义。

### 5.4 支撑“place”和重心

KIN 字典把 place 定义为“重心正下方的点”，支撑点/place 与重心关系是支撑语义的核心。Guest 的章节 “Supporting on Various Parts of the Body” 和 “Equilibrium, Loss of Balance” 也说明支撑不止双脚。

- 本项目把 `P` 当作“该支撑自己的当前 place”，不建立几何坐标，不计算重心投影。
- 未解决：place 与支撑点、重心、身体朝向的精确关系；多支撑的距离/角度。
- 影响：平衡、重心转移、step 的距离、支撑面。

### 5.5 路径与“未指定”

Guest 把 “Floor Patterns, Paths” 作为独立章节；二手研究明确说符号不描述轨迹。

- 本项目把 `path` 设为 `UNSPECIFIED`，不生成轨迹。
- 未解决：未写路径是“无约束”“默认直线”“按风格解释”还是“由上下文决定”；路径符号（直线、弧线、圆形）与身体部位方向的关系。
- 影响：动作质量、空间意图、舞台调度。

### 5.6 方向符号与 level 的角度

Laban 的 high/mid/low 是定性高度，不是统一的精确角度；不同流派、不同身体部位、不同动作类型可能有不同解释。

- 本项目用 `z ∈ {-1,0,1}` 的格。
- 未解决：具体角度、pins 的中间方向、level 与身体部位长度的关系、斜方向的精确方位。
- 影响：与动画/机器人对接时的量化。

### 5.7 身体环节的“带随”

Guest 的 “Parts of the Limbs” 说明关节符号可以细分子环节；CNEM 说 LAB 有 “carrying along the arms” 规则，KIN 没有。

- 本项目只实现整条手臂，子环节永远 `UNSPECIFIED`。
- 未解决：上臂运动时前臂/手是刚性带随、保持世界方向、还是独立指定；肘/腕的屈伸如何与方向符号组合。
- 影响：真实手臂姿态、手部动作、接触。

### 5.8 支撑释放/接触的时间边界

本项目规定：`air` 在区间开始释放，`land` 在区间结束建立支撑。Laban 图形中符号的起点/终点与重心/接触的关系需要逐符号核对。

- 未解决：landing 的接触是在符号开始还是结束；air 的离地是在符号开始还是结束；双脚不同时落地如何处理。
- 影响：跳跃、落地缓冲、重心时间线。

### 5.9 HOLD / NONE / ANY / UNKNOWN / UNSPECIFIED 的 Laban 对应

这五个概念是**本项目的机器语义**，不是 Laban 的五个官方符号。

- `HOLD` 借用 Laban 的 hold/retention 概念，但本项目定义为“显式保持当前槽位值”。
- `NONE` 是本项目为“明确无支撑”引入的值，不对应某个单独 Laban 符号。
- `ANY` / `UNKNOWN` / `UNSPECIFIED` 是本项目为不确定性建立的三分，不对应 Labanotation 的 motif/indeterminacy 体系。
- 0.1.1 把 `ANY` 细化为有限域上的 MUST/MAY/INDETERMINATE；这是机器语义，不是 Laban 规则。
- 未解决：Laban 的 optional/alternative/motif 语义如何映射到这三个概念；`ANY` 是否应展开为多个可能世界。

### 5.10 版本与“最新规则”

本项目基准是 Guest 2005 第 4 版；ICKL 在此后仍有技术讨论和修订。CNEM 文件本身也是 1999 年论文的 2020 修订版。

- 未解决：2005 年之后 ICKL 的哪些决定已经成为 LAB 的稳定规则；哪些只是提案。
- 影响：任何声称“完整/最新 Labanotation 语义”的说法。

### 5.11 图形语法与文本语法的对应

本项目不是图形 Labanotation 的替代编码。列位置、pre-sign、caret、action stroke、符号长度、shading、pins 等图形装置，在文本语言中都被替换为显式 target/value/duration。

- 未解决：文本 target 如何与图形列/预符号一一对应；如何从图形谱自动反汇编（非目标）；如何从文本生成图形谱（非目标）。
- 影响：与现有 Labanotation 工具、档案、教学材料的互操作。

---

## 6. 本项目明确不声称的事情

1. 不声称覆盖完整 Labanotation。
2. 不声称实现“官方 ICKL 语义”。
3. 不声称 LAB 与 KIN 已经统一。
4. 不声称 high/mid/low 是精确角度。
5. 不声称未指定路径就是直线。
6. 不声称手臂运动会自动带动前臂/手。
7. 不声称支撑释放/落地的时间边界是 Laban 官方规定。
8. 不声称 `HOLD`/`NONE`/`ANY`/`UNKNOWN`/`UNSPECIFIED` 是 Laban 的五个符号。
9. 不声称做了人体动力学、肌肉、力矩、碰撞、平衡求解。
10. 不声称做了图形舞谱的导入/导出、视频识别或 AI 动作生成。
11. 不声称本轮解决了 §5 的任何开放问题；本轮只是把选择写清楚并让机器可检查。

---

## 7. 参考书目与链接

### 7.1 主基准

1. Guest, Ann Hutchinson. *Labanotation: The System of Analyzing and Recording Movement*. 4th ed. New York: Routledge, 2005. 502 pp. DOI: [10.4324/9780203823866](https://doi.org/10.4324/9780203823866). Publisher page: <https://www.taylorfrancis.com/books/mono/10.4324/9780203823866/labanotation-ann-hutchinson-guest>.
2. 出版社章节摘要（用于短引文；不是全文）：
   - “Fundamentals of Labanotation”: <https://www.taylorfrancis.com/chapters/mono/10.4324/9780203626122-11/fundamentals-labanotation-ann-hutchinson-guest>
   - “Aerial Steps (Springing)”: <https://www.taylorfrancis.com/chapters/mono/10.4324/9780203823866-13/aerial-steps-springing-ann-hutchinson-guest>
   - “Parts of the Limbs”: <https://www.taylorfrancis.com/chapters/mono/10.4324/9780203626122-21/parts-limbs-ann-hutchinson-guest>
   - “Tilting (Inclining)”: <https://www.taylorfrancis.com/chapters/mono/10.4324/9780203823866-22/tilting-inclining-ann-hutchinson-guest>
   - “Supporting on Various Parts of the Body”: <https://www.taylorfrancis.com/chapters/mono/10.4324/9780203823866-29/supporting-various-parts-body-ann-hutchinson-guest>
   - “Systems of Reference”: <https://www.taylorfrancis.com/chapters/mono/10.4324/9780203823866-31/systems-reference-ann-hutchinson-guest>
   - “Variations in Positions, Paths, and Steps”: <https://www.taylorfrancis.com/chapters/mono/10.4324/9780203626122-33/variations-positions-paths-steps-ann-hutchinson-guest>

### 7.2 ICKL 与标准化

3. International Council of Kinetography Laban. *Proceedings of the 28th Biennial Conference, Toronto, 2013*. <https://ickl.org/wp-content/uploads/2016/01/Proceedings2013_web.pdf>.
4. International Council of Kinetography Laban. *Proceedings of the 32nd Biennial Conference, Budapest, 2022*. <https://ickl.org/wp-content/uploads/2025/01/Proceedings_ICKL22_web.pdf>.
5. International Council of Kinetography Laban. *1959–1977 Proceedings*（含 1959 第一次会议报告）. <https://ickl.org/wp-content/uploads/2016/03/Proceedings_1959_77_OCR.pdf>.
6. ICKL 2015 Proceedings, Hungarian Dance University. <https://real.mtak.hu/89416/1/Proceedings2015_all_V2.pdf>（本轮仅取得检索片段/未完整核验）.
7. ICKL publications index: <https://ickl.org/publications/>.

### 7.3 KIN/LAB 差异与 KIN 技术资料

8. Challet-Haas, Jacqueline. *Principal “KIN” Usages and Rules Differing from “LAB” Usages and Rules*. CNEM, technical paper presented at the 21st ICKL Conference, 1999; revised 2020. <https://www.cnem-laban.org/_files/ugd/b9ef30_4b600f7d21204c7eae30b04baf3e5b71.pdf>.
9. Kinetography technical paper *Scan_Paper12*（支撑列空白/retention 讨论；本轮仅取得检索片段，PDF 未完整下载，`[N]`）. <http://www.kinetography.eu/Scan_Paper12.pdf>.

### 7.4 二手研究（仅作旁证）

10. “Describing Upper-Body Motions Based on Labanotation for Learning-from-Observation Robots.” *International Journal of Computer Vision* (2018). DOI: [10.1007/s11263-018-1123-1](https://doi.org/10.1007/s11263-018-1123-1).
11. “A Framework of Mocap Data Editing with Labanotation.” ICAT 2004 Workshop. <https://icat.vrsj.org/papers/2004/Workshop_1/W1-7.pdf>.

### 7.5 未取得/未使用的资料

12. Dance Notation Bureau: <https://www.dancenotation.org/> — 本轮连接超时，未引用具体规则。
13. Britannica, “Labanotation”: <https://www.britannica.com/art/labanotation> — 直接访问 403；只作背景，不作关键依据。

---

## 8. 给审查者的最短结论

- **已做**：选择 LAB/Guest 2005 基准；区分 `[S]/[F]/[U]`；实现一个不伪造角度、不补路径、不补身体细节、不把 ANY/UNKNOWN/UNSPECIFIED 混为 null 的符号执行切片；0.1.1 增加有限域 MUST/MAY/INDETERMINATE、事件级回滚、IR/执行分离、重心高度回退。
- **未做**：完整 Labanotation；转身、身体细分、步态/重心转移、屈伸/旋转、路径、接触、关系、动力学、群体/卡农、图形互操作。
- **需要你审查的**：F2（终点语义）、F4/F5（place/level）、F9（air/land 边界）、F8（沉默=保持）、F11（NONE/UNSPECIFIED 的域限制）、以及 §5 的开放问题选择。
