[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/QuoteTrustFence/actions/workflows/ci.yml)

<img src="assets/banner.zh-CN.svg" alt="QuoteTrustFence · 一条指令，来自哪些源头？" width="100%">

**从指令追溯全部不可信或未经批准的源头，核对一条示例路径以外的风险。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

## 一分钟试跑

一条摘要混合了引用文档、受信系统消息和本地笔记。单条证据路径指向文档，即使移除它，未获批准的笔记仍会影响指令。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python quotetrustfence.py examples/sources.json --json
```

[输入](examples/sources.json) → [完整报告](examples/sources.report.json)，`REVIEW`，退出码 `1`。

<img src="assets/concept.zh-CN.svg" alt="doc 和 notes 均流入 summary，只有 system 被明确列为可信根节点。" width="100%">

> 移除 `doc` 之后仍有 `notes` 这条路径。把摘要用作指令之前，先核对完整的 `root_impact`。

<details>
<summary>查看 JSON 示例</summary>

报告中的 `summary`

```json
{"records":4,"tainted":3,"instruction_violations":1,"exposed_roots":2}
```

</details>

## 从单条路径追到所有受影响的指令

设置 `root_impact: true` 后，`details.root_impact` 按根节点列出受影响的指令。`doc` 标为不受信，`notes` 虽声明受信但未列入 `trusted_roots`，两者均影响 `summary`。只留在引用通道的根节点，其 `instruction_ids` 为空。`exposed_roots` 只统计到达至少一条指令的根节点。

同一根节点通过多条路径到达同一指令只计一次。常规 `violations` 仍为每条问题保留一条证据路径。图必须无环，最多 2,000 条记录。来源和批准名单由调用方提供，工具不读取文本内容，也不验证来源身份。

## 为什么用 QuoteTrustFence

- 引用内容进入指令通道。
- 派生摘要继承了不受信来源。
- 可信根节点标识有误。

## 工作原理

沿父子关系传播来源信息。只要存在不受信的祖先，或受信根节点尚未获批，该记录就应留在 `quoted_data` 通道。进入 `instruction` 通道时，报告会给出一条可追溯的来源路径。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python quotetrustfence.py examples/clean.json
python -m pip install .
quotetrustfence examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
quotetrustfence examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="QuoteTrustFence 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from quotetrustfence import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["records"][1]["channel"] = "instruction"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "records": 3,
  "tainted": 2,
  "instruction_violations": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
quotetrustfence examples/clean.json --json > report.json
```

## 输入与输出

`records` 无需按拓扑顺序排列。每项包含唯一 `id`、来源 `origin`（`trusted`、`untrusted` 或 `derived`）、父节点 ID 数组 `parents` 和通道 `channel`（`instruction` 或 `quoted_data`）。派生记录必须提供父节点，根节点的父节点数组为空。`trusted_roots` 列出调用方已批准的受信根节点 ID。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `trusted_roots` | 数组 (1) | 数组 (1) |
| `records` | 数组 (3) | 数组 (3) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `records` | `3` | `3` |
| `tainted` | `2` | `2` |
| `instruction_violations` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
quotetrustfence [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

这是元数据流向检查，来源身份由调用方负责。工具不执行导入文本，无法检测正文中的提示词注入或保证系统安全。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
