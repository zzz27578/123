# Live2D NB3 DIY Workflow Skill

> 一套基于 AI 图像分层编辑（如 Nano Banana 3）+ 显性目录化人工/半自动协作 + 确定性 L1/L2/L3 验收门禁的 **2.5D 网页 Live2D 角色拆层与魔改工作流 Agent Skill**。

---

## ⚠️ 叠甲声明与开源致谢（先看这里）

1. **底层渲染引擎借用与魔改声明**：
   - 本工作流所配套的零 SDK WebGL2 2.5D 渲染与物理引擎思路，**借用并个人魔改自开源项目 [Misakago/langcore-live2d-studio](https://github.com/Misakago/langcore-live2d-studio)**（其源码采用 **GNU AGPL-3.0** 协议，原仓库角色美术素材采用 **CC BY-NC-ND 4.0** 协议）。
   - **本仓库不搬运、不二次分发上游仓库的 Studio 界面源码，也不包含任何上游或私人的角色立绘与模型资产。** 本仓库仅沉淀并公开我们在个人魔改实践过程中总结出的**通用工程流程、开局资源问卷、提示词规范、目录脚手架脚本与离线图片验收工具**。
   - 如需部署或二开上游 WebGL2 渲染引擎本身，请直接前往原仓库获取源码并严格遵守其 AGPL-3.0 协议。

2. **当前定位（暂时魔改、大部分做着玩的）**：
   - 这套 Skills 源自个人折腾 DIY 桌宠 / 2.5D 看板娘时的反复踩坑与实测复盘，属于**个人向、实验性、大部分做着玩的魔改流程**，不是商业级 Live2D 制作管线，也不承诺“一键全自动零瑕疵”。
   - AI 生图存在随机性，高完成度依赖**明确的母图冻结机制、合理的拆层粒度控制、以及必要时的人工视觉把关**。

3. **我们这套方案能做到的程度 vs 做不到的边界**：

| 维度 | ✅ 本方案可以稳定做到 | ❌ 本方案目前做不到 / 很吃力 |
|---|---|---|
| **画质与风格保真** | 2K 原生分辨率分部件重绘，头身清晰度统一；保持原画画风与五官比例不跑偏 | 无法替代画师从零做精细工业级 PSD 分层原画 |
| **面部灵动度** | 唯一纯净素脸 + 独立眼白/虹膜/高光（果冻眼随鼠标转动）+ 独立前刘海（0 幽灵眉）+ 多套表情状态切换 + 眨眼/口型基础联动 | 无法达到官方 Live2D Cubism SDK 专业绑定师手调的极致 XY 大角度 3D 扭头立体透视 |
| **头发与服饰物理** | 前刘海、左右侧发、实心后发、呆毛/配饰、裙摆/袖子多段耦合弹簧物理摆动；支持多套服装共享头部结构切换 | 复杂多层飘带互穿、真实布料褶皱解算、大幅度全身肢体骨骼动画 |
| **交互与展示形态** | 浏览器本地 WebGL2 60fps 渲染、鼠标追踪、多区域点击/情绪状态机、待机表情循环、透明窗口桌面宠物（Desktop Pet）模式、本地摄像头面捕接入（依上游引擎） | 导出标准商业 `.moc3` 文件直接导入 VTube Studio（本方案是浏览器 WebGL2 路线，非 Cubism 私有格式） |
| **制作成本与门槛** | 无需购买/学习专业绑定软件，单人配合 AI 工具 + 本 Skill 即可按步骤组装出可玩度很高的 2.5D 互动角色 | 并非“一句话全自动生成完美模型”——拆得越细越需要分批校验与人工验收 |

---

## ✨ 这套 Skill 解决了什么痛点？

很多人在让 AI 帮自己拆图做 2.5D Live2D 时，往往会踩进这些坑：
- **闭门造车**：AI 自己在临时目录里一通硬裁、连环改图，用户完全看不到中间素材，最后成品糊成马赛克、眉毛被切、肩膀裂开。
- **盲目开干**：不问用户有没有生图额度、要不要自己审图、打算拆多细，上来就按 40+ 层重工业标准硬跑，跑到一半额度耗尽或直接降质崩盘。
- **提示词翻车**：一次性连出 4+ 张导致第 2–4 张清晰度断崖暴跌；后发提示词写成“中间抠成透明”导致转头露大黑洞；前刘海把眉毛一起画死导致出现“幽灵双眉”；白底抠浅色头发边缘全是白边毛刺。
- **自审自判幻觉**：修图 Agent 自己写几个脚本断言就喊“100% 完美修复”，换个深色背景或动起来全是穿帮。

本 Skill 通过以下 5 项机制根治上述问题：
1. **强制开局资源盘点（先问再推步骤）**：开工前必问 6 项核心问题（Agent 额度、网页端生图能力、人工审核偏好、拆层档位、预期边界对齐、特殊表现需求），根据你的实际资源推荐最省心、最稳的执行路线。
2. **显性铺开工作目录（拒绝闭门造车）**：提供一键目录脚手架 `scaffold_workspace.py`，把冻结母图、分批生图任务包（同目录放好对应参考图 + 可直接复制的提示词）、人工验收区、纯函数构建输出彻底铺开，每一步素材都清晰可见。
3. **双轨透明底策略 + 实战提示词宝典**：首选 **原生 2K 透明底直出**（锁定 1:1 画幅坐标、单批严控 2–3 张）；若工具不支持真透明通道，自动切换 **动态采样 `#00FF00` 纯绿幕 + 深色描线保护 + VFX 去绿溢** 降级方案，以及 **脸内原地差分**。
4. **单向纯函数构建铁律**：源图永远只读，唯一构建脚本单向输出成品目录，严禁脚本反读成品再原地覆盖（杜绝越修越糊）。
5. **L1 + L2 + L3 三层质量验收**：附带确定性 Python 检查脚本（`qa_l1_check.py`）、隔离盲审与埋雷校准协议、以及开箱即用的**离线单文件自由图片验收对比器**（`image_qa_comparator.html`）。

---

## 📁 仓库结构

```text
.
├── README.md                                                     # 本说明与叠甲声明
├── LICENSE                                                       # MIT（本仓库自研文档与工具）
└── .agents/
    └── skills/
        └── live2d-nb3-diy-workflow/                              # 可直接挂载的 Agent Skill 目录
            ├── SKILL.md                                          # Skill 入口：开局问卷 + 全流程总控
            ├── references/
            │   ├── 01-intake-and-capability-matrix.md            # 6 项资源盘点问卷、路线推荐矩阵与能力边界
            │   ├── 02-workspace-and-folder-layout.md             # 显性文件夹结构、任务包规范与单向构建铁律
            │   ├── 03-prompt-playbook.md                         # 透明底直出 / 绿幕降级 / 人工生图提示词模板库
            │   ├── 04-layer-splitting-tiers.md                   # 轻度/标准/深度三档拆层清单与防穿帮构造准则
            │   ├── 05-qa-and-blind-review.md                     # L1硬门禁 + L2盲审埋雷 + L3人工终审与诚实汇报
            │   └── 06-special-showcase-and-engine.md             # 特殊表现玩法（状态机/换装/桌宠）与上游引擎对接
            ├── scripts/
            │   ├── scaffold_workspace.py                         # 一键铺开素材目录、分批任务包与 manifest 模板
            │   └── qa_l1_check.py                                # 通用 L1 自动化图片验收脚本（PIL + numpy + scipy）
            └── tools/
                └── image_qa_comparator.html                      # 离线单文件验收对比器（拖拽/固定/瞬切/热力图/绿幕试抠）
```

---

## 🚀 如何使用

### 1. 安装 Skill 到你的 AI 编程环境
将 `.agents/skills/live2d-nb3-diy-workflow/` 复制到：
- **项目级**（推荐，随项目共享）：`<你的项目根目录>/.agents/skills/live2d-nb3-diy-workflow/`
- **全局级（Antigravity）**：`~/.gemini/config/skills/live2d-nb3-diy-workflow/`
- **Claude Code / Cursor / Codex 等**：复制到对应工具的 `skills/` 目录或直接让 Agent 读取 `SKILL.md`。

### 2. 对 Agent 说一句即可启动
> “我想用 `live2d-nb3-diy-workflow` 给我的角色立绘做一套 2.5D Live2D 拆层与互动模型，先按流程问我资源情况并推荐方案。”

Agent 会先向你询问当前可用的生图工具/额度、审图偏好、拆层档位和特殊表现需求，再帮你铺开工作目录并生成对应步骤。

### 3. 独立使用离线验收对比器
直接用浏览器双击打开：
[`.agents/skills/live2d-nb3-diy-workflow/tools/image_qa_comparator.html`](./.agents/skills/live2d-nb3-diy-workflow/tools/image_qa_comparator.html)
- 拖入母图（左 A）与生成图（右 B），点击「固定」锁住母图后可连续拖入候选图逐张秒审；
- 支持 **滑动分界 / 半透明叠底 / 空格键闪烁瞬切 / 实时差异热力图 / 并排同步**；
- 支持 **白 / 黑 / 洋红 / 棋盘 / 中灰** 五色切换查边缘白边与暗边，并内置一键绿幕试抠预览。

### 4. 一键铺开工作目录与运行 L1 检查
```bash
# 需要 Python 3.9+（L1 检查脚本需安装 pillow numpy scipy）
pip install pillow numpy scipy

# 1) 在你的项目目录中一键铺开可视化素材文件夹与任务包结构（支持 tier1 / tier2 / tier3）
python .agents/skills/live2d-nb3-diy-workflow/scripts/scaffold_workspace.py --root ./my-live2d-project --tier tier2 --mode transparent

# 2) 对单张或整批生成图运行 L1 确定性检查（分辨率 / 真透明通道 / 假棋盘格检测 / 对齐残差 / 绿溢与白边）
python .agents/skills/live2d-nb3-diy-workflow/scripts/qa_l1_check.py --candidate path/to/generated.png --master path/to/master.png
```

---

## 📄 License

- 本仓库内原创编写的 Skill 文档、提示词模板、脚手架脚本、L1 检查脚本与离线 HTML 验收对比器采用 **MIT License** 开源（见 [`LICENSE`](./LICENSE)）。
- 再次提醒：本流程所配合参考的零 SDK WebGL2 渲染引擎原型来自 **[Misakago/langcore-live2d-studio](https://github.com/Misakago/langcore-live2d-studio)**，使用该引擎源码时请遵守其 **GNU AGPL-3.0** 许可协议。
