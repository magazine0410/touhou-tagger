"""Portable TTLOCK metadata. No application configuration or GUI dependencies."""
from __future__ import annotations

import os

from mutagen.flac import FLAC
from mutagen.id3 import ID3, ID3NoHeaderError, TXXX
from mutagen.mp4 import MP4
from mutagen.oggopus import OggOpus
from mutagen.oggvorbis import OggVorbis

# Permanent wire format, independent of the order of the Tag Edit columns.
CODES = {
    "title": "T", "titlesort": "t", "artist": "A", "artistsort": "a",
    "album": "B", "albumartist": "P", "albumartistsort": "p",
    "grouping": "G", "arranger": "R", "vocalist": "V", "lyricist": "L",
    "catalognumber": "C", "date": "D", "year": "Y",
}
_NAMES = {code: name for name, code in CODES.items()}
_MP4_KEY = "----:com.apple.iTunes:TTLOCK"
_FORMATS = {".flac": FLAC, ".ogg": OggVorbis, ".opus": OggOpus, ".m4a": MP4}


def encode(names):
    names = frozenset(names)
    unknown = names.difference(CODES)
    if unknown:
        raise ValueError(f"Unmapped lock names: {sorted(unknown)}")
    return "".join(code for name, code in CODES.items() if name in names) or "0"


def decode(value):
    """Only a standalone zero unlocks everything. Never discard unknown codes."""
    if value == "0":
        return frozenset()
    if not value or any(c not in _NAMES for c in value):
        raise ValueError(f"Invalid TTLOCK value {value!r}")
    return frozenset(_NAMES[c] for c in value)


def load(path):
    """Return a native tag container that can be saved with .save(path)."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".mp3":
        try:
            return ID3(path)
        except ID3NoHeaderError:
            return ID3()
    if ext not in _FORMATS:
        raise ValueError(f"Unsupported audio format: {ext}")
    return _FORMATS[ext](path)


def _keys(tags):
    if isinstance(tags, ID3):
        key = "TXXX:TTLOCK"
    elif isinstance(tags, MP4):
        key = _MP4_KEY
    else:
        return ["TTLOCK"] if "TTLOCK" in tags else []
    return [k for k in tags if k.lower() == key.lower()]


def extract(tags):
    """None means absent. An empty set explicitly overrides old path locks."""
    keys = _keys(tags)
    if not keys:
        return None
    values = []
    for key in keys:
        field = tags[key]
        values.extend(field.text if isinstance(tags, ID3) else field)
    if len(values) != 1:
        raise ValueError("Expected one TTLOCK value")
    value = values[0]
    return decode(value.decode("ascii") if isinstance(value, bytes) else value)


def read(path):
    # Missing paths cannot carry embedded metadata. Other read failures must
    # propagate so an unreadable or malformed lock never authorizes a write.
    try:
        os.stat(path)
    except FileNotFoundError:
        return None
    return extract(load(path))


def put(tags, names):
    """Stage locks alongside other edits for a single save."""
    value = encode(names)
    for key in _keys(tags):
        del tags[key]
    if isinstance(tags, ID3):
        tags.add(TXXX(encoding=3, desc="TTLOCK", text=[value]))
    elif isinstance(tags, MP4):
        tags[_MP4_KEY] = [value.encode("ascii")]
    else:
        tags["TTLOCK"] = [value]
