"""Bounded per-decode cache for exact OCR inputs."""
from collections import OrderedDict
import json


class OcrCache:
    def __init__(self, max_entries=128):
        if type(max_entries) is not int or max_entries < 0:
            raise ValueError('max_entries must be a nonnegative integer')
        self.max_entries = max_entries
        self.hits = 0
        self.misses = 0
        self._entries = OrderedDict()

    def read(self, crop, digest, field, reader):
        # Include the full field configuration and dimensions. The caller supplies
        # the SHA of the exact RGB pixels used by the reader.
        key = (digest, crop.size, json.dumps(field, sort_keys=True, separators=(',', ':')))
        if key in self._entries:
            self.hits += 1
            self._entries.move_to_end(key)
            return self._entries[key]
        self.misses += 1
        result = reader(crop, field)
        value, score, reason = result
        # Cache successful evidence only. Failures may be transient.
        if self.max_entries and value is not None and reason is None:
            self._entries[key] = result
            if len(self._entries) > self.max_entries:
                self._entries.popitem(last=False)
        return result
