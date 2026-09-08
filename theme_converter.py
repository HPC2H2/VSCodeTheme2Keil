"""Dependency-free, approximate editor-theme conversion. Python >= 3.10."""
import argparse
import copy
import json
import re
from pathlib import Path

# Keil 5.43.1 global.prop.def configclass.*.element; scopes in preference order.
CPP = {
    4: ("Number", ["constant.numeric"]),
    10: ("Operator, Block, Brackets", ["keyword.operator", "punctuation.section.block"]),
    1: ("Block Comment", ["comment.block"]),
    2: ("Line Comment", ["comment.line.double-slash"]),
    5: ("Keyword", ["keyword.control", "storage.type", "storage.modifier"]),
    6: ("String", ["string.quoted.double", "string.quoted.other.lt-gt.include"]),
    11: ("Identifier", ["variable.other.readwrite", "variable", "entity.name.function"]),
    9: ("Preprocessor", ["keyword.control.directive", "meta.preprocessor"]),
    7: ("Character", ["string.quoted.single"]),
    16: ("User Keyword / Label", ["entity.name.label", "support.type"]),
    12: ("Incomplete String", ["invalid.illegal.unterminated-string", "string.quoted.double"]),
}
ASM = {
    1: ("Comment", ["comment.line.semicolon"]),
    2: ("Number", ["constant.numeric"]),
    3: ("String", ["string.quoted.double"]),
    4: ("Operator", ["keyword.operator"]),
    5: ("Identifier", ["variable.other", "entity.name.label"]),
    6: ("CPU Instruction", ["keyword.instruction", "keyword.control"]),
    7: ("FPU Instruction", ["keyword.instruction.fpu", "keyword.instruction"]),
    9: ("Assembler Directive", ["keyword.control.directive", "meta.preprocessor"]),
    10: ("Assembler Directive Operand", ["meta.directive.operand", "variable.other"]),
    11: ("Comment Block", ["comment.block"]),
    12: ("Character/String (single quote)", ["string.quoted.single"]),
    8: ("Register / User Keywords / Label", ["variable.language.register", "entity.name.label"]),
}
UI = {
    "selection.fore": "editor.selectionForeground",
    "selection.back": "editor.selectionBackground",
    "caret.fore": "editorCursor.foreground",
    "caret.back": "editor.lineHighlightBackground",
    "edge.colour": "editorRuler.foreground",
}
SPECIAL = {
    (34, "back"): "editorBracketMatch.background",
    (35, "fore"): "editorBracketHighlight.unexpectedBracket.foreground",
}


def jsonc_loads(raw):
    """Remove comments/trailing commas outside strings, preserving line numbers."""
    pattern = r'"(?:\\.|[^"\\])*"|//[^\r\n]*|/\*[\s\S]*?\*/'
    raw = re.sub(pattern, lambda m: m[0] if m[0].startswith('"') else
                 re.sub(r'[^\r\n]', ' ', m[0]), raw.lstrip('\ufeff'))
    raw = re.sub(r'"(?:\\.|[^"\\])*"|,(?=\s*[}\]])',
                 lambda m: ' ' if m[0] == ',' else m[0], raw)
    return json.loads(raw)


def load_vscode_theme(path, chain=()):
    path = Path(path).resolve()
    if path in chain:
        raise ValueError("Theme include cycle: " + " -> ".join(map(str, (*chain, path))))
    data = jsonc_loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("Theme root must be an object")
    if "include" in data:
        parent = load_vscode_theme(path.parent / data["include"], (*chain, path))
        result = {**parent, **data}
        for key in ("colors", "semanticTokenColors"):
            result[key] = {**parent.get(key, {}), **data.get(key, {})}
        result["tokenColors"] = parent.get("tokenColors", []) + data.get("tokenColors", [])
        data = result
        data.pop("include", None)
    if not isinstance(data.get("colors", {}), dict):
        raise ValueError("colors must be an object")
    if not isinstance(data.get("tokenColors", []), list):
        raise ValueError("External tmTheme tokenColors are unsupported; supply inline tokenColors")
    for rule in data.get("tokenColors", []):
        if not isinstance(rule, dict) or not isinstance(rule.get("settings", {}), dict):
            raise ValueError("Each tokenColors entry must be an object with settings")
        if not isinstance(rule.get('settings', {}).get('fontStyle', ''), str):
            raise ValueError('fontStyle must be a string')
        scope = rule.get("scope", [])
        if not isinstance(scope, (str, list)) or (isinstance(scope, list) and
                                                any(not isinstance(s, str) for s in scope)):
            raise ValueError("scope must be a string or an array of strings")
    return data


def color(value, background="#FFFFFF"):
    """#RGB/#RGBA/#RRGGBB/#RRGGBBAA -> opaque RGB. Alpha is last."""
    if not isinstance(value, str) or not re.fullmatch(r'#[\da-fA-F]{3,8}', value):
        raise ValueError(f"Invalid color: {value!r}")
    h = value[1:]
    if len(h) in (3, 4):
        h = ''.join(c * 2 for c in h)
    if len(h) not in (6, 8):
        raise ValueError(f"Invalid color: {value!r}")
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    if len(h) == 8:
        bg = color(background)
        alpha = int(h[6:8], 16) / 255
        rgb = [int(v * alpha + int(bg[1 + i * 2:3 + i * 2], 16) * (1-alpha) + .5)
               for i, v in enumerate(rgb)]
    return '#' + ''.join(f'{v:02X}' for v in rgb)


def parse_prop(text):
    return dict(re.findall(r'^\s*([\w.]+)\s*=([^\r\n]*)', text, re.M))


def style(value):
    return dict((part.strip().split(':', 1) + [''])[:2]
                for part in value.split(',') if part.strip())


def render_style(attrs):
    return ','.join(k + (':' + v if v else '') for k, v in attrs.items())


def patch_prop(text, updates):
    """Replace only named properties/attributes; preserve other lines and CRLF."""
    pending = dict(updates)
    lines = []
    newline = '\r\n' if '\r\n' in text else '\n'
    for line in text.splitlines(keepends=True):
        match = re.match(r'^(\s*)([\w.]+)(\s*=\s*)([^\r\n]*)(\r?\n)?$', line)
        if match and match[2] in updates:
            key, value = match[2], updates[match[2]]
            if isinstance(value, dict):
                value = render_style({**style(match[4]), **value})
            line = match[1] + key + match[3] + value + (match[5] or '')
            pending.pop(key, None)
        lines.append(line)
    result = ''.join(lines)
    for key, value in pending.items():
        if result and not result.endswith(('\n', '\r')):
            result += newline
        if isinstance(value, dict):
            value = render_style(value)
        result += f'{key}={value}{newline}'
    return result


def selectors(rule):
    scopes = rule.get('scope') or []
    if isinstance(scopes, str):
        scopes = [scopes]
    return [s.strip() for part in scopes for s in part.split(',') if s.strip()]


def token_settings(rules, target, language):
    """Subset: dotted prefixes/ordered parent scopes; later equal-specificity wins."""
    stack = [f'source.{language}', target + f'.{language}']
    matched = []
    for index, rule in enumerate(rules):
        sels = selectors(rule)
        if not sels:
            matched.append(((-1, 0, (), index), rule.get('settings', {})))
        for selector in sels:
            if not re.fullmatch(r'[\w.-]+(?:\s+[\w.-]+)*', selector):
                continue
            parts = selector.split()
            pos, ok, terminal_pos = len(stack) - 1, True, None
            for part in reversed(parts):
                while pos >= 0 and not (stack[pos] == part or stack[pos].startswith(part + '.')):
                    pos -= 1
                if pos < 0:
                    ok = False
                    break
                if terminal_pos is None:
                    terminal_pos = pos
                pos -= 1
            if ok:
                matched.append(((terminal_pos, len(parts[-1].split('.')),
                                 tuple(len(p.split('.')) for p in reversed(parts[:-1])), index),
                                rule.get('settings', {})))
    result = {}
    for _, settings in sorted(matched, key=lambda x: x[0]):
        result.update(settings)
    return result


def warnings_for(theme):
    notes = ["Conversion is approximate: multiple VS Code scopes collapse into one Keil style.",
             "ASM scopes depend on the installed grammar (source.asm assumed).",
             "Semantic tokens are not evaluated; conversion uses TextMate tokenColors."]
    unsupported = sorted({s for r in theme.get('tokenColors', []) for s in selectors(r)
                          if not re.fullmatch(r'[\w.-]+(?:\s+[\w.-]+)*', s)})
    if unsupported:
        notes.append("Skipped complex selectors: " + ', '.join(unsupported))
    return notes


def vscode_to_keil(theme, template, language='cpp'):
    colors, rules = theme.get('colors', {}), theme.get('tokenColors', [])
    defaults = token_settings([r for r in rules if not selectors(r)], '', 'cpp')
    light = theme.get('type') in ('light', 'hcLight')
    bg = color(colors.get('editor.background') or defaults.get('background') or
               ('#FFFFFF' if light else '#1E1E1E'))
    fg = color(colors.get('editor.foreground') or defaults.get('foreground') or
               ('#000000' if light else '#D4D4D4'), bg)
    updates = {}
    report = {'direction': 'vscode-to-keil', 'warnings': warnings_for(theme), 'mapped': {}}
    for lang in ('cpp', 'asm', 'txt'):
        updates[f'style.{lang}.32'] = {'fore': fg, 'back': bg}
    for lang, table in (('cpp', CPP), ('asm', ASM)):
        for number, (label, scopes) in table.items():
            settings, selected = {}, None
            for scope in scopes:
                candidate = token_settings(rules, scope, language if lang == 'cpp' else lang)
                if candidate:
                    settings, selected = candidate, scope
                    break
            attrs = {'fore': color(settings.get('foreground', fg), bg), 'back': bg}
            flags = settings.get('fontStyle', '').split()
            for flag in ('bold', 'italic', 'underlined'):
                positive = ('underline' if flag == 'underlined' else flag) in flags
                attrs[flag if positive else 'not' + flag] = ''
            updates[f'style.{lang}.{number}'] = attrs
            report['mapped'][f'style.{lang}.{number}'] = {'element': label, 'scope': selected,
                                                        'foreground': attrs['fore']}
    props = parse_prop(template)
    for key, attrs in updates.items():
        old = style(props.get(key, ''))
        for flag in ('bold', 'italic', 'underlined'):
            if flag in attrs or 'not' + flag in attrs:
                old.pop(flag, None)
                old.pop('not' + flag, None)
        old.update(attrs)
        updates[key] = render_style(old)
    for key, vscode in UI.items():
        if key == 'edge.colour' and not colors.get(vscode):
            continue
        fallback = fg if key.endswith('fore') else bg
        if key == 'selection.back':
            fallback = '#ADD6FF' if light else '#264F78'
        updates[key] = color(colors.get(vscode) or fallback, bg)
    for (number, attr), vscode in SPECIAL.items():
        if colors.get(vscode):
            updates[f'style.cpp.{number}'] = {attr: color(colors[vscode], bg)}
    report['warnings'] += [
        'Preserved unmapped styles (including cpp.86 and brace attributes without a counterpart), fonts, and editor settings.',
        'Alpha colors are composited over editor.background; token backgrounds are not mapped.']
    report['source_language'] = language
    report['updates'] = updates
    report['unmapped_colors'] = sorted(set(colors) - set(UI.values()) - set(SPECIAL.values()) -
                                       {'editor.background', 'editor.foreground'})
    return patch_prop(template, updates), report


def keil_to_vscode(prop, template=None, name='Keil Converted'):
    props = parse_prop(prop)
    base = style(props.get('style.cpp.32', ''))
    bg = color(base.get('back', '#FFFFFF'))
    fg = color(base.get('fore', '#000000'), bg)
    theme = copy.deepcopy(template or {})
    theme.pop('include', None)
    theme.update({'$schema': 'vscode://schemas/color-theme', 'name': name,
                  'type': 'light' if sum(int(bg[i:i+2], 16) * w for i, w in
                                          ((1, .2126), (3, .7152), (5, .0722))) > 128 else 'dark',
                  'semanticHighlighting': False})
    theme.pop('semanticTokenColors', None)
    colors = theme.setdefault('colors', {})
    colors.update({'editor.background': bg, 'editor.foreground': fg})
    for key, vscode in UI.items():
        if key in props:
            colors[vscode] = color(props[key].strip(), bg)
    for (number, attr), vscode in SPECIAL.items():
        attrs = style(props.get(f'style.cpp.{number}', ''))
        if attr in attrs:
            colors[vscode] = color(attrs[attr], bg)
    rules = theme.setdefault('tokenColors', [])
    mapped = {}
    for lang, table in (('cpp', CPP), ('asm', ASM)):
        roots = ('c', 'cpp') if lang == 'cpp' else ('asm',)
        for number, (label, scopes) in table.items():
            key = f'style.{lang}.{number}'
            if key not in props:
                continue
            attrs = style(props[key])
            inherited = {**base, **style(props.get(f'style.{lang}.32', '')), **attrs}
            flags = []
            for k, v in (('bold', 'bold'), ('italic', 'italic'), ('underlined', 'underline')):
                levels = (attrs, style(props.get(f'style.{lang}.32', '')), base)
                effective = next((level for level in levels if k in level or 'not' + k in level), {})
                if k in effective and 'not' + k not in effective:
                    flags.append(v)
            settings = {'foreground': color(inherited.get('fore', fg), bg), 'fontStyle': ' '.join(flags)}
            # Avoid incomplete-string fallback overriding normal strings in reverse.
            out_scopes = scopes[:1] if lang == 'asm' or number == 12 else scopes
            rules.append({'name': f'Keil {key}: {label}',
                          'scope': [f'source.{root} {s}' for root in roots for s in out_scopes],
                          'settings': settings})
            mapped[key] = settings
    return theme, {'direction': 'keil-to-vscode', 'mapped': mapped, 'warnings': [
        'C++ default foreground/background represents all editors; distinct ASM/TXT backgrounds cannot be represented.',
        'cpp.34 foreground, cpp.35 background, cpp.86, per-token backgrounds and per-style fonts have no direct theme equivalent.',
        'Semantic highlighting disabled so language servers do not replace the converted colors.',
        'Mapping is approximate; ASM requires a grammar with matching source.asm scopes.',
        'Existing VS Code template rules are retained; more-specific rules can override generated rules.',
        'Editor behavior (tabs, code page, completion, alpha fading) is not part of a VS Code color theme.']}


def read_prop(path):
    raw = Path(path).read_bytes()
    for encoding in ('utf-8-sig', 'gb18030'):
        try:
            return raw.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    raise ValueError(f'Cannot decode property file: {path}')


def cli(direction=None):
    parser = argparse.ArgumentParser(description=__doc__)
    if direction is None:
        parser.add_argument('direction', choices=['vscode-to-keil', 'keil-to-vscode'])
    parser.add_argument('--keil-prop', required=True, type=Path)
    parser.add_argument('--vscode-theme', type=Path, help='Source theme, or optional reverse-conversion template')
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--report', type=Path, help='Write JSON mapping and loss report')
    parser.add_argument('--name', default='Keil Converted')
    parser.add_argument('--language', choices=('cpp', 'c'), default='cpp',
                        help='Representative C/C++ TextMate source language for forward conversion')
    args = parser.parse_args()
    direction = direction or args.direction
    try:
        inputs = {args.keil_prop.resolve()}
        if args.vscode_theme:
            inputs.add(args.vscode_theme.resolve())
        if args.output.resolve() in inputs or (args.report and args.report.resolve() in inputs | {args.output.resolve()}):
            raise ValueError('Output/report must be separate from inputs and each other')
        prop, encoding = read_prop(args.keil_prop)
        theme = load_vscode_theme(args.vscode_theme) if args.vscode_theme else None
        if direction == 'vscode-to-keil':
            if theme is None:
                raise ValueError('--vscode-theme is required for vscode-to-keil')
            result, report = vscode_to_keil(theme, prop, args.language)
            if encoding == 'utf-8-sig' and not args.keil_prop.read_bytes().startswith(b'\xef\xbb\xbf'):
                encoding = 'utf-8'
            payload = result.encode(encoding)
        else:
            result, report = keil_to_vscode(prop, theme, args.name)
            payload = (json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
        args.output.write_bytes(payload)
        if args.report:
            args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'Generated: {args.output}')
        for warning in report['warnings']:
            print('Note: ' + warning)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    cli()
