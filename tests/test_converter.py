import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import theme_converter as tc

ROOT = Path(__file__).resolve().parents[1]


def rule(scope, fg=None, **settings):
    if fg:
        settings['foreground'] = fg
    return {'scope': scope, 'settings': settings}


class ConverterTests(unittest.TestCase):
    def test_jsonc_strings_comments_trailing_commas(self):
        data = tc.jsonc_loads('''\ufeff{ // test
          "url": "https://example.test/*x*/", "quote": "a\\\"b",
          "array": [1, /* comment */ 2,],
        }''')
        self.assertEqual(data['url'], 'https://example.test/*x*/')
        self.assertEqual(data['quote'], 'a"b')
        self.assertEqual(data['array'], [1, 2])

    def test_alpha_is_last_and_composited(self):
        self.assertEqual(tc.color('#FF000080', '#0000FF'), '#80007F')
        self.assertEqual(tc.color('#1230', '#ABCDEF'), '#ABCDEF')
        self.assertEqual(tc.color('#abc'), '#AABBCC')
        self.assertEqual(tc.color('#123456FF'), '#123456')
        for value in ('#12345', '#1234567', 'red', '#GG0000'):
            with self.assertRaises(ValueError):
                tc.color(value)

    def test_scope_priority_and_property_inheritance(self):
        rules = [rule('comment', '#111111', fontStyle='italic'),
                 rule(['string', 'comment.line'], '#222222'),
                 rule('comment.line', '#333333'),
                 rule('commentary', '#FFFFFF'),
                 rule('source.cpp comment.line', fontStyle='')]
        got = tc.token_settings(rules, 'comment.line.double-slash', 'cpp')
        self.assertEqual(got, {'foreground': '#333333', 'fontStyle': ''})
        self.assertEqual(tc.token_settings(rules, 'comment.block', 'cpp')['foreground'], '#111111')

    def test_specific_rule_beats_later_generic(self):
        rules = [rule('comment.line', '#123456'), rule('comment', '#AAAAAA')]
        self.assertEqual(tc.token_settings(rules, 'comment.line.double-slash', 'cpp')['foreground'], '#123456')

    def test_include_merging_and_cycles(self):
        with tempfile.TemporaryDirectory() as td:
            a, b = Path(td)/'a.json', Path(td)/'b.json'
            a.write_text(json.dumps({'colors': {'editor.background': '#000000'},
                                     'tokenColors': [rule('comment', '#111111')]}))
            b.write_text(json.dumps({'include': 'a.json', 'colors': {'editor.foreground': '#EEEEEE'},
                                     'tokenColors': [rule('comment', '#222222')]}))
            theme = tc.load_vscode_theme(b)
            self.assertEqual(len(theme['colors']), 2)
            self.assertEqual(tc.token_settings(theme['tokenColors'], 'comment.block', 'cpp')['foreground'], '#222222')
            a.write_text('{"include":"b.json"}')
            with self.assertRaisesRegex(ValueError, 'cycle'):
                tc.load_vscode_theme(b)

    def test_real_sample_regressions(self):
        theme = tc.load_vscode_theme(ROOT/'theme.jsonc')
        original = (ROOT/'global.prop').read_text()
        output, _ = tc.vscode_to_keil(theme, original)
        props, before = tc.parse_prop(output), tc.parse_prop(original)
        self.assertEqual(tc.style(props['style.cpp.32'])['fore'], '#FFFFFF')
        self.assertEqual(props['caret.back'], '#00346E')
        self.assertEqual(tc.style(props['style.cpp.2'])['fore'], '#7285B7')
        self.assertEqual(props['style.cpp.34'], before['style.cpp.34'])
        self.assertEqual(props['style.cpp.86'], before['style.cpp.86'])
        self.assertEqual(props['code.page'], '936')
        self.assertIn('font:Fixedsys,size:14', props['style.cpp.5'])

    def test_cpp_asm_ids_are_different(self):
        theme = {'tokenColors': [rule('keyword', '#112233'), rule('constant.numeric', '#445566'),
                                rule('keyword.operator', '#778899'), rule('string', '#ABCDEF')]}
        result, _ = tc.vscode_to_keil(theme, '')
        props = tc.parse_prop(result)
        for key, expected in [('cpp.10', '#778899'), ('asm.2', '#445566'),
                              ('asm.3', '#ABCDEF'), ('asm.6', '#112233')]:
            self.assertEqual(tc.style(props['style.'+key])['fore'], expected)

    def test_patch_preserves_comments_templates_crlf_and_duplicate_last_value(self):
        raw = '# style.cpp.2=fore:#ABCDEF\r\ntemplate.cpp="x", "y";\\\r\n  "more"\r\nstyle.cpp.2=fore:#111111\r\nstyle.cpp.2=fore:#222222\r\n'
        result = tc.patch_prop(raw, {'style.cpp.2': {'fore': '#334455', 'back': '#000000'}})
        self.assertTrue(result.startswith(raw.split('style.cpp.2=fore:#111111')[0]))
        self.assertEqual(result.count('fore:#334455'), 2)
        self.assertNotIn('\n', result.replace('\r\n', ''))

    def test_reverse_language_scopes_and_no_string_collision(self):
        prop = (ROOT/'global.prop').read_text()
        theme, _ = tc.keil_to_vscode(prop)
        self.assertFalse(theme['semanticHighlighting'])
        self.assertEqual(tc.token_settings(theme['tokenColors'], 'string.quoted.double', 'cpp')['foreground'], '#FF80FF')
        self.assertEqual(tc.token_settings(theme['tokenColors'], 'constant.numeric', 'asm')['foreground'], '#FF0000')
        self.assertEqual(tc.token_settings(theme['tokenColors'], 'keyword.instruction', 'asm')['foreground'], '#0000FF')

    def test_font_style_explicit_reset(self):
        result, _ = tc.vscode_to_keil({'tokenColors': [rule('comment', '#123456', fontStyle='')]},
                                    'style.cpp.1=font:Consolas,size:12,bold,italic,underlined\n')
        attrs = tc.style(tc.parse_prop(result)['style.cpp.1'])
        self.assertNotIn('bold', attrs)
        self.assertIn('notbold', attrs)
        self.assertEqual(attrs['font'], 'Consolas')

    def test_cli_both_directions_and_protect_input(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)/'out.prop'
            command = [sys.executable, str(ROOT/'vscode2keil.py'), '--vscode-theme', str(ROOT/'theme2.jsonc'),
                       '--keil-prop', str(ROOT/'global.prop'), '--output', str(out)]
            result = subprocess.run(command, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            back = Path(td)/'back.json'
            result = subprocess.run([sys.executable, str(ROOT/'keil2vscode.py'), '--keil-prop', str(out),
                                     '--output', str(back)], capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('tokenColors', json.loads(back.read_text()))
            command[-1] = str(ROOT/'global.prop')
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)

    def test_reverse_template_not_mutated(self):
        template = {'colors': {'statusBar.background': '#123456'}, 'tokenColors': []}
        converted, _ = tc.keil_to_vscode('style.cpp.32=fore:#000000,back:#FFFFFF', template)
        self.assertEqual(converted['colors']['statusBar.background'], '#123456')
        self.assertEqual(template['tokenColors'], [])
        self.assertNotIn('editor.background', template['colors'])

    def test_mapped_foregrounds_round_trip(self):
        original = (ROOT/'global.prop').read_text()
        theme, _ = tc.keil_to_vscode(original)
        restored, _ = tc.vscode_to_keil(theme, original)
        before, after = tc.parse_prop(original), tc.parse_prop(restored)
        for lang, table in (('cpp', tc.CPP), ('asm', tc.ASM)):
            for number in table:
                key = f'style.{lang}.{number}'
                self.assertEqual(tc.style(before[key])['fore'], tc.style(after[key])['fore'], key)

    def test_c_scope_option(self):
        theme = {'tokenColors': [rule('source.c comment', '#123456')]}
        output, _ = tc.vscode_to_keil(theme, '', language='c')
        self.assertEqual(tc.style(tc.parse_prop(output)['style.cpp.2'])['fore'], '#123456')

    def test_token_scope_beats_source_default(self):
        rules = [rule('comment', '#123456'), rule('source.cpp', '#AAAAAA')]
        self.assertEqual(tc.token_settings(rules, 'comment.block', 'cpp')['foreground'], '#123456')

    def test_ui_colors_and_brace_attributes_are_separate(self):
        theme = {'colors': {'editor.background': '#000000',
                            'editor.lineHighlightBackground': '#112233',
                            'editorCursor.background': '#FFFFFF',
                            'editorRuler.foreground': '#444444',
                            'editorWhitespace.foreground': '#AAAAAA',
                            'editorBracketMatch.background': '#FF000080'}}
        output, _ = tc.vscode_to_keil(theme, 'style.cpp.34=fore:#123456,back:#FFFFFF\n')
        props = tc.parse_prop(output)
        self.assertEqual(props['caret.back'], '#112233')
        self.assertEqual(props['edge.colour'], '#444444')
        self.assertEqual(tc.style(props['style.cpp.34']), {'fore': '#123456', 'back': '#800000'})

    def test_missing_style_means_normal_and_child_font_overrides_default(self):
        output, _ = tc.vscode_to_keil({'tokenColors': [rule('comment', '#123456')]},
                                    'style.cpp.1=bold\n')
        self.assertNotIn('bold', tc.style(tc.parse_prop(output)['style.cpp.1']))
        theme, _ = tc.keil_to_vscode('style.cpp.32=notbold\nstyle.cpp.1=bold\n')
        self.assertEqual(tc.token_settings(theme['tokenColors'], 'comment.block', 'cpp')['fontStyle'], 'bold')


if __name__ == '__main__':
    unittest.main()
