# VSCodeTheme2Keil
VSCode JSON/JSONC 颜色主题与 Keil µVision 5 `global.prop` 双向转换。Python 3.10+，无第三方依赖。

元素编号已按 Keil 5.43.1 原厂配置和实际界面核对。见 [映射文档](MAPPING.md) 和 [测试报告、截图](TEST_REPORT.md)。

## 使用

```powershell
# VSCode → Keil，兼容原脚本参数
py vscode2keil.py --vscode-theme theme.jsonc --keil-prop global.prop --output converted.prop --report conversion-report.json

# Keil → VSCode
py keil2vscode.py --keil-prop global.prop --output keil-theme.json --name "My Keil Theme" --report reverse-report.json
```

正向可加 `--language c`，按 C 作用域转换；默认按 C++，因为 Keil 两者共用配色。反向可加 `--vscode-theme theme.jsonc` 保留模板的工作台配色，更具体的模板语法规则仍可能优先生效。

统一入口也可用 `py theme_converter.py vscode-to-keil ...` 和 `py theme_converter.py keil-to-vscode ...`。

输出不能覆盖输入。正向保留模板字体、字号、编码、换行、代码模板和其他未映射设置，更新语法颜色和粗体/斜体/下划线。支持 JSONC 注释、尾逗号、BOM 和相对 `include`；无需安装 `json5`。

## 应用与预览

Keil：关闭 µVision，备份安装目录 `UV4/global.prop`，用生成文件替换它后重新打开。保留原厂 `global.prop.def`，它提供其余默认配置。

VSCode：输出是颜色主题文件，直接打开 JSON 不会应用主题。可通过主题扩展的 `contributes.themes` 注册，或使用项目提供的预览工作区：

```powershell
py examples/make_previews.py
code artifacts/preview.code-workspace
```

打开 `examples/preview.cpp` 查看原 Keil 配色的反向转换。`artifacts/source-preview.code-workspace` 展示 `theme.jsonc` 原主题，`artifacts/theme.prop` 是同一主题的 Keil 输出。工作区预览叠加在 Default Dark Modern 上，可能保留其更具体的规则。

按独立主题加载生成的预览扩展：

```powershell
code --new-window --extensionDevelopmentPath="$PWD/artifacts/vscode-preview" "$PWD/examples/preview.cpp"
```

在主题选择器选择 **Keil Converted** 或 **VSCode Source**。若 VSCode 正在更新，应等更新完成后再启动新实例。ASM 高亮还取决于安装的汇编语法扩展。

## 测试

```powershell
py -m unittest discover -s tests -v
py examples/make_previews.py
```

转换是有损的：VSCode 语义高亮、复杂作用域栈和工作台颜色，以及 Keil 非活动文本和逐元素字体等无法一一对应。`--report` 输出实际映射及限制说明。
