#!/usr/bin/env python3
"""
Scaffold a transparent, non-black-box workspace directory structure for the
Live2D NB3 DIY Workflow Skill.

Creates explicit folders for raw inputs, frozen masters, batch prompt packs
(strictly 2-3 images per batch), human QA review (including the standalone
offline HTML comparator), build manifest, and pure runtime output.

Usage:
    python scaffold_workspace.py --root ./my-character-live2d --tier tier2 --mode transparent
"""

from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path


BATCH_PLANS = {
    "tier1": [
        (
            "01_头部母图与基础表情",
            "2–3 张",
            "2K 头部高清母图（先冻结确认）+ 闭眼 + 开口说话 / 1 个常用表情",
            "无前置依赖；母图确认冻结后再生成同批次或下一批差分。",
        ),
        (
            "02_基础前刘海与实心后发",
            "2 张",
            "独立前刘海（0 幽灵眉）+ 完整实心后发（中心严禁挖空）",
            "依赖 01 中确认后的冻结母图。",
        ),
    ],
    "tier2": [
        (
            "01_纯净素脸与核心表情母图",
            "2 张",
            "纯净底层素脸 (face_base，无发无眉眼嘴) + 1 个核心补充表情",
            "使用已冻结的 2K 头部母图；最先执行。",
        ),
        (
            "02_独立前刘海与果冻眼核心",
            "3 张",
            "纯前刘海 (0 幽灵眉、无重复颊发) + 无高光补顶双虹膜 + 独立果冻高光层",
            "可与其他批次并行，依赖冻结 2K 头部母图。",
        ),
        (
            "03_无刘海纯眼白表情包A",
            "3 张",
            "默认 / 开心 / 困倦 等 3 个表情的“无刘海 + 纯眼白 + 完整眉毛”底座",
            "不同表情图按段落逐张配对应参考图生成，锁定 0px 对齐。",
        ),
        (
            "04_无刘海纯眼白表情包B",
            "2–3 张",
            "害羞 / 生气 / 委屈 等剩余表情的“无刘海 + 纯眼白 + 完整眉毛”底座",
            "若包含 01 新生成的表情，则该单张依赖 01 完成。",
        ),
        (
            "05_侧发与实心完整长后发",
            "2–3 张",
            "左右独立贴脸侧发 + 完整实心后发（中心全填实、0 挖空、0 肩外双线）",
            "分别配对应 1:1 裁切参考框图逐张生成。",
        ),
        (
            "06_躯干双袖与下装2K拆分",
            "3 张",
            "2K 躯干主体（补全遮挡布料）+ 2K 双臂/双袖（肩窝垫底）+ 2K 下装/腿部",
            "分别配对应 1:1 局部参考框图逐张生成，消除头清身糊。",
        ),
    ],
    "tier3": [
        (
            "01_纯净素脸与核心表情母图",
            "2 张",
            "纯净底层素脸 (face_base) + 核心补充情绪母图",
            "最先执行，供后续纯眼白拆分使用。",
        ),
        (
            "02_独立前刘海与果冻眼核心",
            "3 张",
            "纯前刘海 (0 幽灵眉) + 无高光补顶双虹膜 + 独立果冻高光层",
            "独立批次。",
        ),
        (
            "03_无刘海纯眼白表情包A",
            "3 张",
            "表情组 A（3 张无刘海纯眼白 + 完整眉毛）",
            "按对应参考图分段逐张生成。",
        ),
        (
            "04_无刘海纯眼白表情包B",
            "3 张",
            "表情组 B（3 张无刘海纯眼白 + 完整眉毛）",
            "按对应参考图分段逐张生成。",
        ),
        (
            "05_无刘海纯眼白表情包C",
            "2–3 张",
            "表情组 C（含依赖 01 的扩展表情）",
            "依赖 01 中的新表情母图。",
        ),
        (
            "06_头饰帽子与独立物理配饰",
            "2–3 张",
            "独立帽子/头饰前片 + 实心后衬 + 独立发饰/挂件/呆毛",
            "独立批次。",
        ),
        (
            "07_多形态侧发与实心长后发",
            "3 张",
            "形态 A 侧发 + 形态 B 侧发 + 通用完整实心长后发（0 挖空）",
            "按各自 1:1 裁切参考框逐张生成。",
        ),
        (
            "08_服装A_躯干双袖与下装2K",
            "3 张",
            "主服装 2K 躯干 + 2K 双袖双手 + 2K 下装/裙摆",
            "独立批次。",
        ),
        (
            "09_服装B_主体与共享肢体2K",
            "3 张",
            "多套共用 2K 通用手臂（肩窝向内垫底）+ 服装 B 2K 躯干 + 通用腿部 2K",
            "独立批次。",
        ),
        (
            "10_服装C_上下半身2K拆分",
            "2 张",
            "扩展服装 C 的 2K 上半身 + 2K 下半身/腿部",
            "按实际换装套数增减本批或追加 11_ 批次。",
        ),
    ],
}


def build_overview_text(tier: str, mode: str, batches: list[tuple[str, str, str, str]]) -> str:
    mode_label = (
        "原生 2K 透明底直出（Alpha RGBA，严禁白底/黑底/绿幕/假棋盘格）"
        if mode == "transparent"
        else "纯平 #00FF00 绿幕降级（外轮廓用绿幕 + 脸内微差分原地改图）"
    )
    lines = [
        f"=== Live2D 2.5D 分层素材生成总览（档位: {tier.upper()}）===",
        f"生图背景策略：{mode_label}",
        "",
        "【防废片与协作铁律】",
        f"1. 本目录共铺开 {len(batches)} 个独立批次文件夹，每个批次严格控制在 2–3 张图。",
        "2. 每个文件夹内会放好本批必需的【参考图_*】与【提示词_直接复制.txt】，无需跨目录找图。",
        "3. 建议每切换一个文件夹就新开一个生图对话窗口，避免长对话连续出图导致降分辨率或画风漂移。",
        "4. 若同一文件夹含多张不同参考图，请严格按【图 1 / 图 2 / 图 3】对应上传参考图逐张出图，锁定 0px 对齐。",
        "5. 生成完成的图片（.png / .webp）直接拖回各自对应的文件夹即可，不用改名。完成后通知 Agent 启动 L1 + L2 盲审。",
        "",
        "【批次文件夹清单】",
    ]
    for folder, count, summary, dep in batches:
        lines.append(f"- {folder} ({count}): {summary}")
        lines.append(f"    依赖说明: {dep}")
    lines.append("")
    return "\n".join(lines)


def build_batch_prompt_placeholder(folder: str, count: str, summary: str, dep: str, mode: str) -> str:
    bg_rule = (
        "严格输出真正透明背景（Alpha 透明底，严禁白底、黑底、绿幕或假棋盘格）。"
        if mode == "transparent"
        else "背景统一使用完全均匀纯平的色度绿幕 #00FF00（无阴影、无渐变、无地面、无棋盘格；严禁留白底）。"
    )
    return "\n".join(
        [
            f"=== {folder}（本批计划 {count}）===",
            f"【本批目标】：{summary}",
            f"【依赖说明】：{dep}",
            "【上传参考图】：请由 Agent 将冻结母图 / 1:1 裁切参考框图直接复制到本目录后在此注明文件名。",
            "【生成完成后】：直接将生成的图片拖回本文件夹即可，无需改名。",
            "",
            "----------------------------------------------------------------------",
            "提示词草稿区（由 Agent 根据当前角色客观外貌填充为可直接复制的最终文本）：",
            "----------------------------------------------------------------------",
            f"请基于本目录参考图生成对应部件图，每张均为 1:1 正方形、原生 2K（2048×2048）以上极清分辨率，{bg_rule}",
            "保持画幅、构图、比例、线条粗细与画风与参考图 100% 像素级重合，严禁平移、缩放或居中重排。",
            "",
            "- 图 1（<部件名>）：<正向保留要求 + 负向必须彻底删除的相邻部件清单>",
            "- 图 2（<部件名>）：<正向保留要求 + 负向必须彻底删除的相邻部件清单>",
            "",
        ]
    )


def scaffold(root: Path, tier: str, mode: str) -> None:
    batches = BATCH_PLANS[tier]

    dirs = [
        root / "00_raw_inputs",
        root / "01_frozen_masters" / "crop_boxes",
        root / "02_generation_batches",
        root / "03_qa_review" / "l1_reports",
        root / "03_qa_review" / "l2_blind_sheets",
        root / "03_qa_review" / "rejected_archive",
        root / "04_build_pipeline",
        root / "05_runtime_output" / "model",
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)

    raw_readme = root / "00_raw_inputs" / "README.txt"
    if not raw_readme.exists():
        raw_readme.write_text(
            "请把你的原始角色素材放入本目录（本目录始终只读，脚本绝不会修改原图）：\n"
            "1. 必选：1 张清晰正面站姿基准立绘（建议分辨率 >= 1024px，对称自然 A-pose / 站姿最佳）。\n"
            "2. 可选：已有表情参考图、额外服装立绘、配饰细节图。\n",
            encoding="utf-8",
        )

    overview_path = root / "02_generation_batches" / "00_总览与生成顺序说明.txt"
    overview_path.write_text(build_overview_text(tier, mode, batches), encoding="utf-8")

    for folder, count, summary, dep in batches:
        bdir = root / "02_generation_batches" / folder
        bdir.mkdir(parents=True, exist_ok=True)
        pfile = bdir / "提示词_直接复制.txt"
        if not pfile.exists():
            pfile.write_text(
                build_batch_prompt_placeholder(folder, count, summary, dep, mode),
                encoding="utf-8",
            )

    # Copy standalone offline HTML comparator if present next to this skill
    skill_root = Path(__file__).resolve().parent.parent
    comparator_src = skill_root / "tools" / "image_qa_comparator.html"
    comparator_dst = root / "03_qa_review" / "image_qa_comparator.html"
    if comparator_src.exists() and not comparator_dst.exists():
        shutil.copy2(comparator_src, comparator_dst)

    # Initialize manifest.json if absent
    manifest_path = root / "04_build_pipeline" / "manifest.json"
    if not manifest_path.exists():
        manifest = {
            "schema_version": "1.0",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "project_tier": tier,
            "background_mode": mode,
            "masters": {
                "full_front": {"path": "", "width": 0, "height": 0, "sha256": ""},
                "head_2k": {
                    "path": "",
                    "width": 0,
                    "height": 0,
                    "source_crop_box": [],
                    "sha256": "",
                },
            },
            "semantic_rois": {},
            "batches": [folder for folder, _, _, _ in batches],
            "verified_assets": [],
        }
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    print(f"[OK] Workspace scaffolded at: {root.resolve()}")
    print(f"     Tier: {tier} | Mode: {mode} | Batches: {len(batches)}")
    if comparator_dst.exists():
        print(f"     Offline QA comparator ready: {comparator_dst}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Scaffold visible folders and batch prompt packs for Live2D NB3 DIY workflow."
    )
    parser.add_argument(
        "--root",
        type=Path,
        required=True,
        help="Target project directory to initialize.",
    )
    parser.add_argument(
        "--tier",
        choices=["tier1", "tier2", "tier3"],
        default="tier2",
        help="Layer-splitting depth tier (default: tier2).",
    )
    parser.add_argument(
        "--mode",
        choices=["transparent", "greenscreen"],
        default="transparent",
        help="Primary background strategy (default: transparent).",
    )
    args = parser.parse_args()
    scaffold(args.root, args.tier, args.mode)


if __name__ == "__main__":
    main()
