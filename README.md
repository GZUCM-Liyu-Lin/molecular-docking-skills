# 全自动分子对接

<p align="center">
  <strong>使用 Agent，一句话完成 Vina 分子对接流程和发表级别出图</strong><br/>
  一个可复用、可分享、可复现实验的自动化分子对接工作流
</p>

<p align="center">
  <a href="./LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-2ea44f"></a>
  <img alt="Platform" src="https://img.shields.io/badge/platform-Windows%20friendly-0078d4">
  <img alt="Workflow" src="https://img.shields.io/badge/workflow-One%20Prompt%20%E2%86%92%20Vina%20%E2%86%92%20PyMOL-orange">
  <img alt="Status" src="https://img.shields.io/badge/status-GitHub%20shareable-success">
</p>

<p align="center">
  <img src="docs/readme_assets/figure_6.jpg" alt="final composite figure" width="860" />
</p>
<p align="center"><sub>Figure. 典型最终展示效果：overview + pocket 双面板复合图。</sub></p>

---

## 项目卖点

- 使用 Agent 一句话触发：自动完成准备、对接、打分解析和发表级别出图。
- 支持端到端流程：输入受体/配体 → 准备 `pdbqt` → Vina 对接 → 自动出图。
- 支持多种输入：`PDB ID`、本地 `PDB`、配体名称、`CID`、`SMILES`、本地配体文件。
- 结果完整可复现：不仅有图片，还保留参数、日志、会话文件和关键中间产物。

> 说明：本项目主要用于提升分子对接操作效率。严谨的分子对接研究应结合文献证据，确认活性口袋与生物学合理性后再做结论。

---

## 仓库内容

```text
molecular-docking-skills/
|-- agents/
|-- assets/
|-- docs/
|   `-- readme_assets/
|       |-- figure_1.jpg
|       |-- figure_2.jpg
|       |-- figure_3.jpg
|       |-- figure_4.jpg
|       |-- figure_5.jpg
|       `-- figure_6.jpg
|-- examples/
|-- references/
|-- scripts/
|-- environment.yml
|-- requirements.txt
|-- SKILL.md
|-- README.md
`-- LICENSE
```

---

## 一图看懂调用方式

<p align="center">
  <img src="docs/readme_assets/figure_1.jpg" alt="agent prompt screenshot" width="760" />
</p>
<p align="center"><sub>Figure 1. 在对话窗口中发出任务，要求返回关键结果文件路径。</sub></p>

建议在提示词中明确要求返回以下文件绝对路径：

- `workflow_summary.json`
- `top1_pose.pdbqt`
- `*.pse` 或 `open_in_pymol.bat`
- `overview.png`
- `pocket.png`
- `composite.tif`

---

## 快速开始

### 1) 安装依赖

优先使用 Conda：

```bash
conda env create -f environment.yml
conda activate molecular-docking-skills
```

或手动安装：

```bash
pip install -r requirements.txt
```

外部工具请额外安装：

- `AutoDock Vina`
- `Open Babel`
- `PyMOL`

### 2) 先做环境检查

```bash
python scripts/check_env.py
```

若 `vina` 未自动识别，在命令中显式传入：

```bash
--vina "C:\path\to\vina.exe"
```

> Windows 下若出现奇怪报错（尤其是 RDKit/Meeko 文件读写），优先将项目目录放在纯英文路径。

### 3) 运行完整对接（示例）

```bash
python scripts/docking_pipeline.py \
  --project-dir C:\work\quercetin_PKM2 \
  --protein-pdb-id 5X1V \
  --ligand-smiles "Oc1cc(O)c2c(=O)cc(-c3ccc(O)c(O)c3)oc2c1" \
  --job-name quercetin \
  --exhaustiveness 16 \
  --vina "C:\path\to\vina.exe"
```

### 4) 仅渲染已有 pose（不重新对接）

```bash
python scripts/render_reference_style.py \
  --protein C:\data\protein_clean.pdb \
  --ligand C:\data\top1_pose.pdbqt \
  --output-dir C:\data\rendered \
  --name top1_pose
```

---

## 全自动 Prompt 模板（中文）

### 模板 A：PDB ID + 配体名称 + 共晶配体定框

```text
请使用 $molecular-docking-skills 完成全自动分子对接：
蛋白：PDB 3Q01；配体：quercetin；对接盒：共晶配体残基 NUT。
请自动完成 Vina 对接与发表级出图，并返回以下文件绝对路径：
workflow_summary.json、top1_pose.pdbqt、*.pse、overview.png、pocket.png、composite.tif。
```

### 模板 B：本地受体 + SMILES + 手工定框

```text
请使用 $molecular-docking-skills 完成全自动分子对接：
蛋白：<本地 PDB 路径>；配体：<SMILES>；对接盒中心：10.5 24.0 -3.1；盒子大小：24 24 24。
请自动完成 Vina 对接与发表级出图，并返回关键结果文件绝对路径。
```

### 模板 C：仅渲染已有 pose

```text
请使用 $molecular-docking-skills 仅执行渲染，不重新对接。
输入文件：protein_clean.pdb + top1_pose.pdbqt。
请输出 overview、pocket、composite 以及 PyMOL 会话文件（*.pse），并返回绝对路径。
```

---

## 标准输出结构（可复现核心）

```text
project/
|-- 01_inputs/
|   |-- protein_raw.pdb
|   `-- ligand_raw.*
|-- 02_prepared/
|   |-- protein_clean.pdb
|   |-- receptor.pdbqt
|   |-- ligand.pdbqt
|   `-- reference_ligand.pdb
|-- 03_docking/
|   |-- docked_poses.pdbqt
|   |-- top1_pose.pdbqt
|   |-- vina.log
|   `-- docking_box.json
|-- 04_visualization/
|   `-- job-name/
|       |-- *_overview.png
|       |-- *_pocket.png
|       |-- *_composite.png
|       |-- *_composite.tif
|       |-- render.pml
|       |-- open_in_pymol.bat
|       `-- *.pse
`-- workflow_summary.json
```

| 文件/目录 | 作用 |
|---|---|
| `01_inputs` | 原始受体和配体输入，便于回溯 |
| `02_prepared` | 清洗后的受体和标准化 `pdbqt` |
| `03_docking` | 对接姿势、打分日志、对接盒参数 |
| `04_visualization` | 图像、PyMOL 脚本、会话文件 |
| `workflow_summary.json` | 任务摘要（输入来源、工具、关键输出路径） |

<p align="center">
  <img src="docs/readme_assets/figure_2.jpg" alt="overview and pocket outputs" width="520" />
</p>
<p align="center"><sub>Figure 2. 自动输出的 overview 与 pocket 图。</sub></p>

---

## 在 PyMOL 做最后 5% 精修

### 1) 打开会话

- 优先打开 `*.pse`
- 没有 `*.pse` 时，使用 `render.pml` 或 `open_in_pymol.bat`

<p align="center">
  <img src="docs/readme_assets/figure_3.jpg" alt="open pse in pymol" width="600" />
</p>
<p align="center"><sub>Figure 3. 选择 PyMOL 打开 `*.pse`。</sub></p>

### 2) 调整视角与标签

核心标准：

- 关键氢键与关键残基清晰
- 标签不遮挡配体
- 颜色语义稳定（蛋白淡紫、配体黄色、关键残基绿色）

常用命令：

```pml
turn y, -10
turn x, 5
zoom (key_residues or ligand), 5.0
hide labels, hbonds
hide labels, label_atoms
```

<p align="center">
  <img src="docs/readme_assets/figure_4.jpg" alt="pocket refinement in pymol" width="760" />
</p>
<p align="center"><sub>Figure 4. 在 PyMOL 中调整 pocket 视角与标签布局。</sub></p>

### 3) 导出高清图

- 建议 `transparent background`
- 建议 `~300 dpi`
- 先导出 PNG，再按需求转 TIFF / 拼版

<p align="center">
  <img src="docs/readme_assets/figure_5.jpg" alt="pymol export settings" width="360" />
</p>
<p align="center"><sub>Figure 5. 导出时推荐透明背景与较高分辨率。</sub></p>

---

## 常见问题

| 问题 | 处理方式 |
|---|---|
| 找不到 `vina` | 把 `vina.exe` 加入 `PATH` 或传 `--vina "C:\path\to\vina.exe"` |
| `mk_prepare_receptor` 报错 | 更换更干净受体，先清理异常链/altloc/残基 |
| 自动口袋不准 | 用 `--reference-ligand-resn` / `--reference-ligand-file` / 手工 `--center --size` |
| PyMOL 一闪而过 | 用 `open_in_pymol.bat` 或在结果目录执行 `pymol render.pml` |
| 中文路径报错 | 优先改到英文路径执行 |
| 标签遮挡 | 旋转视角、隐藏重叠标签、overview/pocket 分别导出后拼图 |

---

## 建议交付清单（最小闭环）

- `protein_clean.pdb`
- `top1_pose.pdbqt`
- `vina.log`
- `workflow_summary.json`
- `*.pse` 或 `render.pml`
- `overview.png`
- `pocket.png`
- `composite.tif`

> 结构文件 + 参数记录 + PyMOL 会话 + 最终图片，这四类文件同时保留，后续才真正可复用。

---

## 安装为 Codex Skill

### Windows PowerShell

```powershell
$target = Join-Path $env:USERPROFILE ".codex\skills\molecular-docking-skills"
New-Item -ItemType Directory -Force -Path $target | Out-Null
Copy-Item -Force .\SKILL.md $target
Copy-Item -Recurse -Force .\agents, .\assets, .\references, .\scripts $target
```

### macOS / Linux

```bash
target="${HOME}/.codex/skills/molecular-docking-skills"
mkdir -p "${target}"
cp SKILL.md "${target}/"
cp -R agents assets references scripts "${target}/"
```

---

## 相关文档

- 安装说明：[`docs/installation.md`](./docs/installation.md)
- 快速开始：[`docs/quickstart.md`](./docs/quickstart.md)
- CLI 参数：[`docs/cli-reference.md`](./docs/cli-reference.md)
- 故障排查：[`docs/troubleshooting.md`](./docs/troubleshooting.md)
- 发布清单：[`docs/github-publishing.md`](./docs/github-publishing.md)
- 工作流参考：[`references/workflow.md`](./references/workflow.md)

---

## License

本项目默认使用 [`MIT License`](./LICENSE)，适合公开分享与二次复用。
