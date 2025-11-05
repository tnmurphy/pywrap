import unittest
from makewrapper import Encoder, TranslateEncoder, CWrapper
from io import StringIO
import sys


class TestEncoder(unittest.TestCase):
    def test_encode_cstring(self):
        e = Encoder()
        i = "\"This is a C String\""
        result = e.encode_cstr(i)
        self.assertEqual(result, '\\"This is a C String\\"' )

class TestTranslateEncoder(unittest.TestCase):
    tfrom="0123456789"
    tto=  "abcdefgijk"

    def test_encode_cstring(self):
        e = TranslateEncoder(self.tfrom, self.tto)
        i = "\"9876543210\""
        result = e.encode_cstr(i)
        self.assertEqual(result, '\\"kjigfedcba\\"' )

class TestTranslateEncoder(unittest.TestCase):
    tfrom="0123456789"
    tto=  "abcdefgijk"

    def test_cwrapper(self):
        buffer = StringIO()
        encoder = TranslateEncoder(self.tfrom, self.tto)
        w = CWrapper(buffer, encoder)
        code = compile("print('Some code')", "filename", "exec")
        w.dump_code(code)
        print(buffer.getvalue())
        assert False

if __name__ == "__main__":
    unittest.main()

