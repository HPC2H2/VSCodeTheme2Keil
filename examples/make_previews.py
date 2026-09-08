"""Rebuild example conversions/reports and a VS Code preview extension/workspace."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import theme_converter as tc


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    out = ROOT/'artifacts'
    out.mkdir(exist_ok=True)
    extension = out/'vscode-preview'
    extension.mkdir(exist_ok=True)
    prop, _ = tc.read_prop(ROOT/'global.prop')
    for name in ('theme', 'theme2'):
        theme = tc.load_vscode_theme(ROOT/(name + '.jsonc'))
        converted, report = tc.vscode_to_keil(theme, prop)
        (out/(name + '.prop')).write_bytes(converted.encode('utf-8'))
        write_json(out/(name + '-report.json'), report)
    theme, report = tc.keil_to_vscode(prop)
    write_json(out/'keil-theme.json', theme)
    write_json(out/'keil-report.json', report)
    write_json(extension/'keil-theme.json', theme)
    source = tc.load_vscode_theme(ROOT/'theme.jsonc')
    write_json(extension/'source-theme.json', source)
    for filename, data in (('preview', theme), ('source-preview', source)):
        settings = {
            'workbench.colorTheme': 'Default Dark Modern',
            'workbench.colorCustomizations': data['colors'],
            'editor.tokenColorCustomizations': {'textMateRules': data['tokenColors']},
            'editor.semanticHighlighting.enabled': False,
            'editor.bracketPairColorization.enabled': False,
            'editor.fontFamily': 'Consolas', 'editor.fontSize': 18,
            'editor.minimap.enabled': False, 'editor.renderLineHighlight': 'all',
        }
        write_json(out/(filename + '.code-workspace'), {
            'folders': [{'path': '../examples'}], 'settings': settings})
    write_json(extension/'package.json', {
        'name': 'keil-theme-preview', 'displayName': 'Keil Theme Preview',
        'version': '0.0.1', 'publisher': 'local', 'engines': {'vscode': '^1.80.0'},
        'categories': ['Themes'], 'contributes': {'themes': [
            {'label': 'Keil Converted', 'uiTheme': 'vs-dark', 'path': './keil-theme.json'},
            {'label': 'VSCode Source', 'uiTheme': 'vs-dark', 'path': './source-theme.json'}]}})
    print('Generated previews in', out)


if __name__ == '__main__':
    main()
