# 论文工作台 · Paper Studio

在自己电脑上跑、在浏览器里用的写论文的小程序：先用中文写大纲和每一段，再写英文 LaTeX，一段对一段地看两边对不对得上。只用 Python 自带的东西，Windows、Linux、macOS 都能跑。

*A small local web app for writing a paper Chinese-first: an editable outline, and each paragraph's Chinese next to its English LaTeX with a flag when the English has fallen behind the Chinese. Python standard library only; runs on Windows, Linux and macOS. The interface switches between Chinese and English with one button.*

## 怎么用

```bash
python3 server.py            # Windows 上：python server.py
```

浏览器会打开 `http://127.0.0.1:7838/`。首页“加一篇”里贴一个论文文件夹的路径，点“打开”。

也可以在命令行里加：`python3 server.py add <文件夹>`。

要求：Python 3.8 以上，不用装别的包。

## 几页

| 页 | 做什么 |
| --- | --- |
| 首页 | 这台电脑上的几篇论文，一篇一条；加一篇、从列表拿掉（硬盘上的文件不动） |
| 大纲 | `zh/outline.md` 一块一块地显示（标题、段落、列表、表格）。点一下就能改，停手一秒自动存，Esc 撤回 |
| 逐段 | 一节一页：每一段左边中文、中间英文 LaTeX、右边批注。中文改了以后那段标成“要跟着改”；英文对完中文点“标成对上了” |
| LaTeX 和 PDF | 还没做 |

右上角一个按钮切换界面的语言（默认中文）。只切程序自己的字，论文里写的东西照原样。

文件在外面被改了（别的程序、git、或者 AI 助手直接改文件），开着的页面一秒多以后自己重新载入。正在改的那一格如果在外面也被改了，存的时候会发现、不会盖掉，改的内容留在框里让你复制。

## 一篇论文的文件夹

全是普通的文本文件，人和程序（包括 AI 助手）都能直接读写，改的是同一份。

```
<论文文件夹>/
  paper-studio.json          可选：{"name": 首页上的短名字, "zh_dir": "zh", "tex_dir": "en"}
  zh/outline.md              大纲。第一行 "# " 是论文题目
  zh/01_introduction.md      一节的中文。"# " 那行是节名；每段以 "## ¶ <编号> <标题>" 开头，到下一个 "## " 为止
  zh/comments.md             批注：在 "## <编号>" 下面，一条一行 "- 谁 · 月-日 时:分：话"
  zh/status.json             每段的英文最后一次“对上了”时中文是什么样（存的是哈希）
  en/01_introduction.tex     同一节的英文（和中文同名，扩展名 .tex）。"%% ¶ <编号>" 那一行后面、到下一个空行为止，是那一段的英文
```

一段的状态：英文没有（或只有 `\pending{…}`）是“英文没写”；中文还是标成对上时的样子是“对上了”；否则是“要跟着改”。

不在页面上也能标对上：`python3 server.py match <文件夹> zh/01_introduction.md intro-2`。

## 安全

只听 `127.0.0.1`；`Host` 不是本机的请求、`Origin` 不是这个页面的 POST 一律拒绝；只读写列表上那几个论文文件夹里面的文件。保存先写临时文件再换上去，文件原来的换行（CRLF 或 LF）保持不变。

## 往下做

1. **和 Overleaf 同步**：走 Overleaf 的 Git 集成，两个按钮“拉下来”“推上去”；两边改了同一处就停下来并排给人挑，不自动合并。登录用 Overleaf 的 Git 令牌（账号设置里生成，一个令牌管所有项目，一年后过期）：每台电脑第一次同步时填一次，交给系统自己的凭据保管，不写进任何文件。打开一篇时先自动拉一次。
2. **LaTeX 和 PDF**：改 .tex、用本机的 TeX 编译、看 PDF。编辑器和 PDF 预览打算照 [Local-overleaf](https://github.com/aboutberlin/Local-overleaf)（MIT）的做法。
3. **在 Windows 上双击就能开**的启动脚本。

## 测试

```bash
python3 -m unittest discover -s tests -t .
```
