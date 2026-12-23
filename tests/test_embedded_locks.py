"""Portable locks, tested against temporary audio files only."""
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

from mutagen.id3 import ID3, TIT2, TXXX
from tests.test_tag_locks import _LockStoreCase

import embedded_locks as locks
import japanese_romanizer as romanizer
import tag_io
import tag_locks


class EmbeddedLocksTests(_LockStoreCase):
    def setUp(self):
        super().setUp()
        self.path = str(self.config_dir / "01.mp3")
        Path(self.path).touch()

    def raw(self, *values):
        tags = ID3()
        tags.add(TXXX(encoding=3, desc="TTLOCK", text=list(values)))
        tags.save(self.path)

    def test_exact_wire_format(self):
        names = ("title titlesort artist artistsort album albumartist albumartistsort "
                 "grouping arranger vocalist lyricist catalognumber date year").split()
        self.assertEqual(set(names), set(tag_io.EDITABLE_TAGS))
        for name, code in zip(names, "TtAaBPpGRVLCDY", strict=True):
            self.assertEqual(locks.encode({name}), code)
            self.assertEqual(locks.decode(code), {name})
        self.assertEqual(locks.encode({"albumartistsort", "titlesort", "artistsort"}), "tap")
        self.assertEqual(locks.decode("ptaa"), {"artistsort", "titlesort", "albumartistsort"})
        self.assertEqual(locks.encode([]), "0")
        with self.assertRaises(ValueError):
            locks.encode(["unknown"])

    def test_edit_locks_legacy_and_new_tags_in_one_save_then_moves(self):
        tag_locks.set_lock(self.path, "artist", True)
        tag_io.save_manual_edit(self.path, "artistsort", "Alice")
        self.assertEqual(ID3(self.path)["TXXX:TTLOCK"].text, ["Aa"])
        self.assertEqual(ID3(self.path)["TSOP"].text, ["Alice"])
        dest = self.config_dir / "moved" / "renamed.mp3"
        dest.parent.mkdir()
        Path(self.path).rename(dest)
        self.assertEqual(tag_io.locked_tags(str(dest)), {"artist", "artistsort"})
        tag_io.save_manual_edit(str(dest), "artist", locked=False)
        self.assertEqual(locks.read(dest), {"artistsort"})
        tag_io.save_manual_edit(str(dest), "artistsort", "")
        self.assertNotIn("TSOP", ID3(dest))
        self.assertEqual(locks.read(dest), {"artistsort"})
        tag_io.save_manual_edit(str(dest), "artistsort", locked=False)
        self.assertEqual(ID3(dest)["TXXX:TTLOCK"].text, ["0"])

    def test_explicit_metadata_replaces_stale_path_entry_and_mirror(self):
        tag_locks.set_locks([(self.path, "title"), (self.path, "future")], True)
        self.assertIsNone(locks.read(self.path))
        self.assertIn("title", tag_io.locked_tags(self.path))
        self.raw("0")
        self.assertEqual(tag_io.locked_tags(self.path), set())
        self.raw("t")
        self.assertEqual(tag_io.locked_tags(self.path), {"titlesort"})
        updated = tag_io.save_manual_edit(self.path, "grouping")
        tag_locks.mirror_locks({self.path: updated}, tag_io.EDITABLE_TAGS)
        tag_locks.reload()
        self.assertEqual(tag_locks.locked_tags(self.path), {"titlesort", "grouping", "future"})
        self.assertEqual(locks.read(self.path), {"titlesort", "grouping"})

    def test_invalid_or_multiple_values_block_changes(self):
        # Mutagen drops empty ID3 text frames on save, so check the empty
        # wire value directly and use persisted frames for the other cases.
        with self.assertRaises(ValueError):
            locks.decode("")
        for values in [("t0",), ("X",), ("t", "0"), ("a t",)]:
            with self.subTest(values=values):
                self.raw(*values)
                before = Path(self.path).read_bytes()
                with self.assertRaises(ValueError):
                    tag_io.save_manual_edit(self.path, "title", "changed")
                self.assertEqual(Path(self.path).read_bytes(), before)

    def test_save_failure_never_commits_a_lock_or_edit(self):
        with patch.object(ID3, "save", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                tag_io.save_manual_edit(self.path, "title", "changed")
        self.assertEqual(Path(self.path).read_bytes(), b"")
        self.assertEqual(tag_locks.locked_files(), [])

    def test_forced_romanization_protects_only_lowercase_t(self):
        with patch.object(romanizer, "is_ready", return_value=True), \
                patch.object(romanizer.chinese_romanizer, "is_ready", return_value=True), \
                patch.object(romanizer, "read_title", return_value="夜"), \
                patch.object(romanizer, "explain_romaji",
                             return_value={"romaji": "Yoru", "review": []}), \
                patch.object(romanizer, "set_titlesort") as write:
            for chinese in (False, True):
                self.raw("tap")
                for dry in (False, True):
                    result = romanizer.romanize_file(self.path, dry_run=dry,
                        force_titlesort=True, chinese_only=chinese)
                    self.assertEqual(result["status"], "skip_locked")
            result = romanizer.romanize_file(self.path, force_titlesort=True, preview_locked=True)
            self.assertEqual(result["status"], "skip_locked")
            write.assert_not_called()
            for code in ("T", "0"):
                self.raw(code)
                result = romanizer.romanize_files([{"path": self.path}], log=lambda _: None,
                    force_titlesort=True, is_locked=lambda _: True)
                self.assertEqual(result["romanized"], 1)
            self.assertEqual(write.call_count, 2)

    def test_direct_sort_write_rechecks_embedded_locks(self):
        self.raw("t")
        with self.assertRaises(PermissionError):
            romanizer.set_titlesort(self.path, "Blocked")
        self.assertNotIn("TSOT", ID3(self.path))
        self.raw("T")
        romanizer.set_titlesort(self.path, "Allowed")
        self.assertEqual(ID3(self.path)["TSOT"].text, ["Allowed"])
        self.assertEqual(locks.read(self.path), {"title"})

    def test_cli_with_no_predicate_skips_moved_lock(self):
        self.raw("t")
        with patch.object(romanizer, "is_ready", return_value=True), \
                patch.object(romanizer, "set_titlesort") as write:
            result = romanizer.romanize_files([{"path": self.path}], log=lambda _: None,
                                               force_titlesort=True)
        self.assertEqual(result["skipped"], 1)
        self.assertEqual(result["errors"], 0)
        write.assert_not_called()

    def test_unrelated_frames_are_preserved(self):
        tags = ID3()
        tags.add(TIT2(encoding=3, text=["My title"]))
        tags.add(TXXX(encoding=3, desc="OTHER", text=["Keep"]))
        tags.add(TXXX(encoding=3, desc="ttlock", text=["T"]))
        tags.save(self.path)
        tag_io.save_manual_edit(self.path, "titlesort", "My sort key")
        tags = ID3(self.path)
        self.assertEqual(tags["TIT2"].text, ["My title"])
        self.assertEqual(tags["TXXX:OTHER"].text, ["Keep"])
        self.assertEqual(tags["TXXX:TTLOCK"].text, ["Tt"])
        self.assertNotIn("TXXX:ttlock", tags)

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg unavailable")
    def test_native_formats_preserve_audio_and_other_tags(self):
        for ext, codec in (("flac", "flac"), ("ogg", "libvorbis"), ("opus", "libopus"),
                           ("m4a", "aac"), ("mp3", "libmp3lame")):
            with self.subTest(ext=ext):
                path = str(self.config_dir / ("music." + ext))
                def ffmpeg(*args):
                    return subprocess.run(["ffmpeg", "-v", "error", *args],
                                          capture_output=True, check=True).stdout
                ffmpeg("-f", "lavfi", "-i", "sine=frequency=440", "-t", "0.1",
                       "-metadata", "title=Keep", "-c:a", codec, path)
                audio = ffmpeg("-i", path, "-f", "s16le", "-")
                self.assertIsNone(locks.read(path))
                tag_io.save_manual_edit(path, "albumartist", "Circle")
                tag_io.save_manual_edit(path, "albumartistsort", "Artist")
                self.assertEqual(locks.read(path), {"albumartist", "albumartistsort"})
                self.assertEqual(tag_io.read_all_tags(path)["albumartistsort"], "Artist")
                tag_io.save_manual_edit(path, "albumartist", locked=False)
                self.assertEqual(locks.read(path), {"albumartistsort"})
                tag_io.save_manual_edit(path, "albumartistsort", locked=False)
                self.assertEqual(locks.read(path), set())
                self.assertEqual(tag_io.read_all_tags(path)["title"], "Keep")
                self.assertEqual(ffmpeg("-i", path, "-f", "s16le", "-"), audio)
