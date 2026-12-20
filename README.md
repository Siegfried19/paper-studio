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

不写 `--port` 时用 7838，被占了就往后找空的；写了 `--port` 就只用那一个，被占了就退出。

**从另一台电脑打开同一份**：程序只听本机，所以用 ssh 隧道把端口接过去，两台看的就是同一份文件：

```bash
ssh -N -L 7838:127.0.0.1:7838 <跑着程序的那台>   # 然后在这台的浏览器里开 http://127.0.0.1:7838/
```

## 几页

| 页 | 做什么 |
| --- | --- |
| 首页 | 这台电脑上的几篇论文，一篇一条；加一篇、从列表拿掉（硬盘上的文件不动） |
| 大纲 | `zh/outline.md` 一块一块地显示（标题、段落、列表、表格）。点一下就能改，停手一秒自动存，Esc 撤回 |
| 逐段 | 一节一页：每一段左边中文、中间英文 LaTeX、右边批注。中文改了以后那段标成“要跟着改”；英文对完中文点“标成对上了”；节名和第一段之间写的说明默认收起，点一下展开 |
| 材料 | 论文文件夹里 `notes/` 下面的 Markdown 文件（比如每句话要拿什么证明的表、讨论记录）。左边挑一份，右边和大纲一样一块一块地显示，表格显示成表格，点一下就能改。没有这样的文件时不出现这一页 |
| LaTeX 和 PDF | 左边 Overleaf 副本里的文件，中间编辑器，右边编译出来的 PDF。见下面“LaTeX 和 PDF” |

右上角一个按钮切换界面的语言（默认中文）。只切程序自己的字，论文里写的东西照原样。

文件在外面被改了（别的程序、git、或者 AI 助手直接改文件），开着的页面一秒多以后自己重新载入。正在改的那一格如果在外面也被改了，存的时候会发现、不会盖掉，改的内容留在框里让你复制。

## 一篇论文的文件夹

全是普通的文本文件，人和程序（包括 AI 助手）都能直接读写，改的是同一份。

```
<论文文件夹>/
  paper-studio.json          可选的设置，见下面的表
  zh/outline.md              大纲。第一行 "# " 是论文题目
  zh/01_introduction.md      一节的中文。"# " 那行是节名；每段以 "## ¶ <编号> <标题>" 开头，到下一个 "## " 为止
  zh/comments.md             批注：在 "## <编号>" 下面，一条一行 "- 谁 · 月-日 时:分：话"
  zh/status.json             每段的英文最后一次“对上了”时中文是什么样（存的是哈希）
  notes/*.md                 这篇论文的笔记，在“材料”页里看和改（子文件夹里的也算）
  overleaf/                  Overleaf 项目在这台电脑上的副本：只有这个子文件夹里的东西会上 Overleaf
    main.tex
    en/01_introduction.tex   同一节的英文（和中文同名，扩展名 .tex）。"%% ¶ <编号>" 那一行后面、到下一个空行为止，是那一段的英文
```

`paper-studio.json` 里的键都可以不写，路径都从论文文件夹算起：

| 键 | 意思 | 不写时 |
| --- | --- | --- |
| `name` | 首页上的短名字 | 文件夹的名字 |
| `zh_dir` | 中文的文件夹 | `zh` |
| `overleaf_dir` | Overleaf 的副本是哪个子文件夹 | 空：论文文件夹本身就是副本 |
| `tex_dir` | 各节英文的文件夹 | 副本里的 `sections` |
| `notes_dir` | 笔记的文件夹 | `notes` |

上面那棵树对应 `{"overleaf_dir": "overleaf", "tex_dir": "overleaf/en"}`。

也可以不分子文件夹（`overleaf_dir` 不写）：论文文件夹本身就是 Overleaf 的副本，`zh/`、`paper-studio.json` 和 `main.tex`、`en/` 并排放着，中文和设置靠只在本机的排除名单不上传（见下一节）。分出子文件夹的排法更稳：副本以外的东西根本不在 Overleaf 的 git 里，论文文件夹自己还可以另是一个 git 仓库。

一段的状态：英文没有（或只有 `\pending{…}`）是“英文没写”；中文还是标成对上时的样子是“对上了”；否则是“要跟着改”。

不在页面上也能标对上：`python3 server.py match <文件夹> zh/01_introduction.md intro-2`。

## 和 Overleaf 同步

论文文件夹可以接上 Overleaf 上的项目（走 Overleaf 的 Git 集成）：页面顶上“接上 Overleaf”，贴项目链接。接上以后，`overleaf_dir` 说的那个子文件夹（没有就新建；没写这个键时是论文文件夹本身）就是那个项目在本机的副本，同步只在它里面做。顶上两个按钮：

- **↓ 拉下来**：把 Overleaf 上的新改动（包括合作者在网页上改的）拿下来。打开一篇论文时先自动拉一次。
- **↑ 推上去**：先拉，再把这边的改动送上去。

两边改了同一个文件，就停下来把两边并排给你看，每个文件挑一边留下；挑完以前什么都不合并，两边的内容都还在。

**中文文件夹、`paper-studio.json`、笔记、临时文件从不上传**。分出了子文件夹时，它们在副本的外面，同步碰不到。论文文件夹本身就是副本时，中文文件夹、设置和临时文件写在 `.git/info/exclude` 里，这个文件只在本机，不会传到 Overleaf，合作者看不到这些文件，也看不到排除了什么；这种排法下副本里别的文件都会上传，笔记不要放在里面。

**登录**：用 Overleaf 的 Git 令牌（账号设置 → Git Integration 里生成；一个令牌管所有项目，一年后过期）。第一次同步时页面会要，贴一次，交给这台电脑的 git 凭据保管（Windows 上是系统的凭据管理器；别的系统没设的话用 git 自己的 `store`），以后不再问。令牌不写进论文文件夹，也不写进程序的设置。

要求：电脑上装了 git。

## LaTeX 和 PDF

- **文件**：Overleaf 副本里的文件（藏起来的 `.git` 之类不列；副本以外的中文和笔记不在这一页）。带“主文件”的是有 `\documentclass` 的那几个；文本文件点开在中间改，图片和 PDF 在右边看。
- **编辑器**：LaTeX 上色、行号、自动换行。停手一秒自动存，`Ctrl+S` 马上存，`Ctrl+Enter` 存好再编译，`Ctrl+Z` 撤回，`Ctrl+F` 用浏览器自己的查找。存的时候和别处一样先对版本：文件在外面改过就不盖，改的内容留在框里；没改过就自动载入新的，光标不动。
- **编译**：用这台电脑的 TeX（`latexmk`，默认 pdfLaTeX，和 Overleaf 一样），在“编译哪个”里挑主文件。编译出来的东西（`.aux`、`.log`、PDF）都放在论文文件夹外面的缓存里，不会多出文件、也不会传到 Overleaf：Windows 上 `%LOCALAPPDATA%\paper-studio\build\`，macOS `~/Library/Caches/paper-studio/build/`，别的 `~/.cache/paper-studio/build/`。编译完下面一行写几页、几个错误、几个警告；点错误跳到那个文件的那一行。
- **PDF**：用 pdf.js 画（`web/vendor/pdfjs/`，Apache 2.0）。先画眼前那几页，其余的在后面接着画；重新编译、换文件以后停在原来看的地方。可以放大缩小，也可以在新标签页打开。

要求：编译要装 TeX（TeX Live、MiKTeX 或 MacTeX，带 `latexmk`）。没装的电脑照样能改、能看上次编译的 PDF，“编译”是灰的。

## 安全

只听 `127.0.0.1`；`Host` 不是本机的请求、`Origin` 不是这个页面的 POST 一律拒绝；只读写列表上那几个论文文件夹里面的文件。保存先写临时文件再换上去，文件原来的换行（CRLF 或 LF）保持不变。

## 往下做

1. **中文那一层在几台电脑之间同步**：放进一个私有的 git 仓库，和 Overleaf 一起拉、一起推。
2. **从 PDF 跳回源文件**（SyncTeX，编译时已经生成了 `.synctex.gz`）。

（编辑、编译、看 PDF 这一块的想法来自 [Local-overleaf](https://github.com/aboutberlin/Local-overleaf)。）

## 在 Windows 上

`tools\windows\make_shortcut.ps1` 在桌面上放一个快捷方式（图标是 `web/favicon.ico`）；双击它跑 `tools\windows\start.vbs` → `start.ps1`：没在跑就在后台起服务（用 `pythonw`，不出窗口），再开浏览器。用哪个 Python 可以写在 `%APPDATA%\paper-studio\python.txt` 里（PATH 上第一个不一定是想要的那个）。

## 测试

```bash
python3 -m unittest discover -s tests -t .
```
