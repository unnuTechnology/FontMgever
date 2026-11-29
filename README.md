![FontMgever](images/Poster.svg)

<div align="center">

# FontMgever

> <sub>/fɒnt 'mʌŋ evər</sub>

> Ex binis fontibus, una familia.
>
> 拉丁为骨，汉字为魂；两源既合，乃成一家。

**用一份 TOML，把 CJK 字库与西文字库合成为一个字体家族——解析上游 Release、冻结 OpenType feature、合并、命名、hinting、校验、打包与发布，全程可复现。**

[![GitHub commit activity](https://img.shields.io/github/commit-activity/t/unnuTechnology/FontMgever?style=for-the-badge&label=%E6%80%BB%20COMMIT)](https://github.com/unnuTechnology/FontMgever/graphs/commit-activity)
[![GitHub contributors](https://img.shields.io/github/contributors-anon/unnuTechnology/FontMgever?style=for-the-badge&label=%E8%B4%A1%E7%8C%AE%E8%80%85%E6%95%B0)](https://github.com/unnuTechnology/FontMgever/graphs/contributors)
[![GitHub Release](https://img.shields.io/github/v/release/unnuTechnology/FontMgever?sort=date&display_name=release&style=for-the-badge&label=%E6%9C%80%E6%96%B0%20RELEASE)](https://github.com/unnuTechnology/FontMgever/releases)
[![GitHub Pre-Release](https://img.shields.io/github/v/release/unnuTechnology/FontMgever?include_prereleases&sort=date&display_name=release&style=for-the-badge&label=%E6%9C%80%E6%96%B0%20PRE-RELEASE)](https://github.com/unnuTechnology/FontMgever/releases)
[![GitHub top language](https://img.shields.io/github/languages/top/unnuTechnology/FontMgever?style=for-the-badge&label=%E6%9C%80%E5%B8%B8%E7%94%A8%E8%AF%AD%E8%A8%80)](https://github.com/unnuTechnology/FontMgever)
[![GitHub Downloads](https://img.shields.io/github/downloads/unnuTechnology/FontMgever/total?style=for-the-badge&label=%E6%80%BB%E4%B8%8B%E8%BD%BD%E9%87%8F)](https://github.com/unnuTechnology/FontMgever/releases)
[![GitHub Issues](https://img.shields.io/github/issues/unnuTechnology/FontMgever?style=for-the-badge&label=ISSUES)](https://github.com/unnuTechnology/FontMgever/issues)
[![GitHub Pull Requests](https://img.shields.io/github/issues-pr/unnuTechnology/FontMgever?style=for-the-badge&label=PRs)](https://github.com/unnuTechnology/FontMgever/pulls)
[![GitHub License](https://img.shields.io/github/license/unnuTechnology/FontMgever?style=for-the-badge&label=%E8%AE%B8%E5%8F%AF)](https://github.com/unnuTechnology/FontMgever/blob/main/LICENSE)
[![GitHub forks](https://img.shields.io/github/forks/unnuTechnology/FontMgever?style=for-the-badge&label=FORK%20%E6%95%B0)](https://github.com/unnuTechnology/FontMgever/forks)
[![GitHub Repo stars](https://img.shields.io/github/stars/unnuTechnology/FontMgever?style=for-the-badge&label=STAR%20%E6%95%B0)](https://github.com/unnuTechnology/FontMgever/stargazers)

</div>

## 📚 关于

FontMgever 是一个 **config-driven 的字体合成模板**。它把「CJK 字库打底、西文字库补拉丁」的流程整理成一条可测试的流水线：读取一份 TOML，解析多个上游仓库的最新 Release，下载并校验压缩包，按码位切分、冻结 feature、合并、应用 UI / Mono 变体、重写 name / OS/2、可选 hinting、硬校验，最后为每个 base × override 组合打出各变体的 Unhinted / Hinted 7z 并发布到 GitHub Release。

它要解决的是「合一次字体，就要写一次脚本」的问题。以 Sarasa Gothic、JetBrains Maple Mono 为代表的合成字体，构建逻辑往往与字体身份耦合得很深：换一款上游，就得改构建脚本、feature 列表、命名与度量代码。FontMgever 把这些决定全部收进配置——换字体时只改 `[[sources]]` 与少量参数，`freeze`、`hinting`、`package`、`release` 原样复用。

- **目标用户**：想用自己的 CJK 字库搭配心仪西文字体、又不想维护一套构建脚本的人；想研究 Sarasa 式合成流程、希望有一条可离线回归的参考实现的人。
- **非目标用户**：想要图形界面、不想读配置的人；需要可变字体、TTC、斜体或等宽变体的人；需要 Sarasa 级别 CJK 专用 hinting 的人（见[路线图](#-路线图)中的「暂不支持」）。

本仓库**不附带字体**：`configs/font-fusion.toml` 只是一份可复制的骨架，所有字体相关值都写成 `[填写 ...]`。推荐用 [unnuTechnology/FontMgeverTemplate](https://github.com/unnuTechnology/FontMgeverTemplate) 的 **Use this template** 创建独立字体仓库，再把 FontMgever 作为 git submodule 引入；不要再 clone 本仓库后直接修改它的配置。真实项目示例见 [unnuTechnology/SumitsugiFont](https://github.com/unnuTechnology/SumitsugiFont)。项目暂未提供在线试用。

## ✨ 特点

- **一份 TOML = 一次合成。** 代码里没有具体字体名。上游仓库、资产名、成员模式、字重映射、冻结列表、码位区间、命名、度量、校验阈值，全部在配置里。
- **多 Base × 多 Override。** 可同时配置多个 CJK 基底与多个拉丁/补充字体，自动生成所有组合（也可用 `[[combos]]` 显式挑选）；每个组合能分别指定要构建的风格变体，Release 一次输出全部套装。
- **UI / Mono 变体。** 参考 Sarasa UI：UI 变体削减引号两侧边距并收紧行距；Mono 变体把英文/符号强制为 CJK 字宽的一半（严格 2:1），适合中英等宽合并。两者只改度量与轮廓，不改变 feature 冻结结果。
- **自动跟随上游。** `watch-upstream` 每小时比对 `tag + asset size + sha256`；`sources.asset` 支持正则匹配带版本号的 Release 资产名，冲突时直接报错；有变化才提交 `state/upstream.json` 并派发构建，没有变化不会产生空提交。上游「重传同名 asset」也能被发现。
- **冻结是显式动作，不是口号。** `bake` 把单替换写进 `cmap` 并删除 feature；`promote` 保留 lookup 但改挂到 `rlig`；`drop` 直接移除。`bake` 遇到连字/上下文替换会**报错**，不会「以为冻了其实没冻」。
- **按真实 cmap 交集切分。** 只有 override 真有的码位才从西文取；override 缺制表符、缺箭头时，base 的字形会保留，不会出现「区间写了但字没了」的空洞。
- **UPEM 以 base 为准。** override 自动缩放（例如 2048 → 1000），且发生在 subset 之前，`hmtx` / `glyf` / `OS/2` 保持一致。
- **Unhinted 先出，Hinted 是副本。** 输入先剥掉上游 hint；成品永远是 Unhinted，需要时再对副本跑 `ttfautohint`，两套同名发布。
- **验证是发布门槛。** `verify` 抛异常而不是打印警告：名称、字重、UPEM、必需字符、冻结结果、等宽数字、hint 状态、体积，任一项失败 release job 就不会执行。
- **离线可回归。** `tests/conftest.py` 用 fontTools 现造两个小字体，33 个测试不联网就能跑完 freeze → subset → merge → variant → naming → verify。
- **CI 按组合 × 变体 × 字重拆 matrix。** 失败只重跑对应条目；上游压缩包通过 `actions/cache` 共享，避免重复下载。

## 🚀 快速开始

> **最快路径：** 打开 [FontMgeverTemplate](https://github.com/unnuTechnology/FontMgeverTemplate)，点 **Use this template** 创建你的字体仓库。子模块、`pyproject.toml` 与 Actions 已经接好，只需要填写 `configs/font-fusion.toml`。模板仓库刻意不带文档，文档都在本仓库。
>
> 已有字体仓库、想手动接入时，按下面的命令操作；完整步骤见[使用指南](docs/quickstart.md)，真实项目示例见 [SumitsugiFont](https://github.com/unnuTechnology/SumitsugiFont)。

```bash
# 1. 在你的字体仓库中引入引擎
git submodule add https://github.com/unnuTechnology/FontMgever.git vendor/FontMgever

# 2. 复制配置骨架，改成你的字体
mkdir -p configs
cp vendor/FontMgever/configs/font-fusion.toml configs/font-fusion.toml
```

你的 `pyproject.toml` 需要从子模块发现包，并把测试指过去：

```toml
[tool.setuptools.packages.find]
where = ["vendor/FontMgever/src"]

[tool.pytest.ini_options]
testpaths = ["vendor/FontMgever/tests"]
```

GitHub Actions 的 checkout 也要带上子模块：

```yaml
- uses: actions/checkout@v4
  with:
    submodules: recursive
```

安装并确认环境：

```bash
uv sync --extra test
fontmgever doctor
```

先把上游解析跑通，再做冒烟构建和全量打包：

```bash
fontmgever plan --config configs/font-fusion.toml
fontmgever build --config configs/font-fusion.toml --weights Regular --hinting unhinted
fontmgever build --config configs/font-fusion.toml --package
```

引擎更新只需移动子模块指针：

```bash
git submodule update --remote vendor/FontMgever
```

产物结构、各命令参数与离线构建方式见[使用指南](docs/quickstart.md#3-基本使用)。

> [!WARNING]
>
> 从 Releases 下载 7z 包后，请对照 Release Notes 表格中的 SHA-256 核对，再安装任何字体文件。

## 📋 路线图

### 已完成

- [X] 一份 TOML 描述一次合成，代码中不出现具体字体名
- [X] 多 Base × 多 Override 自动组合，支持显式 `[[combos]]` 与逐组合变体
- [X] UI 变体（削减引号边距、收紧行距）与 Mono 变体（中英严格 2:1）
- [X] GitHub Releases 解析、sha256 校验、7z / zip 解包与 basename 匹配
- [X] `bake` / `promote` / `drop` 三种冻结动作，含按码位排除
- [X] 按实际 cmap 交集切分码位，override 自动缩放 UPEM
- [X] RIBBI + typographic 命名、OS/2、垂直度量
- [X] Unhinted / Hinted 双产物与 `ttfautohint` 封装
- [X] 发布前硬校验（名称、字重、字符、feature、hint、体积）
- [X] 离线合成字体 fixture 与 33 个回归测试
- [X] `watch-upstream` 每小时巡检，按 `tag + size + sha256` 判断变化
- [X] `build` 按组合 × 变体 × 字重拆 matrix、缓存上游压缩包、自动打包与发布

### 暂不支持

以下能力是 Sarasa Gothic 的复杂度大头，本项目刻意留白；欢迎在 Issue 中讨论，但短期内不计划实现。

- 可变字体（VF）、TTC / SuperTTC
- 斜体以及 Term / Fixed 等派生变体（Mono 已支持基础 2:1 等宽化）
- 地区子家族（CL / SC / TC / HC / J / K 六套命名与字符集）
- 两层汉字覆盖（多地区子集 + 传承字形覆盖）
- Sarasa 级别的 CJK 专用 hinting
- 图形界面

## 🗺️ 画廊

本仓库是引擎与配置骨架，本身不发布字体。最小接入示例见 [FontMgeverTemplate](https://github.com/unnuTechnology/FontMgeverTemplate)；实际产物请见 [SumitsugiFont Releases](https://github.com/unnuTechnology/SumitsugiFont/releases)。

使用 FontMgever 生成自己的字体后，欢迎把「同一段中英混排文本在产物下的渲染截图」提交到 Issue，这里会按 Unhinted / Hinted 变体归档。

## ❓ FAQs

Q: **为什么不再推荐 clone FontMgever 后直接改配置？**

A: 引擎和字体项目是两条生命周期：字体仓库需要自己的 config、CI、Release 和版权信息，而 FontMgever 需要独立升级。推荐直接用 [FontMgeverTemplate](https://github.com/unnuTechnology/FontMgeverTemplate) 创建字体仓库，或手动把 FontMgever 作为 `vendor/FontMgever` 子模块引入；字体仓库只保留自己的 `configs/font-fusion.toml`，更新引擎时移动子模块指针即可。

Q: **从骨架复制配置后还留着 `[填写 ...]`，为什么直接报错？**

A: 这是刻意的。字体名、上游仓库、资产名一旦猜错，构建会产出名字或版权错误的字体，比直接失败更难排查。`fontmgever` 在加载配置时列出全部未填项并拒绝继续。

Q: **为什么只构建出 5、6 个字重？Thin / SemiBold 去哪了？**

A: `weights = "auto"` 取的是「每个上游都真实存在」的字重交集。CJK 源没有的字重会被跳过，而不是拿邻近字重复制。想要完整 Thin–Heavy，换一个 9 字重的 CJK 源即可，只改 `sources`，代码不动。

Q: **Hinted 和 Unhinted 该发哪个？**

A: 两个都发。Unhinted 是干净轮廓，适合高分屏与现代渲染；Hinted 加了 bytecode，低分屏更锐利。

Q: **UI / Mono 变体和多组合怎么开？**

A: 在 `[output].variants` 或 `[[combos]].variants` 中选择 `default` / `ui` / `mono` / `ui-mono`；同时配置多个 `[[sources]]` 会自动生成所有 base × override 组合。完整问答见[常见问题](docs/faq.md)。

## 💻 开发与贡献

本项目使用 **Python 3.11+**、[fontTools](https://fonttools.readthedocs.io/) 与 [py7zr](https://github.com/miurahr/py7zr)；测试用 pytest，CI 用 GitHub Actions，ruff 与 ty 做静态/类型检查（CI 会运行）。推荐使用 [uv](https://docs.astral.sh/uv/) 管理环境。

如果你想参与贡献此项目：

1. Fork 此项目到你的 GitHub 账户名下。
2. Clone 你的 Fork 到本地。
3. 安装开发环境：

   ```bash
   uv sync --extra dev
   ```

4. 做出更改后，运行测试与静态检查：

   ```bash
   uv run pytest -q     # 30 个离线测试
   uv run ruff check .
   uv run ty check src
   ```

5. 向此仓库提交 Pull Request。

模块划分、关键决策与测试策略见[架构说明](docs/architecture.md)。

> [!NOTE]
>
> 更多参与贡献的文档（Issue / PR 流程、代码约定、本地测试）见[贡献指南](CONTRIBUTING.md)。

> [!CAUTION]
>
> 无意义、低质量或批量生成的 PR 可能会被**不加说明的关闭**。

## ⚖️ 许可、版权与引用

**代码**使用 MIT 许可证（见 [LICENSE](LICENSE)），Copyright (c) 2026 MacrosMeng。这意味着：

- 你可以使用、修改、分发本项目的代码，包括商业用途；
- 分发时需要保留版权声明与许可证文本；
- 本项目按「现状」提供，不附带任何担保；
- 生成的**字体**不受 MIT 约束，见下一条。

**生成的字体**使用 SIL Open Font License 1.1，发布包内附 [`assets/OFL.txt`](assets/OFL.txt)。这意味着：

- 你可以自由使用、嵌入、再分发产出的字体；
- 若修改并再分发，衍生字体**不得使用上游的 Reserved Font Name**，请为你的家族取独立名称；
- 必须保留上游版权声明——请认真填写 `family.copyright`，把所有上游的版权都写进去；
- 字体可以随软件一起分发或售卖，但不能单独作为商品出售。

本项目在设计与文档层面参考、引用了如下项目：

- **Sarasa Gothic**
  - 参考范围：`pass1` 先 bake / drop 再 merge 的流水线，UI 家族的 `tnum` 与半宽引号语义
  - 源代码：[be5invis/Sarasa-Gothic](https://github.com/be5invis/Sarasa-Gothic)
  - 许可协议：SIL Open Font License 1.1
- **JetBrains Maple Mono**
  - 参考范围：定时轮询上游、以文件名表达变体维度、合成后统一清理元数据
  - 源代码：[SpaceTimee/Fusion-JetBrainsMapleMono](https://github.com/SpaceTimee/Fusion-JetBrainsMapleMono)
  - 许可协议：SIL Open Font License 1.1
- **Shanggu Sans**
  - 参考范围：仅作为[先例分析](docs/prior-art.md)中的案例；模板不绑定任何具体字体
  - 源代码：[GuiWonder/Shanggu](https://github.com/GuiWonder/Shanggu)
  - 许可协议：SIL Open Font License 1.1
- **Inter**
  - 参考范围：feature tag 语义（`cv10`、`ss03`、`calt`、`dlig`、`tnum`）
  - 源代码：[rsms/inter](https://github.com/rsms/inter)
  - 许可协议：SIL Open Font License 1.1

运行依赖：

- **fontTools** — MIT，[fonttools/fonttools](https://github.com/fonttools/fonttools)
- **py7zr** — LGPL-2.1-or-later，[miurahr/py7zr](https://github.com/miurahr/py7zr)

## 📖 文档

- [使用指南](docs/quickstart.md)：环境、安装、填充配置、构建、冻结与 hinting
- [常见问题](docs/faq.md)：字重、hinting、离线构建等使用中的疑问
- [配置参考](docs/configuration.md)：全部配置键、默认值与语义
- [架构说明](docs/architecture.md)：流水线、关键决策、模块边界与项目结构
- [先例分析](docs/prior-art.md)：Sarasa Gothic、JetBrains Maple Mono 与上游字体的事实考证
- [发布与运维](docs/releasing.md)：Workflow、缓存、Release 与报错排查

---

> <div align='center'> © 2026 | MacrosMeng </div>
