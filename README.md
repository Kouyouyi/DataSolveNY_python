# DataSolveNY_python

`DataSolveNY_python` 是一个面向 `tpB/ptB` 轨伤数据文件的辅助分析项目，当前包含两条使用路径：

1. `parse_tpb_wounds.py`
   纯 Python 解析文件内嵌的伤损标记，适合做结构化导出、批量筛选和排查。
2. `run_analysis.py` + `src/runner.cpp`
   调用上级 `DataSolveNY` C++ 库，导出更接近原项目 `Wound4Nodejs` 的完整分析结果。

另外，本项目现在还提供一个浏览器前端：

3. `ui_server.py` + `webui/`
   启动本地 Web 控制台，在浏览器里一键分析、查看伤损统计、列表和局部热力图。

## 目录说明

- `parse_tpb_wounds.py`：解析 `tpB/ptB` 文件头、数据块、`B_MARK/B_WOUND/B_WOUND2`，输出 JSON，可选导出简表 CSV。
- `run_analysis.py`：命令行封装，自动构建并调用 `build/datasolve_runner`。
- `ui_server.py`：本地 Web 服务，提供分析、导出和局部可视化接口。
- `webui/`：浏览器前端页面与静态资源。
- `build.sh`：编译 `src/runner.cpp`，依赖旁边的 `DataSolveNY` 项目源码。
- `src/runner.cpp`：把 `DataSolveNY` 的分析结果导出为 JSON。
- `TPB_PARSE_LOGIC.md`：Python 解析逻辑与原 C++ 代码的映射说明。
- `compat/`：Linux 下编译原 Windows 风格头文件所需的兼容层。

## 环境要求

- Linux
- Python 3.9+
- `g++`（支持 C++17）
- 原始 C++ 项目 `DataSolveNY`

默认情况下，`build.sh` 会优先寻找当前目录旁边的 `../DataSolveNY`。如果你的目录结构不同，请显式设置环境变量：

```bash
export DATASOLVE_ROOT=/path/to/DataSolveNY
```

## 快速开始

### 0. 启动浏览器前端

如果你希望像原项目那样通过界面一键操作，推荐直接启动本地 Web 控制台：

```bash
python3 ui_server.py --host 127.0.0.1 --port 8765
```

然后在浏览器打开：

```text
http://127.0.0.1:8765
```

当前前端支持：

- 输入 `tpB/ptB` 文件路径后一键分析
- 展示文件概览、伤损程度统计、类型统计和沿里程分布
- 以表格浏览全部伤损记录
- 点击单条伤损，查看局部 `Draw1/Draw2/Alarm/Weight/Wound Bits` 热力图
- 直接下载当前分析对应的 JSON 与简表 CSV

这个浏览器前端当前接的是 `parse_tpb_wounds.py` 的解析链路，也就是“文件内嵌伤损解析 + 可视化”。

### 1. 纯 Python 解析内嵌伤损

最常用的方式是直接解析 `tpB/ptB` 文件中的内嵌伤损标记：

```bash
python3 parse_tpb_wounds.py /home/fit/zhangcs/WORK/cs/kyy/rail/210511Q0823DLN_0000_PT66666.tpB \
  -o runtime/file_embedded_wounds.json \
  --brief-csv runtime/file_embedded_wounds_brief.csv
```

如果你还想把每一行 `B_POINT` 里的逐通道伤损命中一起导出，可以加上：

```bash
python3 parse_tpb_wounds.py /path/to/file.tpB \
  --include-row-wounds \
  -o runtime/file_embedded_wounds_full.json
```

输出 JSON 顶层字段包括：

- `device_num`：设备编号，例如 `PT66666`
- `is_pt`：是否为 `PT` 数据
- `block_count`：解析到的数据块数
- `logical_step_count`：逻辑步数总数
- `embedded_wound_count`：命中的内嵌伤损步数
- `wounds`：逐步导出的伤损记录

其中 `wounds[*].wound_export` 已整理出便于下游使用的：

- `place_code` / `place_label`
- `type_code` / `type_label`
- `degree_code` / `degree_label`
- `place_source` / `type_source` / `degree_source`

### 2. 调用原 C++ 分析逻辑

如果你需要调用 `DataSolveNY` 原始分析库，并且上级 `DataSolveNY` 源码在当前机器上可以成功编译，可以直接用：

```bash
python3 run_analysis.py /path/to/file.tpB \
  -o runtime/wounds.json
```

当 `build/datasolve_runner` 不存在时，脚本会自动执行 `build.sh` 构建；如果不希望自动构建，可以加：

```bash
python3 run_analysis.py /path/to/file.tpB --skip-build
```

也可以先手动构建：

```bash
bash build.sh
```

再执行分析：

```bash
python3 run_analysis.py /path/to/file.tpB \
  --runner build/datasolve_runner \
  --workdir runtime \
  -o runtime/wounds.json
```

可选参数：

- `--datasolve-root /path/to/DataSolveNY`：指定原始 `DataSolveNY` 项目根目录
- `--build-script /path/to/build.sh`：指定构建脚本
- `--runner /path/to/datasolve_runner`：指定已编译的 runner
- `--workdir /path/to/runtime`：指定 runner 工作目录

## 当前机器上的样例数据

当前环境下存在一个可直接使用的样例文件：

```text
/home/fit/zhangcs/WORK/cs/kyy/rail/210511Q0823DLN_0000_PT66666.tpB
```

例如：

```bash
python3 parse_tpb_wounds.py \
  /home/fit/zhangcs/WORK/cs/kyy/rail/210511Q0823DLN_0000_PT66666.tpB \
  -o runtime/pt66666_tpb_embedded_wounds.json \
  --brief-csv runtime/pt66666_tpb_embedded_wounds_brief.csv
```

如果后续修好 C++ 编译链路，也可以直接运行：

```bash
python3 run_analysis.py
```

当默认样例文件存在时，`run_analysis.py` 会自动使用它。

## 输出差异

这三条路径的目标不同：

- `ui_server.py`
  基于 `parse_tpb_wounds.py` 提供浏览器端的一键分析和局部可视化。
- `parse_tpb_wounds.py`
  复现的是 `tpB/ptB` 文件解析、解压和文件内嵌伤损标记解码流程。
- `run_analysis.py`
  调用的是 `DataSolveNY` 原始 C++ 伤损分析逻辑，输出的是更接近最终离线判伤结果的 JSON。

因此两者输出数量和字段不一定一致，这是预期行为。

## 已知限制

- `ui_server.py` 当前展示的是 Python 解析链路的结果，不是 `DataSolveNY` 原始 C++ 全量判伤结果。
- `parse_tpb_wounds.py` 目前不是完整的离线判伤引擎，只覆盖文件内嵌标记解析，不覆盖 `Judge.cpp`、`hole.cpp`、`holeCore.cpp`、`CRHPE.cpp` 中的完整判伤逻辑。
- `run_analysis.py` 的构建依赖外部 `DataSolveNY` 源码，缺失时无法编译 `datasolve_runner`。
- 按 2026-03-29 在当前机器上的实测，`parse_tpb_wounds.py` 可以成功解析样例 `PT66666.tpB`；但 `bash build.sh` 仍会因为上级 `DataSolveNY` 源码的字符编码和兼容头问题而编译失败，所以 `run_analysis.py` 目前还不能在这个环境里直接跑通。
- `--include-row-wounds` 会显著增加输出体积和运行时间，通常只建议在排查单个文件时使用。

## 进一步说明

若需要核对 Python 解析和原 C++ 工程之间的字段来源，请查看 [TPB_PARSE_LOGIC.md](/home/fit/zhangcs/WORK/cs/kyy/rail/DataSolveNY_python/TPB_PARSE_LOGIC.md)。
