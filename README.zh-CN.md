# 逐字输入工具

[English](README.md)

轻量、离线的 Windows 工具：先准备文字，再把它逐字发送到你选定的文本编辑器。工具发送 Windows 键盘事件，不通过粘贴或网络发送。

## 下载 Windows x64 版

[直接下载 TextTyper-windows-x64.exe](https://github.com/bryanbychen/text-typer/releases/download/v1.0.0/TextTyper-windows-x64.exe) · [发布说明与校验和](https://github.com/bryanbychen/text-typer/releases/tag/v1.0.0)。
下载 `TextTyper-windows-x64.exe` 后双击打开，不用安装 Python。
程序未签名，Windows 可能显示 SmartScreen 提示；请先对照发布页附带的
`SHA256SUMS.txt` 核对文件。

## 实际界面

![Windows 逐字输入工具显示虚构的中文草稿、预览、速度与开始按钮](docs/images/text-typer-zh.png)

截图来自 Windows 上实际运行的 Tk 界面，使用虚构文字和假按键后端，未向其他应用发出输入。

## 从源码运行

1. 在 Windows 上安装 Python 3.10 或更高版本，勾选 Tcl/Tk；不需要额外安装 pip 依赖。
2. 在仓库目录打开 PowerShell，运行：

   ```powershell
   py -3 text_typer.pyw
   ```

   如果 py 不可用，但 python 能运行 Python 3，也可运行 python text_typer.pyw。也可以运行 `启动逐字输入工具.bat`。

3. 打开空白的本机编辑器，例如记事本。输入 `你好，Hello!`，在预览中核对后点「开始逐字输入」，在倒计时结束前点中编辑器。
4. 长按 **F8** 直到停止，也可以切换到另一个前台窗口。工具窗口可见时，可点「停止」或按 **Esc**。

## 功能和边界

- 先看预览和字符数；没有明确点击「开始逐字输入」前不发送按键。
- 首启默认英文，可选简体中文并记住选择。界面语言不影响输入中文或其他 Unicode 字符。
- 准备时间 **2–30 秒**（默认 5 秒），每字符间隔 **20–1,000 毫秒**（默认 80 毫秒）；实际发送可能受 Windows 调度影响。
- Tab 按每 4 列的制表位展开。多行文字需要主动勾选允许发送 **Enter**：换行可能提交表单。
- 不联网、不保存草稿；发送文字不使用剪贴板。仅在 `%LOCALAPPDATA%\TextTyper\settings.json` 保存界面语言。

仅用于允许这类输入的应用和输入框。工具只能判断前台**窗口**，无法判断窗口内的具体输入框。输入时不要切换同窗口内的字段，不要输入密码或私密内容。工具不会绕过系统或应用设置的输入限制。

## 测试与设计

[便携版构建与 Windows 验证说明](packaging/README.md)。

运行 `py -3 -m unittest discover -s tests -v`。测试用假的按键目标验证取消、失焦、文字准备和语言保存，不会向系统发送真实按键。

布局借鉴了[微软 Windows 布局与间距指南](https://learn.microsoft.com/en-us/windows/apps/design/style/spacing)。参考了 [Fluent System Icons](https://github.com/microsoft/fluentui-system-icons/blob/main/LICENSE)（MIT）和 [Lucide](https://github.com/lucide-icons/lucide/blob/main/LICENSE)（ISC，有列明的例外），但没有打包第三方图标、插画、字体或 Dayperch 代码。原项目：[bryanbychen](https://github.com/bryanbychen)。本仓库尚未声明项目许可证。
