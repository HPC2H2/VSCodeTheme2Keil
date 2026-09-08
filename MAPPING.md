# Keil 5 ↔ VSCode 主题元素映射

核对日期：2026-09-08。基准：Keil µVision 5.43.1.0，本机 VSCode 资源版本 1.131.0。转换对象是编辑器 `.prop` 与**颜色主题** JSON/JSONC；任意 JSON（例如 `settings.json`）并不是主题。

## 来源与核对

编号依据是本机 `D:/Keilv5/UV4/global.prop.def` 的 `configclass.cpp.element`、`configclass.asm.element`、`configclass.txt.element`，它们直接列出编号和界面标签。已在 Edit → Configuration → Colors & Fonts 核对 [C/C++](artifacts/keil-cpp-elements.png)、[ASM](artifacts/keil-asm-elements.png)、[All Editors](artifacts/keil-colors.png) 界面。

网站交叉核对资料：

- [Keil 官方编辑器深色主题说明](https://www.keil.com/support/docs/3883.htm)：属性文件位置与重启生效流程。
- [Keil 官方编辑器设置](https://www.keil.com/support/man/docs/uv4cl/uv4cl_dg_editsettings.htm)：编辑器显示开关和右边界设置。
- [Scintilla 官方文档](https://scintilla.org/ScintillaDoc.html)：32 是默认样式，34/35 为匹配/不匹配括号。
- [Lexilla 官方 SciLexer.h](https://raw.githubusercontent.com/ScintillaOrg/lexilla/master/include/SciLexer.h)：C/C++、ASM 词法样式号。Keil 特有的 86 以本机配置为准。
- VSCode 官方 [颜色参考](https://code.visualstudio.com/api/references/theme-color)、[语法高亮](https://code.visualstudio.com/api/language-extensions/syntax-highlight-guide)、[语义高亮](https://code.visualstudio.com/api/language-extensions/semantic-highlight-guide)、[颜色主题扩展](https://code.visualstudio.com/api/extension-guides/color-theme)。

下面的 TextMate 对应关系是按元素用途建立的工程映射，不是厂商保证的等价表。已用 VSCode 检查器验证行注释实际作用域 `comment.line.double-slash.cpp source.cpp` 命中生成规则，见 [截图](artifacts/vscode-inspector.png)。

## 全局编辑器颜色

| Keil 属性 / 元素 | VSCode `colors` | 处理 |
| --- | --- | --- |
| `style.cpp.32` 的 `fore` / Text | `editor.foreground` | 反向以 C/C++ 为全局默认 |
| `style.cpp.32` 的 `back` | `editor.background` | 反向以 C/C++ 为全局默认 |
| `style.asm.32` / Default | 同上 | 正向同步；反向无法保留单独 ASM 背景 |
| `style.txt.32` / Default | 同上 | 正向同步；反向无法保留单独 TXT 背景 |
| `selection.fore` / Text Selection 前景 | `editor.selectionForeground` | 缺失时用默认前景 |
| `selection.back` / Text Selection 背景 | `editor.selectionBackground` | 缺失时用浅色 `#ADD6FF` / 深色 `#264F78` 回退 |
| `caret.fore` / Caret Line 前景 | `editorCursor.foreground` | 插入光标；缺失时用默认前景 |
| `caret.back` / Caret Line 背景 | `editor.lineHighlightBackground` | 当前行；缺失时用编辑器背景 |
| `edge.colour` / Right Margin | `editorRuler.foreground` | 缺失时保留模板 |

`caret.back` 不是 `editorCursor.background`（块状光标下面的字符颜色）。`edge.colour` 不是空白字符、缩进线或编辑器边框。`edge.mode=0` 时右边界隐藏；`caretline.visible=0` 时当前行不显示，转换不改变开关。

## C/C++ 全部可配置元素

“→”表示正向按顺序尝试候选；选取第一个具有匹配设置的代表性作用域。父前缀可匹配，例如 `comment` 可匹配 `comment.block`。无匹配时使用编辑器前景。Keil C 与 C++ 共用配置，默认按 `source.cpp` 转换，`--language c` 改为 `source.c`。

| 属性 | Keil 元素 | VSCode 候选作用域 / UI 项 |
| --- | --- | --- |
| `style.cpp.32` | Text | `editor.foreground/background` |
| `style.cpp.4` | Number | `constant.numeric` |
| `style.cpp.10` | Operator, Block, Brackets | `keyword.operator` → `punctuation.section.block` |
| `style.cpp.1` | Block Comment | `comment.block` |
| `style.cpp.2` | Line Comment | `comment.line.double-slash` |
| `style.cpp.5` | Keyword | `keyword.control` → `storage.type` → `storage.modifier` |
| `style.cpp.6` | String | `string.quoted.double` → `string.quoted.other.lt-gt.include` |
| `style.cpp.11` | Identifier | `variable.other.readwrite` → `variable` → `entity.name.function` |
| `style.cpp.9` | Preprocessor | `keyword.control.directive` → `meta.preprocessor` |
| `style.cpp.7` | Character | `string.quoted.single` |
| `style.cpp.34` | Matching Braces | `colors.editorBracketMatch.background` ↔ `back`；保留 `fore` |
| `style.cpp.35` | Mismatched Braces | `colors.editorBracketHighlight.unexpectedBracket.foreground` ↔ `fore`；保留 `back` |
| `style.cpp.16` | User Keyword / Label | `entity.name.label` → `support.type` |
| `style.cpp.12` | Incomplete String | `invalid.illegal.unterminated-string` → `string.quoted.double` |
| `style.cpp.86` | Inactive Text | 无直接对应，保留 |

数字种类、控制/类型/修饰词、变量/函数、用户关键词/标签等在 Keil 会合并，均只能近似。普通括号属于 `.10`；`.34` 不是行注释，`.35` 不是匹配括号，`.36` 不参与映射。预处理与标识符是不同元素。

正向只统一普通词法元素背景；34/35 未提供对应颜色时保留模板，86 始终保留。反向为 token 规则添加 `source.c` 和 `source.cpp` 父作用域。反向 `.12` 只输出首个候选，避免覆盖正常字符串。其特殊背景无法保留。

Keil `.86` 与 `cc.usealpha4inactcode/cc.alphavalue` 涉及非活动代码。VSCode `editorUnnecessaryCode.opacity` 指不必要代码的透明度，语义和生效条件不同，因此不进行假等价转换。

## ASM 全部可配置元素

VSCode 汇编作用域取决于扩展。这里假定 `source.asm`，若使用 `source.arm` 等，应依据检查器调整 `ASM` 表与反向 `roots`。正向按候选顺序尝试，反向仅输出首个，避免回退规则互相覆盖。

| 属性 | Keil 元素 | VSCode 候选作用域 |
| --- | --- | --- |
| `style.asm.32` | Default | `editor.foreground/background` |
| `style.asm.1` | Comment | `comment.line.semicolon` |
| `style.asm.2` | Number | `constant.numeric` |
| `style.asm.3` | String | `string.quoted.double` |
| `style.asm.4` | Operator | `keyword.operator` |
| `style.asm.5` | Identifier | `variable.other` → `entity.name.label` |
| `style.asm.6` | CPU Instruction | `keyword.instruction` → `keyword.control` |
| `style.asm.7` | FPU Instruction | `keyword.instruction.fpu` → `keyword.instruction` |
| `style.asm.9` | Assembler Directive | `keyword.control.directive` → `meta.preprocessor` |
| `style.asm.10` | Assembler Directive Operand | `meta.directive.operand` → `variable.other` |
| `style.asm.11` | Comment Block (e.g. GNU) | `comment.block` |
| `style.asm.12` | Character/String (single quote) | `string.quoted.single` |
| `style.asm.8` | Register / User Keywords / Label | `variable.language.register` → `entity.name.label` |

原脚本把 ASM `.2` 当作关键字、`.6` 当作字符串，均已修正。

## 字体、解析与优先级

`fore` 与 token `foreground` 对应。`bold/italic/underlined` 与 `fontStyle` 的 `bold/italic/underline` 对应；无样式或空字符串正向生成 `notbold/notitalic/notunderlined`，清除旧模板强调。`strikethrough` 无映射。正向保留字体和字号；反向不把字体/字号写进颜色主题。

JSONC 支持注释、尾逗号、UTF-8 BOM、相对 `include`，父子颜色合并，token 规则按父后子顺序合并，检测循环引用。不支持外部 `.tmTheme` 格式的 `tokenColors` 或完整 JSON5 语法。

支持字符串/数组 scope、逗号列表、点分段前缀、有序父作用域；更深、更具体的作用域优先，同优先级后者覆盖，颜色和字体样式逐属性继承。不会把 `commentary` 当成 `comment`。**这不是完整 TextMate 引擎**：仅构造语言根与代表性 token 两层栈，无法模拟所有函数/模板嵌套。排除和组合表达式跳过并报告；合法但不匹配代表性栈的规则自然不会选中。

颜色支持 `#RGB/#RGBA/#RRGGBB/#RRGGBBAA`，Alpha 在末尾，按 `round(alpha × 前景 + (1-alpha) × 编辑器背景)` 合成不透明 RGB。透明编辑器背景本身合成到白底，透明度不可逆。`0x...`、颜色名称及 `$(...)` 属性变量不是已支持的颜色格式。

背景/前景缺失时先用无 scope 的 token 默认值，再按 `type` 回退到浅色 `#FFFFFF/#000000` 或深色 `#1E1E1E/#D4D4D4`；这不是 VSCode 所有运行时默认值的解析器。

## 其余属性：保留但不写入主题

下面覆盖仓库 `.prop` 中其余属性。一些可手工配置到 VSCode 的 `settings.json`，不代表严格等价，也不属于本工具的颜色主题输出。

| Keil 属性/组 | VSCode 概念或说明 |
| --- | --- |
| `indent.automatic` | `editor.autoIndent`，布尔与枚举不同 |
| `virtual.space` | 无完整对应 |
| `view.whitespace/view.endofline` | `editor.renderWhitespace`；换行符显示非直接等价 |
| `code.page` | `files.encoding`；936 与 GBK/GB18030 范围不同 |
| `caretline.visible` | `editor.renderLineHighlight` |
| `highlight.matchingbraces` | `editor.matchBrackets`，不等于彩虹括号 |
| `print.syntax.coloring/use.tab.color` | 打印、标签行为 |
| `create.backup.files/auto.load.ext.modfiles` | 备份和外部修改处理 |
| `save.prj.before.dbg/save.files.before.dbg` | 调试前保存 |
| `function.scanner.project/files/modules` | 函数扫描/符号服务 |
| `syntax.colouring.cpp/asm` | 高亮开关 |
| `use.tab.cpp/asm/use.tabs` | `editor.insertSpaces` 的反义概念 |
| `tabsize.cpp/asm/tabsize` | `editor.tabSize`，按语言配置 |
| `line.margin.visible.cpp/asm/txt` | `editor.lineNumbers` |
| `fold.cpp` | `editor.folding` |
| `monospaced.font.cpp/asm/txt`、`font.*`、样式 `font/size` | `editor.fontFamily/fontSize` 是设置；逐元素字体、点数不能直接搬入主题 |
| `cc.autolist/highlightsyntax/showparameters/triggerlist/triggernumchars/enter.as.fillup` | 补全、诊断与参数提示，需语言扩展 |
| `cc.usealpha4inactcode/alphavalue` | 非活动代码淡化 |
| `autosave/autosave.interval` | `files.autoSave/autoSaveDelay`，模式及单位不同 |
| `edge.mode/edge.column` | `editor.rulers` 的显隐/列号 |
| `template.cpp` | snippets，占位符语法不同 |

VSCode 侧边栏、状态栏、终端、标签页、迷你地图、空白符、缩进线、错误波浪线等无法从这些 Keil 样式推导。Keil 界面还列有 Build Output、Memory、UART 等窗口，但它们不属于这份 `global.prop` 中的 cpp/asm/txt 编辑器样式，不能伪造编号。

## 转换损失

反向关闭 `semanticHighlighting` 并移除模板 `semanticTokenColors`；用户设置仍可强制开启，因此预览工作区也关闭语义高亮和彩虹括号。正向不求值语义规则。

仅对本映射定义内的 23 个普通语法样式前景色验证了精确往返。多对一作用域、跨语言背景、透明度、逐 token 背景、非活动代码和字体差异无法无损还原。模板保留的更具体 token 规则也可能覆盖反向结果。`--report` 提供正向更新值、语法映射、未映射 UI 项和限制说明。
