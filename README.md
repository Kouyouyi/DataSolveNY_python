# DataSolveNY_python

`DataSolveNY_python` 是一个面向 `tpB/ptB` 轨伤数据的本地分析项目。当前版本补上了与原版 `DataSolveNY/JudgeEx/PosJudgeDlg` 风格一致的浏览器前端，可以在网页里一键分析、浏览超声可视化，并把 C++ 判伤结果直接框在波形图上。

## 当前能力

本项目现在有 3 条主要使用路径：

1. `ui_server.py` + `webui/`
   启动本地 Web 界面。页面布局按原版 `JudgeEx/PosJudgeDlg` 重建，主图和放大图都是超声 `Draw1` 可视化，伤损框直接来自原 C++ 判伤结果。
2. `run_analysis.py` + `src/runner.cpp`
   调用上级 `DataSolveNY` C++ 判伤逻辑，输出接近原 `Wound4Nodejs` 的 JSON 结果。
3. `parse_tpb_wounds.py`
   纯 Python 解析 `tpB/ptB` 文件结构和内嵌标记，适合做结构化导出、块级/步级排查。

## 界面说明

浏览器端现在不是通用仪表盘，而是按原版 `JudgeEx` 的交互方式做的：

- 顶部：文件路径、样例、解析按钮、进度和耗时
- 左侧：伤损类型列表和勾选过滤
- 中间主画布：相邻米块超声图
- 右侧画布：当前伤损附近的局部放大图
- 下方：伤损数量、报警数量、作业里程、工作总量、数据类型、米块、步进、里程、核对进度
- 结果区：`智能判定结果` 和详细判据文本
- 导航：上一条、下一条、导出 JSON、导出 CSV

键盘操作也对齐了原逻辑：

- `Space` 或 `ArrowLeft`：下一条伤损
- `ArrowRight`：上一条伤损

## 可视化数据来源

前端展示使用了两条链路的组合结果：

- 波形底图：来自 `parse_tpb_wounds.py` 对 `tpB/ptB` 的解析，按原版 `ReadABData`/`DrawData` 方式组织相邻米块和 `Draw1` 位图
- 伤损框、类型、等级、判据：来自 `build/datasolve_runner` 调用原 `DataSolveNY` C++ 判伤逻辑后的结果

因此页面上看到的是原版风格的超声图，并且伤损会直接以红框叠加在图上。

## 目录

- `ui_server.py`：本地 HTTP 服务，提供页面、分析、定位和导出接口
- `webui/`：JudgeEx 风格前端静态资源
- `run_analysis.py`：命令行封装，自动构建并调用 `datasolve_runner`
- `src/runner.cpp`：把 C++ 判伤结果导出为 UTF-8 JSON
- `build.sh`：在 Linux 下编译 `datasolve_runner`
- `parse_tpb_wounds.py`：纯 Python 解析 `tpB/ptB`
- `compat/`：为上级 Windows 风格 C++ 代码提供兼容层
- `TPB_PARSE_LOGIC.md`：Python 解析逻辑和原工程字段映射

## 环境要求

- Linux
- Python 3.9+
- `g++`，支持 C++17
- 上级 `DataSolveNY` 源码

默认会优先寻找当前目录旁边的 `../DataSolveNY`。如果你的目录结构不同，先设置：

```bash
export DATASOLVE_ROOT=/path/to/DataSolveNY
```

## 快速开始

### 1. 启动 Web 界面

通常直接启动本地服务即可：

```bash
python3 ui_server.py --host 127.0.0.1 --port 8765
```

如果当前机器上的 `python3` 指向了会卡住的自动挂载环境，可以直接使用这个解释器：

```bash
/WORK/PUBLIC/zhangcs_work/miniconda3/envs/kyy-ctrl-world/bin/python3.11 ui_server.py --host 127.0.0.1 --port 8765
```

浏览器打开：

```text
http://127.0.0.1:8765
```

使用步骤：

1. 输入 `tpB/ptB` 文件路径，或点击“样例”
2. 点击“解析”
3. 在左侧勾选伤损类型做筛选
4. 用按钮或键盘切换当前伤损
5. 在主图和放大图里查看超声图及红色伤损框
6. 需要落盘时导出 `JSON` 或 `CSV`

### 2. 直接运行 C++ 判伤

如果只想拿原 C++ 判伤结果：

```bash
python3 run_analysis.py /path/to/file.tpB -o runtime/wounds.json
```

第一次运行如果没有 `build/datasolve_runner`，脚本会自动调用 `build.sh`。

也可以先手动构建：

```bash
bash build.sh
```

然后显式指定 runner：

```bash
python3 run_analysis.py \
  /path/to/file.tpB \
  --runner build/datasolve_runner \
  --workdir runtime \
  -o runtime/wounds.json
```

### 3. 纯 Python 解析文件内嵌标记

如果只需要文件结构和内嵌标记：

```bash
python3 parse_tpb_wounds.py /path/to/file.tpB \
  -o runtime/file_embedded_wounds.json \
  --brief-csv runtime/file_embedded_wounds_brief.csv
```

## 当前机器上的可运行样例

当前环境下可直接使用：

```text
/WORK/PUBLIC/zhangcs_work/cs/kyy/rail/210511Q0823DLN_0000_PT66666.tpB
```

例如：

```bash
/WORK/PUBLIC/zhangcs_work/miniconda3/envs/kyy-ctrl-world/bin/python3.11 ui_server.py --host 127.0.0.1 --port 8765
```

或：

```bash
python3 run_analysis.py \
  /WORK/PUBLIC/zhangcs_work/cs/kyy/rail/210511Q0823DLN_0000_PT66666.tpB \
  -o runtime/pt66666_cpp_wounds.json
```

当默认样例文件存在时，`run_analysis.py` 可以不传位置参数，直接使用这个样例。

## Web 接口

`ui_server.py` 主要提供这些接口：

- `GET /api/config`：返回默认样例、项目路径、runner 是否可用
- `POST /api/analyze`：执行完整分析，返回 JudgeEx 前端所需的全部数据
- `POST /api/window`：按 `wound_index` 返回当前伤损附近的相邻米块波形和画框数据
- `GET /api/export/json`：导出当前分析 JSON
- `GET /api/export/csv`：导出当前分析 CSV

## 构建和验证

按 2026-03-29 在当前机器上的实测：

- `bash build.sh` 可以成功构建 `build/datasolve_runner`
- `run_analysis.py` 可以调用 C++ 判伤并输出 UTF-8 JSON
- `ui_server.py` 可以正常提供 JudgeEx 风格页面和导出接口
- 样例 `PT66666.tpB` 的 C++ 判伤结果为 `816` 条

`build.sh` 目前会对上级 `DataSolveNY` 的少量源码做临时兼容补丁，以便在 Linux 下编译。构建过程中仍会出现较多来自上游代码的 warning，这些 warning 在当前环境下不影响 runner 产出。

## 输出差异

三条链路的目标不同，结果数量不一定一致，这是预期行为：

- `ui_server.py`
  页面主入口。底图来自 Python 解析，伤损框和判据来自 C++ 判伤。
- `run_analysis.py`
  只输出原 C++ 判伤结果。
- `parse_tpb_wounds.py`
  只解析文件内嵌标记，不等价于完整离线判伤引擎。

## 已知说明

- 浏览器界面优先对齐桌面版 `JudgeEx/PosJudgeDlg` 的桌面使用方式，桌面体验优先于移动端
- 页面上的红框坐标使用原版 `DrawData`/`DrawData2` 同一套矩形公式
- 部分 `result` 文本与 `type_label` 不完全相同，这来自原 C++ 判伤结果本身，不是前端重新推断的

如需核对 Python 解析字段来源，可查看 [TPB_PARSE_LOGIC.md](/WORK/PUBLIC/zhangcs_work/cs/kyy/rail/DataSolveNY_python/TPB_PARSE_LOGIC.md)。
