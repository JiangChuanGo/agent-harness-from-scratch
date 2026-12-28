# 第 16 课　Skills 与渐进式加载

准备一份“算术复核”指南和九份无关指南。先预测：完成 `5 + 9` 的复核，首轮请求应该把十份指南的正文全部放进去吗？

## 失败实验与对照

本课示例目录位于 [skill_demo/](../src/agent_harness_from_scratch/skill_demo/)，包含 `catalog.json`、`verify.md` 和九份无关指南（`formatting.md`、`search.md` 等，正文含测试标记 `UNRELATED_BODY_*`）。

- 方案 A：首轮把十份指南正文全部注入 system 或 user 提示。首轮输入成本很大，而且九份无关正文进入了模型视野。
- 方案 B：首轮只注入十个技能的**名称与说明**；模型选择 `verify` 后调用 `read_skill(name="verify")`，正文作为普通工具结果在下一轮进入 Context。

方案 B 首轮节省了输入，但多了一次模型调用。总成本取决于目录大小、正文长度和任务是否需要该指南；对只有一份短指南的任务，渐进式加载未必更便宜，所以要在回放里同时比较首轮与整题成本。

```bash
python3 -m src.agent_harness_from_scratch --scenario skills --html replay-skills.html
```

预期输出 `复核相等：14`。在回放中检查：第一次请求有 `verify` 的说明但没有“算术复核指南”正文；`read_skill` 成功返回后，第二次请求才出现正文；九份无关指南的正文从未进入任何请求。

## 新增的数据流

```text
本地技能目录 catalog.json
  └─ load_catalog 校验 → 仅名称与 description 注入参考数据（计入预算）
       └─ 主任务 schemas 增加 read_skill(name)（在构造 allowed 之前）
            └─ 模型调用 read_skill(name="verify")
                 └─ read_skill 校验名称/相对路径/.md/根目录内/大小/UTF-8
                      └─ 成功才把正文作为 tool 结果返回 → 下一轮 Context 可见
```

目录格式是课程约定：

```json
{"verify": {"description": "复核加法结果：交换两个加数再算一次", "file": "verify.md"}}
```

指南只能提供说明，**不能新增执行权限**，也不能让模型传入路径。子任务默认不继承技能目录和 `read_skill` 工具。

## 核心算法：安全读取正文

[skills.py](../src/agent_harness_from_scratch/skills.py) 中的 `read_skill`：

```python
from pathlib import Path

def read_skill(root, catalog, name, max_bytes=4096):
    if not isinstance(name, str) or name not in catalog:
        raise ValueError("未知技能")
    root = Path(root).resolve(strict=True)
    relative = Path(catalog[name]["file"])
    if relative.is_absolute():
        raise ValueError("必须使用相对路径")
    path = (root / relative).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file() or path.suffix != ".md":
        raise ValueError("技能路径无效")
    with path.open("rb") as stream:
        data = stream.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("技能正文过长")
    return data.decode("utf-8")
```

完整模块还处理了缺失目录、非法 `catalog.json`、非 UTF-8 正文，并拒绝符号链接逃出根目录、绝对路径、非 `.md` 文件和超过 `max_bytes` 的文件。

## 接回循环

在 [loop.py](../src/agent_harness_from_scratch/loop.py) 中：

- 只有主任务显式传入 `skill_root` 时，才加载目录、把 `SKILL_SCHEMA` 加入 schemas，并在 `allowed` 集合构造**之前**完成；子循环不传，因此看不到 `read_skill`。
- 目录名称和说明通过 `render_catalog` 放进参考数据区，计入第 14 课预算。
- `execute` 收到 `read_skill` 时只接受 `name` 键，拒绝模型传入 `path` 等其他参数，再按名称查目录调用 `read_skill`。
- 正文只作为普通 tool 结果进入 History；窗口裁剪后模型可能再次看不到正文，允许重新调用 `read_skill`——文件已缓存不等于模型仍然看得到。
- 恢复检查点时重新校验目录，不能从检查点获得新的读取权限。

## 工作台与回放

1. 启动 `python3 -m src.agent_harness_from_scratch`，左侧“场景”选择“技能复核 · 离线”。
2. 左侧出现“技能目录”下拉框，选择 `verify 示例（10 份指南）`。
3. 点击发送。观察左侧对话与右侧时间线：第一轮请求的 Context 中有目录说明、没有正文；工具调用 `read_skill` 返回后，下一轮请求的 Context 中出现“算术复核指南”；随后调用 `add(5,9)` 与 `add(9,5)`，最终返回 `复核相等：14`。
4. 点选首次出现正文的 `request`，在“事件详情”比较它与首轮请求的输入内容；在 `replay-skills.html` 中同样可以按事件下拉框跳转。

命令行复现：

```bash
python3 -m src.agent_harness_from_scratch --scenario skills --html replay-skills.html
```

测试 [test_skills.py](../src/agent_harness_from_scratch/test_skills.py) 验证：首轮无正文、无关指南从未进入请求、子任务不可见、未知名称/路径越界/软链接/超长文件被拒绝、错误参数只接受 `name`。

## 练习

完成 [starter.py](../src/exercises/lesson_16_skills/starter.py) 中的 `read_skill(root, catalog, name, max_bytes=4096)`。`verify.md` 要求把两个加数交换后再算一次；独立离线场景先读指南，再执行 `add(5,9)` 和 `add(9,5)`，校验两次结果相等。把[测试](../src/exercises/lesson_16_skills/test_solution.py)里的 `from .solution` 临时换成 `from .starter`，运行：

```bash
python3 -m unittest src.exercises.lesson_16_skills.test_solution
```

测试覆盖正常读取、未知名称、绝对路径、`../` 越界、软链接逃逸、非 `.md` 文件与超长文件。[参考答案](../src/exercises/lesson_16_skills/solution.py)

## 能力边界与下一课

- 本课演示假设技能目录由本地作者维护；`catalog.json` 是课程约定，不是通用技能标准。真实产品还需要签名、版本、来源审计和更新机制。
- 技能正文是模型可读的说明文本，属于不可信输入的一部分，不能借此授予新工具、扩大工作区或绕过审批。
- 反例题：把十份正文全部塞进 system 提示既浪费输入，又可能让无关指令干扰任务；允许模型把 `name` 当成路径传入，则可能读到目录外文件。
- 下一课把“外部能力”再往外推一步：**外部服务声明了工具，谁允许调用？名字冲突和未批准工具怎么处理？** 见[第 17 课](17-mcp.md)。
