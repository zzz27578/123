---
name: live2d-nb3-diy-workflow
description: >-
  Guided, transparent-directory workflow for turning a character sheet into a
  layered 2.5D WebGL2 Live2D avatar/desktop pet using AI image editing (e.g.,
  Nano Banana 3), deterministic Python build scripts, and 3-layer QA. Always
  interviews the user first about available image-gen resources (Antigravity
  Banana 3 quota, web-side Banana access), human QA preference, layer-splitting
  depth, capability expectations, and special showcase needs before recommending
  a tailored roadmap and scaffolding visible asset directories.
---

# Live2D NB3 DIY 拆层与制作工作流（Skill 入口）

> **⚠️ 开工前必须向用户坦诚的“叠甲”定位**：
> - **底层引擎致谢**：本流程默认适配的零 SDK WebGL2 2.5D 渲染与物理引擎思路，**借用并个人魔改自开源仓库 [Misakago/langcore-live2d-studio](https://github.com/Misakago/langcore-live2d-studio)**（源码采用 GNU AGPL-3.0）。本 Skill 仅提供通用素材拆层、提示词编排、目录化协作与验收流水线，不包含原仓库画作或私人角色设定。
> - **当前性质**：本流程是个人实战踩坑后沉淀的**魔改实验流 / 做着玩的 DIY 方案**，不是商业级 Live2D Cubism 官方管线。开始前务必与用户对齐**能做到的程度与做不到的边界**，不画大饼、不吹“一键完美”。

---

## 铁律（违反任意一条立即停止）

1. **先问资源，再推步骤（禁止盲目开干）**：未完成「阶段 0 资源盘点」前，**严禁直接生图、严禁擅自按重型 40+ 层拆图、严禁假设用户有无限生图额度**。
2. **先铺开文件夹，防止闭门造车**：所有参考图、冻结母图、分批提示词、生成原图、验收对比图必须铺开在用户一眼可见的工作目录里；**严禁把中间素材藏在隐藏缓存或临时目录中**。
3. **批次任务包同目录自包含**：需要人工（或外部网页端）生图时，每个批次文件夹内必须同时放好**该批次对应的参考图 + `提示词_直接复制.txt`**，用户无需跨目录找图，生成完直接丢回同文件夹即可（不用改名）。
4. **原生 2K 透明底优先，纯绿幕 `#00FF00` 兜底，严禁白底硬抠外轮廓**：
   - 支持真 Alpha 通道的工具（如原生 RGBA 模式 Banana 3）→ **优先 1:1 原生 2K 透明底直出**；
   - 不支持真透明通道的工具（输出不透明 RGB 或假棋盘格）→ 外轮廓部件改用 **纯平 `#00FF00` 绿幕 + 动态采样抠绿 + 深色描线保护 + 去绿溢**；脸部内部小改动（眨眼/嘴型）直接**同母图原地改图**。
5. **严禁连环改图 & 严控单批张数**：
   - 所有差分/拆件必须从**用户确认过的冻结母图**单步分支（绝不在改过一遍的图上连环再改）；
   - 同一对话/同一提示词单批生成严格控制在 **2–3 张**（实测单次 4 连出易导致第 2–4 张清晰度断崖跌至 5%–23%）。
6. **源图只读，单向纯函数构建**：所有生成原图只读归档，由唯一构建脚本单向生成前端 `public/` 资源；**严禁任何脚本反读 `public/` 修改后再写回 `public/`**。
7. **禁止自审自判与夸大汇报**：验收必须执行 L1 脚本硬门禁 + L2 隔离盲审（含埋雷校准）+ L3 人工对比器终审（视用户所选审核模式）；汇报必须写明“未检查的部分”，禁用“100% / 零瑕疵 / 彻底根治”。

---

## 阶段 0：强制开局资源盘点（先问后推）

收到用户的制作需求后，**第一步**必须先向用户提问以下 **6 项核心问题**（可用选项式提问或简洁编号清单一次性问清），详细决策矩阵见 [references/01-intake-and-capability-matrix.md](./references/01-intake-and-capability-matrix.md)：

1. **Agent 内置 Banana 3（`image-generator`）额度**：当前反重力/Agent 环境是否有内置生图额度？（充裕 / 有限省着用 / 无额度）
2. **网页端 Nano Banana（或外部生图工具）**：你自己有没有网页端 Banana 3 等可手动传图生成的渠道？是否支持原生透明底直出？
3. **是否需要人工审核流程（Human-in-the-Loop QA）**：
   - `全程人工把关`（冻结母图 + 每批生图均用离线对比器核对，最稳零返工）
   - `仅关键节点确认`（只确认母图与最终成品，中间靠 L1 脚本 + L2 盲审自动过筛）
   - `快速跑通试玩`（先尽快跑起来看动态，后续按需返修局部）
4. **准备拆层到什么程度（Tier 1 / Tier 2 / Tier 3）**：
   - `Tier 1 轻度尝鲜`（约 6–10 张：基础呼吸、眨眼、开口、轻度抬头/摆动）
   - `Tier 2 标准 2.5D 灵动版`（约 15–22 张：唯一纯净素脸 + 果冻眼三件套 + 独立前刘海/侧发/实心后发 + 4–6 套常用表情 + 弹簧物理 + 鼠标追踪）
   - `Tier 3 深度精拆 / 多换装版`（约 25–35+ 张：多套服装切换、戴帽/脱帽切换、高精躯干/手臂/下装 2K 重绘、多段发束与配饰物理、全套微表情）
5. **预期与能力边界确认（我们这个能做到的程度）**：简要向用户说明本 DIY WebGL2 方案能做到什么（2K 高清分层、果冻眼、物理飘动、情绪状态机、透明桌宠、本地面捕）、做不到什么（非商业 `.moc3`、无大角度 3D 侧脸透视、非一键零瑕疵），确认符合预期。
6. **有无特殊表现 / 定制玩法需要展示**：例如多阶段戳一戳情绪反馈、待机/专注工作氛围演出、特定道具/特效层、一键换装、透明窗口桌面宠物（Desktop Pet）、或摄像头面捕/麦克风口型联动等。

### 收到回答后立刻输出《定制执行路线建议》
根据用户回答，套用 [references/01-intake-and-capability-matrix.md](./references/01-intake-and-capability-matrix.md) 的路线决策矩阵，向用户推荐：
- **生图执行轨道**：Track A（全 Agent 透明底）/ Track B（网页端人工分批 + Agent 铺包/盲审/构建）/ Track C（混合模式）/ Track D（绿幕 `#00FF00` 降级模式）
- **预计总出图量、分批批次清单与耗时节奏**
- **需要准备的初始素材**（建议 1 张正面清晰基准立绘；如有其他服装或表情参考图一并放入原料目录）

---

## 阶段 1：铺开可视化文件夹（拒绝闭门造车）

路线确认后，**第一时间运行脚手架脚本铺开清晰目录**，让用户看得见每一步的素材归宿：

```bash
python scripts/scaffold_workspace.py --root <项目目录> --tier <tier1|tier2|tier3> --mode <transparent|greenscreen>
```

目录结构与单向数据流规范详见 [references/02-workspace-and-folder-layout.md](./references/02-workspace-and-folder-layout.md)：
- `00_raw_inputs/` — 存放用户提供的原始正面基准立绘、服装/表情参考图（只读）
- `01_frozen_masters/` — 经用户确认冻结的全身母图、2K 头部高清母图、各部位裁切参考框图（只读）
- `02_generation_batches/` — 按 2–3 张/批铺开的生成任务包（每包内含 `参考图_*` + `提示词_直接复制.txt`，生成图直接丢回同目录）
- `03_qa_review/` — L1 自动化报表、黑/白/洋红三底核验切片、以及可直接双击打开的 `image_qa_comparator.html`
- `04_build_pipeline/` — `manifest.json`（坐标框/ROI/资产哈希清单）+ 唯一单向纯函数构建脚本
- `05_runtime_output/` — 构建产出的最终分层贴图与 `rig.json`（只由构建脚本写入，绝不手动改写或反读）

---

## 阶段 2：冻结母图与分批出图（提示词实战）

在生成任何差分前，先确定并**冻结母图**（全身基准图 + 2K 头部高清母图，必要时加各套服装全身基准图）。
- 若用户选择人工审核：先用 [tools/image_qa_comparator.html](./tools/image_qa_comparator.html) 闪烁比对 2K 头部母图与原始立绘，确认画风、五官、比例 0 漂移后再冻结。
- 严格按照 [references/03-prompt-playbook.md](./references/03-prompt-playbook.md) 编写本轮提示词：
  - **透明底直出模式**：锁定 `1:1 正方形 2K (2048×2048)` + 坐标重合 + 严禁白底/黑底/绿幕/假棋盘格；
  - **人工网页端生图模式**：在对应 `02_generation_batches/<批次名>/` 内写入 `提示词_直接复制.txt` 并复制对应参考图到同目录；写清 `00_总览与生成顺序说明.txt`（标明唯一依赖关系，其余批次可任意顺序并行生成）；
  - **防穿帮铁律**（详见 [references/04-layer-splitting-tiers.md](./references/04-layer-splitting-tiers.md)）：
    - `face_base` 必须彻底清空刘海、眉、眼、嘴，留平滑完整额头与下颌线；
    - `hair_bangs` 严禁残留“幽灵眉”，且不与 `hair_side_L/R` 重复绘制贴脸颊发（防摆动叠层双影）；
    - `back_hair_full` 必须**中央实心填满连续后发幕布**（严禁中间挖空，防转头露洞）；
    - 眼白层必须完整保留上下睫毛/眼线（严禁削薄上眼皮）；独立虹膜层必须补全顶部被遮挡的完整椭圆弧并去除高光；
    - 躯干与手臂分离时，须补全被遮挡布料并为肩窝/关节预留向内重叠垫底（防摆臂裂开台阶）。

---

## 阶段 3：三层质量验收（L1 + L2 + L3）

每批图回收后，先验再建，不把脏图带进渲染层（完整协议见 [references/05-qa-and-blind-review.md](./references/05-qa-and-blind-review.md)）：

1. **L1 自动化硬门禁**：运行 `scripts/qa_l1_check.py` 校验：
   - 分辨率是否达标（防 4 连出塌陷成低清糊图）
   - 透明底模式：真 Alpha 通道检测 + 假棋盘格检测 + 边缘白边/孤立噪点检查
   - 绿幕模式：动态四角绿幕采样 + 绿溢像素检测 + 试抠边缘质量
   - 同母图对齐残差（目标 `≤ 1.0px`）与非变区保真度（`SSIM ≥ 0.985`）
2. **L2 隔离盲审（子代理）**：
   - 启动全新只读子代理，**不告知本轮修了什么**，只提供 1:1 切片（黑/白/洋红三底）与差异热力图，要求挑出一切瑕疵；
   - **埋雷校准**：混入 1 张故意做坏的样本，子代理未检出则本轮盲审作废；
   - 子代理仅回传文字报告，避免主会话上下文塞满大图导致性能骤降。
3. **L3 人工终审（可选/按阶段 0 决定）**：
   - 打开 `03_qa_review/image_qa_comparator.html`（离线单文件，零依赖），拖入母图固定后用空格瞬切、滑动分界、热力图与五色底快速定夺；
   - 按诚实汇报模板输出实测数据与“未检查项”。

---

## 阶段 4：单向纯函数构建、动态验收与特殊表现

1. **单向构建**：编写唯一构建脚本（仅依赖 `PIL + numpy + scipy`），读取 `01_frozen_masters/`、`02_generation_batches/` 和 `04_build_pipeline/manifest.json`，单向输出所有规范化 PNG/WebP 与 `rig.json` 到 `05_runtime_output/`。
   - 原分辨率抠图/提取 → 预乘 Alpha 下**仅缩放一次**到目标高清纹理尺寸 → 保证连续跑两次哈希 100% 幂等。
2. **对接上游 WebGL2 引擎与运动态验证**：
   - 将产出目录接入基于 `Misakago/langcore-live2d-studio` 魔改的 WebGL2 渲染器（详见 [references/06-special-showcase-and-engine.md](./references/06-special-showcase-and-engine.md)）；
   - **必须做动态极限扫描验收**：在深色背景与浅色背景下，测试头部极限左右转、头发大幅摆动、手臂摆动、表情交叉过渡中间帧（`t=0.5`）及换装切换，排查肩窝台阶、颈部双黑线、发束叠层重影、头顶穿帮。
3. **特殊表现拓展**：按阶段 0 约定的特殊玩法，逐步接入表情自动待机循环、多区域互动反馈、特效/道具图层、多服装交错 `zIndex` 切换或透明窗口桌宠模式。

---

## 参考文档与工具索引

| 文件 | 何时阅读 / 使用 |
|---|---|
| [references/01-intake-and-capability-matrix.md](./references/01-intake-and-capability-matrix.md) | **阶段 0 必读**：开局 6 问话术、路线决策矩阵、能力上限坦白表 |
| [references/02-workspace-and-folder-layout.md](./references/02-workspace-and-folder-layout.md) | **阶段 1 必读**：显性目录布局、任务包自包含规范、单向构建与 Git 安全规则 |
| [references/03-prompt-playbook.md](./references/03-prompt-playbook.md) | **阶段 2 必读**：原生 2K 透明底 / `#00FF00` 绿幕 / 原地差分提示词模板 + 人工生图交接写法 |
| [references/04-layer-splitting-tiers.md](./references/04-layer-splitting-tiers.md) | **阶段 2/4 必读**：Tier 1/2/3 部件清单、防穿帮结构设计、历史高频踩坑速查 |
| [references/05-qa-and-blind-review.md](./references/05-qa-and-blind-review.md) | **阶段 3 必读**：L1/L2/L3 三层门禁标准、埋雷校准法、诚实汇报格式 |
| [references/06-special-showcase-and-engine.md](./references/06-special-showcase-and-engine.md) | **阶段 4 按需读**：特殊表现玩法架构与上游 WebGL2 引擎对接注意事项 |
| [scripts/scaffold_workspace.py](./scripts/scaffold_workspace.py) | 阶段 1 一键铺开工作目录与批次任务包 |
| [scripts/qa_l1_check.py](./scripts/qa_l1_check.py) | 阶段 3 确定性 L1 验收脚本 |
| [tools/image_qa_comparator.html](./tools/image_qa_comparator.html) | 阶段 2/3 离线单文件人工验收对比器 |
