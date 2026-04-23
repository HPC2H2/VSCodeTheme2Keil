# -*- coding: utf-8 -*-
"""
vscode2keil.py
把 VS Code 主题 (JSON / JSONC) 转换为 Keil uVision5 的 global.prop。
需要安装 json5：pip install json5
"""

import json5
import re
import argparse
from pathlib import Path


# --------------------------------------------------------------
# 1. 颜色格式转换
# --------------------------------------------------------------

def hex_to_keil(hex_color: str) -> str:
    """#RRGGBB 或 #RRGGBBAA → 0xRRGGBB（如果你以后要用 0x 格式可以用这个）"""
    if not hex_color:
        return ""
    hex_color = hex_color.strip().lstrip("#")
    if len(hex_color) == 8:  # 可能带 Alpha
        hex_color = hex_color[2:]
    return f"0x{hex_color.upper()}"


def hex_to_hash(hex_color: str) -> str:
    """#RRGGBB 或 #RRGGBBAA → #RRGGBB（Keil 当前 global.prop 实际用到的格式）"""
    if not hex_color:
        return ""
    hex_color = hex_color.strip()
    if not hex_color.startswith("#"):
        hex_color = "#" + hex_color.lstrip("#")
    if len(hex_color) == 9:  # #RRGGBBAA
        hex_color = hex_color[:7]
    return hex_color.upper()


# --------------------------------------------------------------
# 2. 读取 VS Code 主题（支持 JSONC）
# --------------------------------------------------------------

def load_vscode_theme(path: Path) -> dict:
    """使用 json5 直接解析 JSONC（支持 //、/* */ 注释）。"""
    raw = path.read_text(encoding="utf-8-sig")
    return json5.loads(raw)


# --------------------------------------------------------------
# 3. 从 tokenColors 中抽取特定 scope 的前景色
# --------------------------------------------------------------

def extract_token_color(token_colors, target_scope):
    """返回 tokenColors 中第一个匹配 target_scope（子串匹配）的 foreground。"""
    if isinstance(target_scope, str):
        target_scope = [target_scope]

    for entry in token_colors:
        scopes = entry.get("scope")
        if not scopes:
            continue
        if isinstance(scopes, str):
            scopes = [scopes]

        # 任意目标子串出现在任意 scope 中即为匹配
        if any(t in s for t in target_scope for s in scopes):
            fg = entry.get("settings", {}).get("foreground")
            if fg:
                return fg
    return None


# --------------------------------------------------------------
# 4. 构建 VS Code → Keil 的映射表
# --------------------------------------------------------------

def build_color_map(vscode_json: dict) -> dict:
    """
    把 VS Code 主题颜色映射到 Keil 的 style.cpp.xx 键。
    - 所有颜色均转成 #RRGGBB（Keil 需要的形式）。
    - 背景统一为 editor.background（后面统一处理）。
    """
    colors = vscode_json.get("colors", {})
    token_colors = vscode_json.get("tokenColors", [])

    cmap = {}

    # -------------------------------------------------
    # 1) 统一背景（后面 replace_in_prop 会把所有 back:#XXXXXX 替换为此颜色）
    # -------------------------------------------------
    editor_bg = colors.get("editor.background", "#1E1E1E")
    cmap["__editor_bg__"] = hex_to_hash(editor_bg)          # 只作内部占位，不直接写入 prop

    # -------------------------------------------------
    # 2) 选区 / 光标 / 边框（这些在 Keil 中是普通键，不是 style.xx）
    # -------------------------------------------------
    selection_bg = colors.get("editor.selectionBackground") or colors.get("editor.background")
    selection_fg = colors.get("editor.selectionForeground") or colors.get("editor.foreground")
    caret_fg = colors.get("editorCursor.foreground") or colors.get("editor.foreground")
    caret_bg = colors.get("editorCursor.background") or colors.get("editor.background") or caret_fg
    edge_col = (colors.get("editorWhitespace.foreground") or
                colors.get("editorIndentGuide.background1") or
                colors.get("editor.foreground"))

    if selection_bg:
        cmap["selection.back"] = hex_to_hash(selection_bg)
    if selection_fg:
        cmap["selection.fore"] = hex_to_hash(selection_fg)
    if caret_fg:
        cmap["caret.fore"] = hex_to_hash(caret_fg)
    if caret_bg:
        cmap["caret.back"] = hex_to_hash(caret_bg)
    if edge_col:
        cmap["edge.colour"] = hex_to_hash(edge_col)

    # -------------------------------------------------
    # 3) C/C++ 语法高亮映射（对应 Keil 的 style.cpp.xx）
    # -------------------------------------------------
    syntax_map_cpp = {
        # 关键字
        "style.cpp.5":  "keyword",
        # 字符串（包括头文件名）
        "style.cpp.6":  "string",                     # 这里 VS Code 把头文件名当作普通 string
        # 块注释
        "style.cpp.1":  "comment.block",
        # 行注释
        "style.cpp.34": "comment.line",
        # 数字
        "style.cpp.4":  "constant.numeric",
        # 运算符、括号
        "style.cpp.11": "keyword.operator",
        # 预处理指令 / 标识符（Keil 把两者共用 style.cpp.9）
        "style.cpp.9":  "preprocessor",   # 若 VS Code 中没有 preprocessor，则 fallback 到 identifier
        # 匹配/不匹配的大括号（如果主题提供对应 scope）
        "style.cpp.35": "brace.match",
        "style.cpp.36": "brace.unmatched",
    }

    for keil_key, vscode_scope in syntax_map_cpp.items():
        # 先尝试精确匹配；如果找不到则尝试更宽松的子串匹配
        color = extract_token_color(token_colors, vscode_scope)
        if not color:
            # 对于 identifier / preprocessor 共用的情况，尝试两种都找
            if vscode_scope == "preprocessor":
                color = extract_token_color(token_colors, "identifier")
        if color:
            cmap[keil_key] = hex_to_hash(color)

    # -------------------------------------------------
    # 4) ASM 语法（保持原来的映射，若你不需要可删掉）
    # -------------------------------------------------
    syntax_map_asm = {
        "style.asm.2": "keyword",
        "style.asm.6": "string",
        "style.asm.1": "comment",
    }
    for keil_key, vscode_scope in syntax_map_asm.items():
        col = extract_token_color(token_colors, vscode_scope)
        if col:
            cmap[keil_key] = hex_to_hash(col)

    return cmap


# --------------------------------------------------------------
# 5. 在原始 global.prop 中替换颜色
# --------------------------------------------------------------

def replace_in_prop(content: str, mapping: dict) -> str:
    """
    把 global.prop 中对应键的颜色替换掉，并统一所有 style.xxx 的 back:#XXXXXX 为 editor.background。
    """
    # ---------- 普通键（selection, caret, edge） ----------
    for keil_key, color_value in mapping.items():
        if keil_key.startswith("__"):          # __editor_bg__ 只用于后面的统一处理
            continue
        if keil_key.startswith("style."):
            # 样式行：style.xxx=...fore:#XXXXXX,back:#YYYYYY
            pattern = rf"({re.escape(keil_key)}\s*=\s*.*?\bfore:)(#[0-9A-Fa-f]{{6}})"
            regex = re.compile(pattern, flags=re.IGNORECASE)
            content, _ = regex.subn(lambda m: m.group(1) + color_value, content)
        else:
            # 普通键：key=value（可能是 0xXXXXXX 或 #XXXXXX）
            pattern = rf"({re.escape(keil_key)}\s*=\s*)(0x[0-9A-Fa-f]{{6}}|#[0-9A-Fa-f]{{6}})"
            regex = re.compile(pattern, flags=re.IGNORECASE)
            content, cnt = regex.subn(lambda m: m.group(1) + color_value, content)
            if cnt == 0:          # 如果原文件里根本没有这行，就追加
                content += f"\n{keil_key}={color_value}"

    # ---------- 统一所有 style.xxx 的背景 ----------
    editor_bg = mapping.get("__editor_bg__")
    if editor_bg:
        # 匹配所有 style.xxx=…back:#xxxxxx
        pattern = r"(style\.(?:cpp|asm|txt)\.\d+\s*=\s*.*?\bback:)(#[0-9A-Fa-f]{6})"
        regex = re.compile(pattern, flags=re.IGNORECASE)
        content, _ = regex.subn(lambda m: m.group(1) + editor_bg, content)

    return content




# --------------------------------------------------------------
# 6. 主入口
# --------------------------------------------------------------

# --------------------------------------------------------------
# 6. 主入口
# --------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="Convert a VS Code theme (JSON/JSONC) into a Keil uVision5 global.prop file."
    )
    parser.add_argument(
        "--vscode-theme",
        required=True,
        type=Path,
        help="Path to the VS Code theme JSON/JSONC file.",
    )
    parser.add_argument(
        "--keil-prop",
        required=True,
        type=Path,
        help="Path to the original Keil global.prop (used as a template).",
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Path where the generated global.prop will be written.",
    )

    args = parser.parse_args()

    # 读取 VS Code 主题
    vscode_json = load_vscode_theme(args.vscode_theme)

    # 构建颜色映射表
    color_map = build_color_map(vscode_json)

    # 读取原始 Keil global.prop（这里请用你“有效”的 VSCode 风格那份做模板）
    original_prop = args.keil_prop.read_text(encoding="utf-8")

    # 替换颜色
    new_prop = replace_in_prop(original_prop, color_map)

    # 写入输出文件
    args.output.write_text(new_prop, encoding="utf-8")

    print(f"生成完成 → {args.output}")
    print("已写入的键值：")
    for k, v in color_map.items():
        print(f"  {k} = {v}")


if __name__ == "__main__":
    main()

