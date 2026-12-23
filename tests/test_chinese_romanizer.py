"""Language routing and Mandarin readings without access to the user's files."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests import _support  # noqa: F401
import chinese_romanizer as zh
import japanese_romanizer as jp


class LanguageTests(unittest.TestCase):
    def test_faces_only_protect_matching_decoration_in_the_input(self):
        face = '(〇` ﾟДﾟ)'
        self.assertFalse(jp._has_unresolved_output('Yue ' + face, '月 ' + face))
        for output, original in (
            ('Yue ' + face, '月'),
            ('Yue ' + face * 2, '月 ' + face),
            ('Yue ' + face + '〇', '月 ' + face + '〇'),
            ('Yue ' + face + 'ﾟ', '月 ' + face + 'ﾟ'),
            ('Yue (〇未Д)', '月 (〇未Д)'),
            ('Yue (〇カД)', '月 (〇カД)'),
            ('Yue (〇1Д)', '月 (〇1Д)'),
            ('Yue (〇)', '月 (〇)'),
        ):
            with self.subTest(output=output, original=original):
                self.assertTrue(jp._has_unresolved_output(output, original))

    def test_opening_is_shared_but_other_chinese_evidence_still_applies(self):
        self.assertFalse(zh.has_chinese_exclusion_marker('開場'))
        self.assertTrue(zh.has_chinese_exclusion_marker('开场'))
        for title in ('フラワーシティ開場中', 'いよいよ開場', '開場の歌'):
            with self.subTest(title=title):
                self.assertEqual(zh.detect_language(title), 'ja')
                self.assertIsNone(jp._language_skip_reason(title))
                self.assertEqual(jp.title_language(title), 'ja')
        self.assertEqual(jp.title_language('歡迎開場'), 'zh')
        self.assertEqual(jp.title_language('開場の歌 (你好)'), 'skip')
        self.assertEqual(jp.title_language('開場の歌 (翻自 上海アリス幻樂団)'), 'skip')
        self.assertEqual(jp.title_language('开场の歌'), 'skip')

    def test_exclusion_markers_do_not_authorize_pinyin_on_their_own(self):
        with patch.object(zh, '_simplified', return_value=False):
            for title in ('翻自', '开场', '在月亮的另一边（翻自 上海アリス幻樂団）'):
                with self.subTest(title=title):
                    self.assertEqual(jp.title_language(title), 'skip')
            self.assertEqual(jp.title_language('夜の歌（交響管樂）'), 'skip')
            self.assertEqual(jp.title_language('我們的故事'), 'zh')

    def test_strong_evidence_or_abstain(self):
        for title in ('云海笙歌', '三月十九日天气晴 ~~The sunny of Mar 19TH~~',
                      '你好，世界！', '我的世界', '歡迎光臨', '我們的故事'):
            with self.subTest(title=title):
                self.assertEqual(zh.detect_language(title), 'zh')
        for title in ('東京', '清明', '幻想的世界', '明鏡止水', '風', 'Moonlight', '紅魔館',
                      '恋空飛行(Chinese ver.)', '夢の世界', '你好!カンフー娘', '夜の歌（欢迎）',
                      '自我的世界', '無我的境地', '重慶',
                      '欢迎 (Japanese ver.)', '你好 사랑', '你好\ufffd'):
            with self.subTest(title=title):
                self.assertNotEqual(zh.detect_language(title), 'zh')
        self.assertEqual(zh.detect_language('夜の歌'), 'ja')
        self.assertEqual(zh.detect_language('你好!カンフー娘'), 'mixed')
        self.assertEqual(zh.detect_language('清明', excluded_from_japanese=True), 'unknown')

    def test_reviewed_japanese_alias_precedes_language_detection(self):
        with patch.object(jp, '_TITLE_SPELLING_ALIASES', {'欢迎': '歓迎'}):
            self.assertEqual(jp.title_language('欢迎 (instrumental)'), 'ja')
            self.assertEqual(jp.title_language('欢迎 (翻自 上海アリス幻樂団)'), 'skip')

    def test_unavailable_dependencies_do_not_break_japanese(self):
        with patch.object(zh, 'find_spec', return_value=None):
            self.assertFalse(zh.is_ready())
            self.assertEqual(jp.title_language('夜の歌'), 'ja')
            self.assertEqual(jp.romanize_file('missing.mp3', chinese_only=True)['status'], 'error')
            with self.assertRaisesRegex(RuntimeError, 'requirements/chinese.txt'):
                zh.to_pinyin('云海笙歌')

    def test_japanese_pass_preserves_pinyin_even_when_forced(self):
        with patch.object(jp, 'is_ready', return_value=True), \
                patch.object(jp, 'read_title', return_value='云海笙歌'), \
                patch.object(jp, 'read_titlesort', return_value='Yunhai Shengge'), \
                patch.object(jp, 'set_titlesort') as write:
            result = jp.romanize_file('music.flac', force_titlesort=True)
            self.assertEqual(result['status'], 'skip_non_japanese')
            write.assert_not_called()


class PhraseTableTests(unittest.TestCase):
    def test_broken_table_blocks_even_forced_writes_and_reports_cause(self):
        # Load a fresh copy without changing the table used by the other tests.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'chinese_romanizer_data.py'
            for contents, cause in (('_PHRASES = {', 'SyntaxError'),
                                    ('_PHRASES = {}', 'empty'),
                                    ('_PHRASES = undefined', 'NameError')):
                with self.subTest(cause=cause), patch.dict(sys.modules), \
                        patch.object(sys, 'path', [directory, *sys.path]):
                    path.write_text(contents, encoding='utf-8')
                    sys.modules.pop('chinese_romanizer_data', None)
                    spec = importlib.util.spec_from_file_location('broken_zh', zh.__file__)
                    broken = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(broken)
                    with patch.object(broken, 'find_spec', return_value=True), \
                            patch.object(jp, 'chinese_romanizer', broken), \
                            patch.object(jp, 'read_title', return_value='喜欢西洋乐的人偶们'), \
                            patch.object(jp, 'read_titlesort', return_value="Xihuan Xiyang Yue De Ren'ou Men"), \
                            patch.object(jp, 'set_titlesort') as write:
                        self.assertFalse(broken.is_ready())
                        result = jp.romanize_file('test.flac', chinese_only=True, force_titlesort=True)
                        self.assertEqual(result['status'], 'error')
                        self.assertIn('chinese_romanizer_data.py', result['error'])
                        self.assertIn(cause, result['error'])
                        write.assert_not_called()
                        with self.assertRaisesRegex(RuntimeError, cause):
                            broken.to_pinyin('西洋乐')
                        self.assertEqual(jp.title_language('夜の歌'), 'ja')

    def test_entries_are_han_keys_with_plain_pinyin_values(self):
        self.assertTrue(zh._PHRASES)
        word = "[A-Z](?:[a-zü]|'(?=[aeo]))*"
        for phrase, pinyin in zh._PHRASES.items():
            with self.subTest(phrase=phrase):
                self.assertRegex(phrase, rf'\A(?:{zh._HAN.pattern})\Z')
                self.assertRegex(pinyin, rf'\A{word}(?: {word})*\Z')


@unittest.skipUnless(zh.is_ready(), 'Optional Mandarin dependencies unavailable')
class PinyinTests(unittest.TestCase):
    def test_reviewed_long_titles_pass_automatic_conversion(self):
        for title, expected in {
            '月下花见急行': 'Yuexia Huajian Jixing',
            '幻花风宴「潺流的春径演映」': 'Huanhua Fengyan「Chanliu De Chunjing Yanying」',
            '古瓷的妖兽祭': 'Guci De Yaoshou Ji',
            '曾所未见的沆漭星幕 ～ Laniakea': 'Ceng Suo Wei Jian De Hangmang Xingmu ～ Laniakea',
            '天官风角秘盘': 'Tianguan Fengjiao Mipan',
            '天官风角秘盘 -木符-': 'Tianguan Fengjiao Mipan -Mu Fu-',
        }.items():
            with self.subTest(title=title):
                self.assertEqual(zh.to_pinyin(title, automatic=True), expected)

    def test_rabbit_face_is_preserved_in_the_sort_key(self):
        title = '月难！/)_/)心跳(〇` ﾟДﾟ)加速是病啊'
        expected = 'Yue Nan！/)_/)Xintiao(〇` ﾟДﾟ)Jiasu Shi Bing A'
        # This track has a reviewed release exclusion in the real library.
        with patch.object(jp, '_NON_JAPANESE_TITLES', {title}), \
                patch.object(jp, 'read_title', return_value=title), \
                patch.object(jp, 'read_titlesort', return_value='Old'), \
                patch.object(jp, 'set_titlesort') as write:
            result = jp.romanize_file('track.flac', chinese_only=True,
                                      force_titlesort=True, dry_run=True)
            self.assertEqual(result['status'], 'overwritten')
            write.assert_called_once_with('track.flac', expected, dry_run=True)

    def test_calendar_month_does_not_consume_adverb_dou(self):
        for text, expected in {
            '我们每个月都见面': 'Women Meige Yue Dou Jianmian',
            '我們每個月都見面': 'Women Meige Yue Dou Jianmian',
            '几个月都给你': 'Jige Yue Dou Gei Ni',
            '我们好几个月都没见': 'Women Haojige Yue Dou Mei Jian',
            '我们月月都见面': 'Women Yue Yue Dou Jianmian',
            '上月都在': 'Shang Yue Dou Zai',
            '这个月都要去月都': 'Zhege Yue Dou Yao Qu Yue Du',
            '飞上月都': 'Fei Shang Yue Du',
            '月都旧事，竹取的传说': 'Yue Du Jiushi，Zhuqu De Chuanshuo',
            '月都-风起萧瑟': 'Yue Du-Feng Qi Xiaose',
            '欢迎来到月都': 'Huanying Laidao Yue Du',
        }.items():
            with self.subTest(text=text):
                self.assertEqual(zh.to_pinyin(text, automatic=True), expected)

    def test_clownpiece_separates_lao_and_en(self):
        self.assertEqual(zh.to_pinyin('克劳恩皮丝'), "Kelao'enpisi")
        self.assertEqual(zh.to_pinyin('克勞恩皮絲 Remix'), "Kelao'enpisi Remix")

    def test_word_spacing_polyphones_and_mixed_latin(self):
        for text, expected in {
            '云海笙歌': 'Yunhai Shengge',
            '三月十九日天气晴 ~~The sunny of Mar 19TH~~':
                'Sanyue Shijiu Ri Tianqi Qing ~~The sunny of Mar 19TH~~',
            '重庆银行音乐': 'Chongqing Yinhang Yinyue',
            '重慶銀行音樂': 'Chongqing Yinhang Yinyue',
            '西安的女儿': "Xi'an De Nü'er",
            'DJ云海笙歌2026 (feat. ABC)': 'DJ Yunhai Shengge 2026 (feat. ABC)',
            'BGM 01 - 你好，世界！': 'BGM 01 - Nihao，Shijie！',
            'Mix 02': 'Mix 02',
        }.items():
            with self.subTest(title=text):
                self.assertEqual(zh.to_pinyin(text), expected)

    def test_every_reviewed_phrase_takes_effect(self):
        for phrase, pinyin in zh._PHRASES.items():
            with self.subTest(phrase=phrase):
                self.assertEqual(zh.to_pinyin(phrase), pinyin)

    def test_reviewed_phrases_in_titles(self):
        for text, expected in {
            '长相思': 'Chang Xiangsi',
            '月都万象': 'Yue Du Wanxiang',
            '上海红茶馆 - 东方红魔乡': 'Shanghai Hongchaguan - Dongfang Hongmo Xiang',
            '博丽灵梦与雾雨魔理沙': 'Boli Lingmeng Yu Wuyu Molisha',
            '博麗靈夢': 'Boli Lingmeng',
            # A shorter entry must not break up the word around it.
            '精灵梦境': 'Jingling Mengjing',
            '三月都很好': 'Sanyue Dou Hen Hao',
            '神话传说': 'Shenhuachuanshuo',
        }.items():
            with self.subTest(title=text):
                self.assertEqual(zh.to_pinyin(text), expected)

    def test_scripts_and_independent_evidence(self):
        self.assertEqual(zh.detect_language('图书馆'), 'zh')
        self.assertEqual(zh.detect_language('神隐'), 'unknown')
        self.assertEqual(zh.detect_language('神隐', excluded_from_japanese=True), 'zh')
        self.assertEqual(zh.detect_language('神隠しの夜'), 'ja')
        self.assertEqual(zh.detect_language('神隐 (Chinese ver.)'), 'zh')
        self.assertEqual(zh.detect_language('少女废墟旅行 (JP Ver.)'), 'unknown')

    def test_reject_incomplete_or_mixed_readings(self):
        for text in ('你好\U0003347f', '你好メドレー', '你好 한글', '芹堑锹擎莬堑情沏嵌'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                zh.to_pinyin(text, automatic=True)

    def test_write_guard_and_dry_run_without_mecab(self):
        with patch.object(jp, 'MECAB_AVAILABLE', False), \
                patch.object(jp, 'read_title', return_value='云海笙歌') as title, \
                patch.object(jp, 'read_titlesort', return_value='Old'), \
                patch.object(jp, 'set_titlesort') as write, \
                patch.object(jp, 'explain_romaji') as japanese:
            def process(**kwargs):
                return jp.romanize_file('song.flac', chinese_only=True, **kwargs)
            self.assertEqual(process()['status'], 'skip_exists')
            for title.return_value in ('明鏡止水', '神隠しの夜', '夜の歌（欢迎）', '少女绮想曲'):
                self.assertEqual(process(force_titlesort=True)['status'], 'skip_not_chinese')
            title.return_value = '你好\U0003347f'
            self.assertEqual(process(force_titlesort=True)['status'], 'skip_unresolved')
            write.assert_not_called()
            title.return_value = '云海笙歌'
            self.assertEqual(process(force_titlesort=True, dry_run=True)['status'], 'overwritten')
            write.assert_called_once_with('song.flac', 'Yunhai Shengge', dry_run=True)
            japanese.assert_not_called()
