# pdf-bw-color-splitter

一个用于家庭打印场景的小工具：当喷墨打印机打印黑白和彩色页面的速度差异很大时，它可以先分析 PDF，把页面拆成黑白队列和彩色队列，分别打印后再按指南拼装回来。

This is a small utility for home printing. If your inkjet printer prints black-and-white pages much faster than color pages, it analyzes a PDF, splits it into separate B&W and color print queues, and generates a guide for putting the pages back together afterward.

## Why / 背景

默认的混合文档打印流程通常会被彩色页拖慢。

这个脚本的思路是：

1. 扫描 PDF 页面是否包含彩色内容
2. 将页面拆到黑白 PDF 和彩色 PDF
3. 生成一份拼装指南
4. 先分别打印，再按指南合并

Mixed documents are often slowed down by the color pages.

This script works by:

1. Detecting whether each page contains color
2. Splitting pages into a B&W PDF and a color PDF
3. Generating an assembly guide
4. Letting you print the two stacks separately and merge them afterward

## Modes / 模式

- `双面模式`（默认）: 以一张物理纸的正反两页为单位处理。只要正反任意一面是彩色，整张纸都会进入彩色队列。
- `单面模式`（`--single`）: 以单独页面为单位处理，黑白页和彩色页分别抽出。

- `Double-sided mode` (default): treats the front/back pair as one physical sheet. If either side is color, the whole sheet goes to the color queue.
- `Single-sided mode` (`--single`): treats each page independently and extracts B&W and color pages separately.

## Requirements / 环境要求

- Python 3.10+
- `PyMuPDF`
- `Pillow`
- Or Docker / 或者 Docker

## Run Directly / 直接运行

### 1. Install dependencies / 安装依赖

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

If you already have a Python environment, installing the dependencies is enough.

如果你已经有自己的 Python 环境，只安装依赖即可。

### 2. Run in double-sided mode / 双面模式运行

```bash
python app.py "/path/to/your.pdf"
```

### 3. Run in single-sided mode / 单面模式运行

```bash
python app.py "/path/to/your.pdf" --single
```

## Run with Docker / 使用 Docker 运行

This image is designed for one-shot usage.
Mount a host directory into the container, pass the PDF filename as the argument, and the generated files will be written back to the same host directory.

这个镜像按“一次性命令行工具”来设计。
把宿主机目录挂载进容器，传入 PDF 文件名，输出文件会直接回写到宿主机同一目录。

### 1. Build the image / 构建镜像

```bash
docker build -t pdf-bw-color-splitter .
```

### 2. Run against a PDF in the current directory / 处理当前目录中的 PDF

```bash
docker run --rm -v "$PWD:/work" pdf-bw-color-splitter "your.pdf"
```

### 3. Run single-sided mode / 单面模式

```bash
docker run --rm -v "$PWD:/work" pdf-bw-color-splitter "your.pdf" --single
```

### 4. Run against a PDF in another folder / 处理其他目录中的 PDF

```bash
docker run --rm -v "/absolute/path/to/files:/work" pdf-bw-color-splitter "your.pdf"
```

Notes / 说明:

- The container does not keep state; `--rm` removes it after each run.
- Generated files are written next to the input PDF on the host machine.
- On Linux, if you want host-friendly file ownership, you can add `-u "$(id -u):$(id -g)"`.
- The examples above use POSIX shell syntax. On Windows PowerShell, adjust the volume path syntax accordingly.

- 容器不会保留状态，`--rm` 会在运行结束后删除容器。
- 输出文件会直接写回宿主机上输入 PDF 所在的目录。
- 在 Linux 上，如果你想让输出文件继承宿主机用户权限，可以额外加 `-u "$(id -u):$(id -g)"`。
- 上面的示例使用的是 POSIX shell 写法；如果你用的是 Windows PowerShell，请按对应语法调整挂载路径。

## Output Files / 输出文件

For an input file named `book.pdf`, the script generates:

对于输入文件 `book.pdf`，脚本会生成：

- Double-sided mode / 双面模式
  - `book_双面_BW.pdf`
  - `book_双面_Color.pdf`
  - `book_双面_拼装指南.txt`
- Single-sided mode / 单面模式
  - `book_单面_BW.pdf`
  - `book_单面_Color.pdf`
  - `book_单面_拼装指南.txt`

The guide file tells you how to pick pages from the B&W stack and the color stack when reassembling the final document.

拼装指南会告诉你在最终整理文档时，应该从黑白堆和彩色堆分别取哪一张。

## Example Workflow / 一个典型使用流程

1. Run the script on the source PDF.
2. Print `*_BW.pdf` in fast black-only mode.
3. Print `*_Color.pdf` in color mode.
4. Follow `*_拼装指南.txt` to merge the printed stacks.

1. 对原始 PDF 运行脚本。
2. 用更快的黑白模式打印 `*_BW.pdf`。
3. 用彩色模式打印 `*_Color.pdf`。
4. 按 `*_拼装指南.txt` 把打印结果拼回去。

## Limitations / 限制说明

- Color detection is based on RGB channel differences, so very subtle tinted pages may need manual checking.
- This tool processes local files only. It does not upload PDFs anywhere.

- 彩页识别基于 RGB 通道差异，极轻微的底色或低饱和度页面可能仍然需要人工复核。
- 这个工具只处理本地文件，不会把 PDF 上传到任何地方。
