import unittest
from unittest.mock import Mock
import feed

class StreamTest(unittest.TestCase):
    def test_entitlement(self):
        decoder=Mock()
        stream=feed.LicensedStream(decoder,'LICENSED',2)
        stream.connect()
        stream.subscribe(['ABC','XYZ'])
        for extra in [['ABC'],['OTHER'],[]]:
            with self.assertRaises(ValueError):stream.subscribe(extra)
        decoder.subscribe.assert_called_once()
        for kind in ('quote','order-book','trade','akde','depth-parts'):
            decoder.read.return_value=(1,('/internal/v1/'+kind,dict(source='LICENSED',symbol='ABC')))
            self.assertEqual(stream.read(),decoder.read.return_value)
        for path,source,symbol in [('trade','OTHER','ABC'),('quote','LICENSED','OTHER'),('order','LICENSED','ABC')]:
            decoder.read.return_value=(2,('/internal/v1/'+path,dict(source=source,symbol=symbol)))
            with self.assertRaises(ValueError):stream.read()
        stream.close()
        self.assertFalse(stream.active)
