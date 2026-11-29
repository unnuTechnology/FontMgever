# 使用指南

本指南覆盖在独立字体仓库中以 git submodule 方式使用 FontMgever 的完整步骤：环境检查、引入引擎、准备配置、构建、冻结与 hinting。想先了解项目定位，请回到 [README](../README.md)。

## 0. 确认条件

- **Python ≥ 3.11**。CI 与本地开发环境使用 3.12 / 3.13。
- 运行依赖：`fonttools >= 4.50`、`py7zr >= 0.21`，`pip` / `uv` 会自动安装。
- 需要能访问 GitHub Releases。建议设置 `GITHUB_TOKEN`，否则 60 次/小时的无认证限额在 matrix 构建下很容易打满。
- 只有需要 **Hinted** 产物时才需要 `ttfautohint`；没有它也能构建 Unhinted。安装方式：Ubuntu/Debian `sudo apt install ttfautohint`，macOS `brew install ttfautohint`，Windows 见 <https://freetype.org/ttfautohint/>。
- 平台：任何能跑 Python 的系统。CI 跑在 `ubuntu-latest`，本地 Windows / macOS 同样可用（`ttfautohint` 需自行安装）。

## 1. 创建字体仓库并引入 FontMgever（推荐）

FontMgever 推荐作为**独立字体仓库的 git submodule** 使用，而不是 clone 本仓库后直接修改 `configs/font-fusion.toml`。

### 1.1 用模板仓库创建（推荐）

打开 [unnuTechnology/FontMgeverTemplate](https://github.com/unnuTechnology/FontMgeverTemplate)，点 **Use this template** → **Create a new repository**。

模板已经包含：

- `vendor/FontMgever` 子模块；
- 指向子模块的 setuptools / pytest / ruff 配置；
- `ci` / `build` / `watch-upstream` / `update-engine` workflows；
- 可复制的 `configs/font-fusion.toml` 与 `assets/OFL.txt`。

创建后 clone（带子模块）：

```bash
git clone --recurse-submodules https://github.com/<you>/<repo>.git
cd <repo>
```

然后直接跳到[第 2 节](#2-准备配置)填写配置即可。模板仓库刻意不带文档，使用说明都在本仓库。

### 1.2 手动接入已有字体仓库

如果你已经有字体仓库，不想从模板重建，按以下步骤接入。

#### 添加子模块并复制配置骨架

```bash
git submodule add https://github.com/unnuTechnology/FontMgever.git vendor/FontMgever
mkdir -p configs
cp vendor/FontMgever/configs/font-fusion.toml configs/font-fusion.toml
```

已经 clone 过字体仓库时，初始化子模块：

```bash
git submodule update --init --recursive
```

> `vendor/FontMgever` 是推荐路径；如果改用其他路径，下面所有路径都要一起改。

#### 让 setuptools 与 pytest 找到子模块

在字体仓库的 `pyproject.toml` 中新增：

```toml
[tool.setuptools.packages.find]
where = ["vendor/FontMgever/src"]

[tool.pytest.ini_options]
testpaths = ["vendor/FontMgever/tests"]

[tool.ruff]
src = ["vendor/FontMgever/src"]
```

CI 里执行 `ty check` 时也用 `ty check vendor/FontMgever/src`。

#### CI 检出子模块

所有 `actions/checkout` 都要带子模块，否则构建机上只有空目录：

```yaml
- uses: actions/checkout@v4
  with:
    submodules: recursive
```

#### 安装并确认

使用 pip：

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e ".[test]"
```

或者使用 [uv](https://docs.astral.sh/uv/)：

```bash
uv sync --extra test
```

确认安装：

```console
$ fontmgever doctor
{
  "fontmgever": "0.1.0",
  "python": "3.13.9",
  "fonttools": "4.69.1",
  "py7zr": "1.1.4",
  "ttfautohint": null,
  "github_token": false
}
```

`ttfautohint` 为 `null` 只影响 Hinted 产物，其余功能正常。`github_token` 为 `false` 时，访问 GitHub API 会受限。

> 更新引擎时只需移动子模块指针：`git submodule update --remote vendor/FontMgever`。如果希望自动更新，可以参考模板仓库与 [SumitsugiFont](https://github.com/unnuTechnology/SumitsugiFont) 的 `update-engine` workflow。

> [!WARNING]
>
> 从 Releases 下载 7z 包后，请对照 Release Notes 表格中的 SHA-256 核对，再安装任何字体文件。

## 2. 准备配置

配置位于**你的字体仓库**的 [`configs/font-fusion.toml`](../configs/font-fusion.toml)（从 `vendor/FontMgever/configs/font-fusion.toml` 复制而来）。FontMgever 仓库里的那份只是骨架，不要在那里填完直接发布。

把下表的值替换掉即可——占位符必须整段替换，`fontmgever` 会拒绝加载仍含 `[填写 ...]` 的配置，并列出所有未填项。

| 占位符 | 位置 | 填什么 |
| --- | --- | --- |
| `[填写项目 id，如 my-font]` | `project.id` | 短项目名，用于 build-info / release notes |
| `[填写项目名，如 My Font]` | `project.name` | 人类可读项目名 |
| `[填写项目描述]` | `project.description` | 写入 nameID 10 |
| `[填写英文家族名，如 My Sans]` | `family.name` | nameID 16 的英文家族名 |
| `[填写 PostScript 前缀，如 MySans]` | `family.postscript_prefix` | 不能有空格，如 `MySans` |
| `[填写 4 位厂商 ID]` | `family.vendor_id` | OS/2 `achVendID`，正好 4 字符 |
| `[填写设计师/上游作者]` | `family.designer` | nameID 9 |
| `[填写版权声明，必须保留上游版权]` | `family.copyright` | nameID 0；把所有上游的版权都写进去 |
| `[填写英文家族名]` | `family.names.en_US.family` | 通常与 `family.name` 相同 |
| `[填写中文家族名]` | `family.names.zh_CN.family` | 中文家族名；不需要可整段删除 |
| `[填写 CJK 上游 owner/repo]` | `sources[cjk].repo` | 如 `owner/cjk-font` |
| `[填写 CJK Release 资产文件名，如 XxxSansTTFs.7z]` | `sources[cjk].asset` | Release 资产名；也可写正则，如 `XxxSansTTFs-.*\.7z` |
| `[填写 CJK 成员模式，如 XxxSans-{style}.ttf]` | `sources[cjk].member` | 压缩包内成员模式，`{style}` 会被替换 |
| `[填写西文上游 owner/repo]` | `sources[latin].repo` | 如 `owner/latin-font` |
| `[填写西文 Release 资产文件名，如 Xxx-4.1.zip]` | `sources[latin].asset` | Release 资产名；也可写正则，如 `Xxx-.*\.zip` |
| `[填写西文成员模式，如 Xxx-{style}.ttf]` | `sources[latin].member` | 压缩包内成员模式 |

还需要按你的字体调整（这些不是占位符，但通常要改）：

- `merge.donor_ranges`：哪些码位从西文源取。默认含 `U+2000-206F`，即 UI 半宽引号；删掉它可得到 Sarasa Gothic 式的全宽标点。
- `family.style_candidates` / `weights`：决定构建哪些字重；字重上限由 CJK 源决定。
- `verify.required_chars` / `min_glyphs`：按你的字符集设置。
- `sources.<id>.weight_map`：两侧字重命名不同时（如 `Heavy = "Black"`）才需要。
- `sources.<id>.asset`：资产名带版本号时可用正则（精确同名优先，多个命中会报错）。
- `sources.<id>.label`：多 base / 多 override 自动命名时的显示名（可选）。
- `[output].variants`：默认构建哪些风格变体（`default` / `ui` / `mono` / `ui-mono`）。
- `merge.upem`：base 不是 1000 UPEM 时显式指定。

`project.license` 目前仅支持 `OFL-1.1`；`family.license_url` 省略时会自动取 OFL 的规范 URL。字段全集与默认值见[配置参考](configuration.md)。

### 多 Base / 多 Override / 组合 / 变体

- 每个 `[[sources]]` 用 `role = "base"`（CJK 基底）或 `role = "override"`（拉丁/补充字体，旧写法 `donor` 仍可用）。
- 配置多个 base 与多个 override 时，**所有 base × override 自动组合**；不想全量构建时用显式 `[[combos]]` 只挑需要的组合，并为每个组合单独设置 `variants`。
- 风格变体固定为：`default`、`ui`、`mono`、`ui-mono`。`ui` 削减引号边距并收紧行距；`mono` 把英文/符号宽度强制为 CJK 字宽的一半；两者只动度量/轮廓，不影响 `[freeze.*]` 的 feature 冻结。
- 组合需要唯一的 `postscript_prefix` 与家族名；多组合时请用 `{base}` / `{override}` / `{name}` 等模板，或直接写显式 `[[combos]]`。

```toml
[[combos]]
id = "shanggu-inter"
base = "cjk"
override = "latin"
name = "Mgever Sans Shanggu Inter"
postscript_prefix = "MgeverSansShangguInter"
variants = ["default", "ui", "mono", "ui-mono"]
```

## 3. 基本使用

先让 `plan` 解析上游，确认 tag 与成员匹配：

```bash
fontmgever plan --config configs/font-fusion.toml
```

它会打印实际解析到的上游 tag、可用字重，以及每个字重的下载成员。确认无误后，先构建一个 Unhinted 字重做冒烟测试：

```bash
fontmgever build --config configs/font-fusion.toml \
  --weights Regular --hinting unhinted --keep-work
```

再全量构建并打包：

```bash
fontmgever build --config configs/font-fusion.toml --package
```

产物（以单组合 `MgeverSans`、默认 + UI 两个变体为例）：

```tree
dist/
├── ttf/MgeverSans-Regular.ttf            # Unhinted / Default
├── ttf/MgeverSansUI-Regular.ttf          # Unhinted / UI
├── ttf-hinted/MgeverSans-Regular.ttf     # ttfautohint / Default
├── verify/cjk--latin__default__Regular.json
├── verify/cjk--latin__ui__Regular.json
├── MgeverSans-1.000-Unhinted.7z
├── MgeverSansUI-1.000-Unhinted.7z
├── MgeverSans-1.000-Hinted.7z
├── MgeverSansUI-1.000-Hinted.7z
├── SHA256SUMS.txt                        # 本地校验用，不随 Release 上传
└── release-notes.md
```

每个 7z 内含 `OFL.txt`、`ttf/*.ttf` 与 `build-info.json`（记录组合、变体、上游 tag、config 哈希、码位切分与验证结果）。Release 附件数量 = 组合数 × 构建变体数 × Hinting 变体数。

本地没有 `ttfautohint` 时，用 `--hinting unhinted`，或把 `output.hinting` 设为 `"none"`。

> [!TIP]
>
> 已经下载过字体、想跳过 GitHub 时，用 `--base` 与 `--donor` 直接指向本地两个文件（必须成对使用；仅适用于单组合配置）。

## 4. 冻结与 hinting（可选）

冻结发生在合并之前，作用在 override 上，只影响「默认字形」与「feature 是否可关闭」，不改变 base 的轮廓。三种动作：

| 动作 | 语义 | 典型对象 |
| --- | --- | --- |
| `bake` | 把单替换结果写进 `cmap`，删除 feature record。所有应用立即生效，也无法关闭。 | `cv10`、单替换型 `ssXX`、`tnum` |
| `promote` | 保留 lookup，把 feature record 改挂到 `rlig`（默认开启），再删除原 tag。 | `calt`、`dlig`、上下文型 `ssXX` |
| `drop` | 移除 feature record，lookup 交给 subsetter 清理。 | 不想暴露的变体 |

默认只冻结 Sarasa 同款的 `ss03`（圆引号 / 逗号）、`cv10`（带尾巴的 G）与 `tnum`（跳过 `U+002D`），并把 `cv01`–`cv13`、`ss01`–`ss08` 从产物中移除。想让 `calt` / `dlig` 等常开：

```bash
fontmgever build --config configs/font-fusion.toml --freeze calt,dlig,ss01,ss02
```

请先想清楚代价：单替换会被**全局 bake，改变默认字形**；`calt` 本就默认开启，`promote` 只是让它不可关闭。设计依据与 Sarasa 源码对照见[先例分析](prior-art.md)。

Hinting 采用「先 Unhinted、再对副本 hint」：

- 输入先剥掉上游 hint（`strip_hints = true`），避免两套 bytecode 混在一起；
- `output.hinting = "both"` 时，对成品跑 `ttfautohint --no-info`，参数在 `hint_args` 里改；
- 验证阶段检查「Unhinted 确实无 bytecode」「Hinted 确实有 `fpgm` / glyph program」。

需要坦白一点：Sarasa 的 CJK hinting 使用自研 `@chlorophytum/cli`，每个字重一份参数；`ttfautohint` 对 CJK 是通用策略，效果可接受但不等同。这个取舍换来「一个 apt 包就能在 Actions 里跑」的简洁。若要替换，`hint.hint_file` 是唯一需要动的接口。

## 5. 换字体后要改什么

只改配置：

1. `[[sources]]` 的 repo / asset / member / role；
2. `weight_map`（如果两侧字重命名不同）；
3. `donor_ranges`（哪些码位归 override）；
4. 多组合时的 `[[combos]]`（base / override / variants / 名称）；
5. `family.name` / `postscript_prefix` / `project.id`；
6. `[merge] upem`（如果 base 不是 1000）；
7. `[verify] required_chars`（如果字符集不同）。

`freeze`、`hinting`、`package`、`release` 流程完全复用。发布侧的操作见[发布与运维](releasing.md#换字体后要改什么)。
