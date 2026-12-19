import io
import unittest
from server import Handler, ValidationError

class HttpSecurityTests(unittest.TestCase):
    def handler(self, raw=b'', auth=''):
        h = Handler.__new__(Handler)
        h.headers = {'Content-Length': str(len(raw)), 'Authorization': auth}
        h.rfile = io.BytesIO(raw)
        return h
    def test_duplicate_key(self):
        with self.assertRaises(ValidationError): self.handler(b'{"last":1,"last":2}')._body()
    def test_nested_duplicate(self):
        with self.assertRaises(ValidationError): self.handler(b'{"x":{"a":1,"a":2}}')._body()
    def test_nonfinite(self):
        with self.assertRaises(ValidationError): self.handler(b'{"x":NaN}')._body()
    def test_non_ascii_auth(self):
        self.assertFalse(self.handler(auth='Bearer \xe9')._authorized('secret'))
    def test_valid(self):
        self.assertEqual(self.handler(b'{"x":1}')._body(), {'x':1})
        self.assertTrue(self.handler(auth='Bearer secret')._authorized('secret'))

    def test_truncated_request(self):
        h=self.handler(b'{}')
        h.headers['Content-Length']='7'
        with self.assertRaises(ValidationError):
            h._body()
