# 阶段 1：显性工作目录铺设与“防闭门造车”规范

> **为什么必须先铺开文件夹？**
> 过去最容易翻车的做法，是 Agent 把图生在临时目录里、用脚本悄悄切几刀直接塞进 `public/`，用户连素材长什么样、提示词怎么写的、哪张糊了都看不到。**把目录铺开在明面上，让每一张参考图、每一份提示词、每一批原图、每一份验收单各就各位，是从源头根治返工的第一步。**

---

## 一、标准项目目录树

使用 `scripts/scaffold_workspace.py` 一键生成以下显性目录结构：

```text
<project-root>/
├── 00_raw_inputs/                         # [只读] 用户提供的原始设定图、正面基准立绘、额外服装/表情参考
│   └── README.txt                         # 说明该放什么图、建议分辨率
├── 01_frozen_masters/                     # [只读] 经用户确认后冻结的母图与标准裁切参考框
│   ├── master_full_front.png              # 冻结全身正面母图
│   ├── master_head_2k.png                 # 冻结 2K 头部高清母图（所有脸部部件的唯一源头）
│   └── crop_boxes/                        # 供 2K 分部件直出使用的 1:1 正方形锁定框参考图（头/侧发/躯干/袖子/下装等）
├── 02_generation_batches/                 # [只读归档] 按 2–3 张/批铺开的生图任务包（人工 & Agent 共用）
│   ├── 00_总览与生成顺序说明.txt           # 写明批次清单、唯一先后依赖、生成放回规则
│   ├── 01_素脸与核心表情/
│   │   ├── 参考图_头部2K母版.png           # 本批必需参考图直接复制到此目录！
│   │   └── 提示词_直接复制.txt             # 开箱即用提示词，生成图直接拖回本目录（不用改名）
│   ├── 02_独立前刘海与果冻眼核心/
│   ├── 03_无刘海纯眼白表情包A/
│   ├── 04_侧发与实心长后发/
│   ├── 05_躯干双袖与下装2K拆分/            # Tier 2/3 按需生成
│   └── ...                                # Tier 3 多服装/特殊配饰独立分包
├── 03_qa_review/                          # 验收中心（用户一眼可查）
│   ├── image_qa_comparator.html           # 离线单文件验收对比器（双击即用）
│   ├── l1_reports/                        # L1 自动检查脚本生成的 JSON/Markdown 数值报告
│   ├── l2_blind_sheets/                   # 供 L2 盲审用的 1:1 黑/白/洋红三底切片与差异热力图
│   └── rejected_archive/                  # 淘汰废图归档（不删留痕，防止重复踩坑；严禁进入构建）
├── 04_build_pipeline/                     # 唯一构建入口与元信息
│   ├── manifest.json                      # 记录冻结母图、裁切框坐标、语义 ROI、已验合格原图映射与哈希
│   └── build_character.py                 # 唯一单向纯函数构建脚本（仅读 01/02，仅写 05）
└── 05_runtime_output/                     # [纯产物] 构建输出的最终分层 PNG/WebP 与 rig.json
    └── model/                             # 可直接挂载到 WebGL2 渲染器的规范资产包
```

---

## 二、批次任务包“同目录自包含”原则（极大幅降低人工成本）

无论是由用户自己在网页端生图，还是由 Agent 分批调用 `image-generator`，`02_generation_batches/` 下的每一个批次文件夹都必须满足以下 4 条规范：

1. **参考图就地复制**：把本批要用到的冻结母图或 1:1 裁切框图**直接复制一份放进该批次文件夹**，并清晰命名（如 `参考图1_头部2K母版.png`、`参考图2_躯干框_900.png`）。绝对不要让用户去 5 层深的目录里翻找对应参考图！
2. **每包严控 2–3 张**：
   - 实测同一轮对话要求连续生成 4 张以上时，AI 图像模型极易从第 2 张起出现分辨率塌陷（清晰度跌至母图 5%–23%）。
   - 若某类素材共 6 张，拆成 `03_表情包A (3张)` 和 `04_表情包B (3张)` 两个独立文件夹，提示用户每换一个文件夹就新开一个生图对话窗口。
3. **写死依赖关系，解除无谓串行**：
   - 在 `00_总览与生成顺序说明.txt` 中明确标出“哪些批次之间存在先后依赖（例如必须先拿到某新表情母图，再做它的去刘海纯眼白版），其余所有批次完全独立、可任意顺序生成”。
4. **“拖回即验收，无需重命名”**：
   - 网页端下载的文件名常是随机 UUID（如 `a1b2c3d4-xxxx.webp`）。告诉用户**直接丢回对应的批次文件夹即可，不用手动改名**。
   - Agent 回收时通过读取该目录下的新文件，结合视觉/L1 特征确认每张图对应的部件槽位，并将核验通过的文件路径和 SHA-256 哈希写入 `04_build_pipeline/manifest.json`。

---

## 三、单向纯函数构建与版本控制铁律

### 1. 数据流绝对单向
```text
[00_raw_inputs] ─(人工/AI校准冻结)─▶ [01_frozen_masters]
                                           │
                                           ▼ (单步分支出图，严禁连环改图)
                                  [02_generation_batches]
                                           │
                                           ▼ (L1硬门禁 + L2盲审 + L3对比器)
                                  [04_build_pipeline/manifest.json]
                                           │
                                           ▼ (唯一纯函数构建脚本，预乘单次缩放)
                                  [05_runtime_output/model/]
```
- **严禁原地修补**：绝对不允许写“读 `05_runtime_output/` 里的图修一刀再覆盖写回 `05_runtime_output/`”的补丁脚本！只要跑两次就会叠两次重采样与腐蚀，越修越脏。
- **幂等性要求**：连续运行 `build_character.py` 两次，产出的全部图片与 `rig.json` 必须字节级哈希 100% 一致。

### 2. Git 快照与上下文卫生
- 在修改构建脚本或前端渲染器前，先在工程仓库做一次安全快照提交（`git commit` / `git tag`），切勿带着大量未提交脏文件直接覆盖回滚。
- 长时间拆层与验收会导致对话上下文膨胀（超过 70% 或 ~150k tokens 后模型视觉审查注意力会明显下降）；建议**每完成一个大阶段（如母图冻结、脸部完结、身体完结）就整理进度并 `/compact` 或开新会话接力**。
- **大图不进主会话**：批量视觉审查交给独立的 L2 只读子代理，主会话只接收文字结论和数值表，防止主会话上下文被图片撑爆。

---

## 四、`manifest.json` 最小推荐结构

`04_build_pipeline/manifest.json` 是全流程的唯一事实源（Single Source of Truth），建议记录以下字段：

```json
{
  "schema_version": "1.0",
  "project_tier": "tier2",
  "background_mode": "transparent",
  "masters": {
    "full_front": {
      "path": "01_frozen_masters/master_full_front.png",
      "width": 1536,
      "height": 2048,
      "sha256": "<hash>"
    },
    "head_2k": {
      "path": "01_frozen_masters/master_head_2k.png",
      "width": 2048,
      "height": 2048,
      "source_crop_box": [256, 64, 1280, 1088],
      "sha256": "<hash>"
    }
  },
  "semantic_rois": {
    "head_2k": {
      "eyes": [520, 820, 1520, 1180],
      "brows": [500, 680, 1540, 860],
      "mouth": [820, 1260, 1230, 1460],
      "forehead": [540, 420, 1500, 820]
    }
  },
  "verified_assets": [
    {
      "slot": "face_base",
      "batch": "01_素脸与核心表情",
      "file": "02_generation_batches/01_素脸与核心表情/<generated_file>.png",
      "master_ref": "head_2k",
      "mode": "transparent",
      "l1_shift_px": 0.12,
      "l1_status": "PASS",
      "l2_status": "PASS",
      "l3_approved": true
    }
  ]
}
```
> **说明**：全项目唯一允许写死坐标的地方，就是 `manifest.json` 里基于母图定义一次的 `source_crop_box` 和 `semantic_rois`；**严禁在构建脚本里为某次抠图失误手写零散缺陷补丁坐标**。
