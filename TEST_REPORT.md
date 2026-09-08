# 测试报告

日期：2026-09-08。环境：Windows、Python 3.14.3、Keil µVision 5.43.1.0；本机 VSCode 程序资源版本 1.131.0。转换器要求 Python 3.10+，未额外安装 Python 依赖。

## 自动测试

运行 `py -m unittest discover -s tests -v`，**17 项全部通过**。完整输出：[artifacts/tests.txt](artifacts/tests.txt)。

覆盖内容：JSONC 注释/尾逗号/BOM 与字符串中的 URL；短色值与末尾 Alpha 合成；作用域数组/逗号/父作用域、同级覆盖与逐属性继承；主题 include 合并及循环检测；C 与 C++ 作用域选择；C/C++ 和 ASM 编号差异；模板注释、代码模板、CRLF、重复属性与字体保留；显式普通字体样式；反向语言隔离；两个 CLI 和输入文件保护；反向模板不被修改；全局颜色与括号属性隔离。

另外，以仓库 `global.prop` 做 `Keil → VSCode → Keil`，逐项检查 11 个 C/C++、12 个 ASM 普通语法样式，共 **23 个前景色全部一致**。这不是原文件字节级无损往返，也不代表两个词法分析器对任意源码的分类一致。

## 实际文件转换

| 输入 | 输出 | 结果 |
| --- | --- | --- |
| `theme.jsonc` + `global.prop` | [theme.prop](artifacts/theme.prop)、[映射报告](artifacts/theme-report.json) | 成功 |
| `theme2.jsonc` + `global.prop` | [theme2.prop](artifacts/theme2.prop)、[映射报告](artifacts/theme2-report.json) | 成功 |
| `global.prop` | [keil-theme.json](artifacts/keil-theme.json)、[反向报告](artifacts/keil-report.json) | 成功 |
| 本机 VSCode 内置 `dark_plus.json`，含 `dark_vs.json` 继承链 | [dark-plus.prop](artifacts/dark-plus.prop)、[映射报告](artifacts/dark-plus-report.json) | 成功 |

用 `py examples/make_previews.py` 可重新生成仓库样例输出、两个预览工作区和 VSCode 本地主题扩展。内置 Dark+ 测试输入来自本机 `D:/Microsoft VS Code/e4c7e7b1d6/resources/app/extensions/theme-defaults/themes/dark_plus.json`，该位置随安装版本变化。

`theme.jsonc` 的正向关键检查值：

| 元素 | 实际输出 |
| --- | --- |
| 默认前景 / 背景 | `#FFFFFF` / `#002451` |
| 块注释、行注释 | `#7285B7` |
| 数字 | `#FFC58F` |
| 运算符 | `#99FFFF` |
| 关键字 / 预处理 | `#EBBBFF` |
| 字符串 / 字符 | `#D1F1A9` |
| 标识符 | `#FF9DA4` |
| 当前行背景 | `#00346E` |
| `.34` 匹配括号背景 | 保留模板 `#007ACC` |
| `.86` 非活动文本 | 完整保留模板属性 |

## 实际界面验证

已启动安装版 Keil 和 VSCode，并另外复制 Keil 编辑器运行文件到被 Git 忽略的 `artifacts/keil-runtime/` 做主题验证；安装目录的主题文件未替换。测试副本加载生成主题并打开项目内示例源码，不进行编译或烧录。

Keil：在 Colors & Fonts 中核对 All Editors、C/C++ 和 ASM 元素名称；实际看到 C/C++ 的注释、数字、字符串、标识符以及当前行背景按生成配色显示，汇编窗口也显示注释、指令、数字、寄存器与字符串配色。

![Keil C/C++ 转换效果](artifacts/keil-converted.png)

![Keil ASM 转换效果](artifacts/keil-asm-converted.png)

VSCode：独立测试实例启动日志显示 `Code is currently being updated`，因此没有完成独立主题扩展窗口测试。改用已运行的 VSCode 窗口，打开 `artifacts/preview.code-workspace`，将反向生成主题的 `colors` 与 `tokenColors` 分别装入工作区颜色自定义与 TextMate 规则。预览禁用语义高亮和彩虹括号，展示同一 `preview.cpp`。

![Keil → VSCode 的工作区预览](artifacts/vscode-converted.png)

VSCode 的 Developer: Inspect Editor Tokens and Scopes 检查器实际返回：

```text
language: cpp
standard token type: Comment
foreground: #007F00
background: #1E1E1E
textmate scopes:
  comment.line.double-slash.cpp
  source.cpp
matched rule:
  source.cpp comment.line.double-slash
  { "foreground": "#007F00", "fontStyle": "" }
```

这与原 `global.prop` 的 `style.cpp.2` 一致。[检查器截图](artifacts/vscode-inspector.png) 可复核。

也打开了 `source-preview.code-workspace`，显示正向输入的 VSCode 主题，供与 Keil 输出比较：

![VSCode 原主题工作区预览](artifacts/vscode-source.png)

## 验证边界

- 截图是实际应用窗口，不是自行绘制的效果图。Keil 使用输入主题的转换结果；反向 VSCode 截图使用原始 `global.prop`，因此这两张图不是同一输入主题的逐像素比较。
- 工作区预览叠加在 Default Dark Modern 上，基础主题更具体的数字、转义等规则可能继续生效。已提供可独立加载的主题扩展，独立实例测试受本机更新阻塞，不能宣称已经验证。
- GUI 检查是代表性 C/C++ 和 Keil ASM 样例检查，没有逐像素验证所有元素。VSCode ASM 的所有扩展语法、非活动文本、未闭合字符串、括号错误、字体/透明度及语义高亮不宣称完全等价。
- 没有修改原始 `global.prop`、`global_from_vscode.prop`、`theme.jsonc` 或 `theme2.jsonc`。输出和运行时文件均放在项目目录，临时运行环境被 `.gitignore` 排除。
