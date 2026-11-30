# 实验工具包：自然语言 vs. UML 模型作为 LLM 代码生成的输入（基于 ClassEval）

这个文件夹包含完成实验需要的全部脚本、提示词（prompt）和文档模板。对应报告第 3 节的研究问题：

- **RQ**：在相同的类级任务上，四种输入下 LLM 生成代码的功能正确性有什么不同？
  - A = 只有自然语言需求；B = 只有 UML 类模型（PlantUML）；C = 两者都有；D = 流水线（LLM 先把需求转成模型，再写代码）
- **RQ1a**：A、B、C 信息相同的情况下，输入的形式本身是否影响结果？
- **RQ1b**：输入形式是否影响多次运行结果的一致性？

---

## 1. 文件夹结构

```
Experiment/
├── README.md                 ← 本文件
├── config.yaml               ← 所有参数（任务数、种子、模型、温度、运行次数……）
├── requirements.txt          ← 需要安装的 Python 包
├── scripts/
│   ├── common.py             ← 公共函数（解析骨架、运行测试）
│   ├── 01_prepare_data.py    ← 下载 ClassEval、检查参考答案、随机抽 50 个任务
│   ├── 02_build_inputs.py    ← 生成 A / B / C 输入 + 信息一致性检查表
│   ├── 03_generate.py        ← 调用 LLM 生成代码（可断点续跑）
│   ├── 04_run_tests.py       ← 用 ClassEval 测试跑每个生成的类
│   └── 05_analyze.py         ← 计算指标、统计检验、画图、生成结果报告
├── prompts/                  ← 发给 LLM 的提示词模板（报告附录可直接引用）
├── mock/                     ← 3 个模拟任务，用于不花钱地试跑整个流程
├── docs/                     ← 报告和提交需要的文档模板
├── data/                     ← 运行后生成：ClassEval 数据、抽样结果
└── outputs/                  ← 运行后生成：输入、生成代码、测试结果、统计结果和图
```

## 2. 准备环境（约 15 分钟）

```bash
cd "Experiment"
python3 -m venv .venv && source .venv/bin/activate     # 可选，但推荐
pip install -r requirements.txt
```

然后先用模拟数据**试跑一次**，不调用任何 API、不花钱，2 分钟内跑完，用来确认环境没问题：

```bash
python scripts/01_prepare_data.py --mock
python scripts/02_build_inputs.py
python scripts/03_generate.py --provider mock
python scripts/04_run_tests.py
python scripts/05_analyze.py
```

看到 `outputs/results/` 里出现图和 `results_report.md` 就说明一切正常。**正式实验前**删掉 `data/` 和 `outputs/` 里的内容（这些都是模拟结果）。

## 3. 设置 LLM

打开 `config.yaml` 修改 `llm` 部分。任何兼容 OpenAI 接口的服务都可以用：

| 服务 | base_url | api_key_env | model 示例 |
|---|---|---|---|
| OpenAI | `https://api.openai.com/v1` | `OPENAI_API_KEY` | `gpt-4o-mini` |
| DeepSeek（当前配置） | `https://api.deepseek.com` | `DEEPSEEK_API_KEY` | `deepseek-flash`，并在 `config.yaml` 里设 `extra_body: {thinking: {type: disabled}}` |
| OpenRouter | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | 见其网站 |
| 本地 Ollama | `http://localhost:11434/v1` | （不需要） | `qwen2.5-coder:7b` |

API key 只放在环境变量里，**不要写进 config.yaml**，也不要上传到 Zenodo：

```bash
export DEEPSEEK_API_KEY="sk-..."   # 用 DeepSeek 时；换服务就换成 config.yaml 里 api_key_env 的名字
```

> 注：部分新模型（如 OpenAI o 系列）不接受 `max_tokens` 和 `temperature`。如果报错，把 `config.yaml` 里加一行 `max_tokens_field: "max_completion_tokens"`，并换一个支持温度参数的模型。

**调用量和费用估算**：50 个任务 × 4 种输入 × 3 次 = 600 次，加上 D 的第一步 150 次，共约 750 次调用，每次约 1–3k token。用 gpt-4o-mini 一类的小模型，总费用通常在几美元以内。具体以你所选服务的价格为准。

## 4. 正式运行（3 天计划）

| 天 | 做什么 | 命令 / 产出 |
|---|---|---|
| **第 1 天上午** | 下载数据、检查参考答案、抽样 | `python scripts/01_prepare_data.py` → `data/reference_check.csv`、`data/sample_ids.txt` |
| **第 1 天上午** | 生成四种输入 | `python scripts/02_build_inputs.py` → `outputs/inputs/<任务>/A.txt, B.puml, C.txt` |
| **第 1 天下午** | 两人分别完成信息一致性手工检查（10 个任务） | 填 `outputs/inputs/equivalence_manual.csv`，方法见 `docs/02_equivalence_check_guide.md` |
| **第 1 天下午** | 试点：3 个任务试跑，检查 prompt 和结果 | `python scripts/03_generate.py --limit 3` → 再跑 04、05 |
| **第 2 天** | 正式生成 + 测试 | `python scripts/03_generate.py` → `python scripts/04_run_tests.py` |
| **第 3 天上午** | 统计分析、出图 | `python scripts/05_analyze.py` → `outputs/results/` |
| **第 3 天下午** | 写结果；整理 Zenodo 复现包 | 用 `docs/` 里的模板 |

**几点说明：**
- `03_generate.py` 可以随时中断再运行，已完成的不会重复调用。出错的记录可以用 `--redo-errors` 重跑。
- 01 步会先用**本机环境**跑每个任务的参考答案。参考答案都跑不通的任务（比如缺少 `python-docx` 等库）会被排除，这样后面的失败只能归因于 LLM，而不是环境问题。被排除的任务和原因记录在 `data/reference_check.csv`，报告里要写一句说明。
- 想先做一个更小的试点（第 5 节），可以用 `--limit 3 --runs 3`，或只跑部分条件：`--conditions A B`。

## 5. 输出文件和报告的对应关系

| 输出文件 | 用在报告哪里 |
|---|---|
| `data/sample_ids.txt`、`data/reference_check.csv` | 第 4 节（抽样）、附录 |
| `outputs/inputs/<任务>/A.txt`、`B.puml` | 附录：输入示例 |
| `outputs/inputs/equivalence_auto.csv`、`equivalence_manual.csv` | 第 4 节 / 第 5 节：信息一致性检查（RQ1a 的前提） |
| `prompts/*.txt` | 附录：完整 prompt |
| `outputs/generations/` | Zenodo：原始 LLM 回答（透明、可复现） |
| `outputs/results/summary.csv`、`fig_pass1.png` | 第 5 节或结果部分的主表、主图 |
| `outputs/results/stats_friedman.csv`、`stats_pairwise.csv` | 统计检验结果 |
| `outputs/results/fig_consistency.png` | RQ1b |
| `outputs/results/results_report.md` | 可直接改写成结果段落的表格和句子 |

## 6. docs 里的文档

| 文件 | 用途 |
|---|---|
| `01_experiment_protocol.md` | 完整实验方案（英文），可作为附录，也是第 4 节的扩展版 |
| `02_equivalence_check_guide.md` | 两人如何做信息一致性手工检查、如何计算一致率 |
| `03_pilot_report_template.md` | 第 5 节试点研究的英文模板 |
| `04_results_discussion_template.md` | 结果和第 6 节讨论的写法模板 |
| `05_ai_usage_log.md` | AI 使用记录表（AI 使用声明占 10 分） |
| `06_replication_package_README.md` | 上传 Zenodo 时用的 README |
| `07_threats_to_validity.md` | 效度威胁清单，第 4/6 节用 |

## 7. 常见问题

- **下载 ClassEval 失败**：到 https://github.com/FudanSELab/ClassEval 下载 `data/ClassEval_data.json`，放到本文件夹的 `data/ClassEval_data.json`，再运行 01。
- **很多 `load_error`**：打开 `outputs/test_results/<条件>/` 里对应的 json，看 `error` 字段。通常是 LLM 用了本机没装的库；这本身就是一种失败，如实报告即可。
- **结果和别人的论文差别大**：正常，因为模型、提示词、抽样都不同。报告里写清楚这些设置。
- **统计检验 p 值都很大**：50 个任务的统计功效有限，这是预期中的局限。报告里如实写，并结合效应量（rank-biserial r）讨论。
