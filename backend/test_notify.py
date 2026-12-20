import unittest
from unittest.mock import Mock, patch
from notify import deliver, telegram
from position_state import PositionState


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.state=PositionState(':memory:')
        self.addCleanup(self.state.close)
        self.state.add('private','ABC',8,10,15)
        self.state.update_batch('ABC',1000,11,1,2,list(range(1,16)))
        self.send=Mock()

    def test_once_and_private(self):
        self.assertTrue(deliver(self.state.db,1000,self.send))
        self.assertFalse(deliver(self.state.db,1001,self.send))
        self.send.assert_called_once_with('Stop seviyesine en fazla üç kademe kaldı.')

    def test_retry(self):
        with self.assertRaises(OSError):
            deliver(self.state.db,1001,Mock(side_effect=OSError))
        self.assertTrue(deliver(self.state.db,1002,self.send))

    def test_stale_or_future(self):
        for now in (999,61001):
            self.assertFalse(deliver(self.state.db,now,self.send))
        self.send.assert_not_called()

    def test_superseded(self):
        self.state.update_batch('ABC',1100,8,1,2,list(range(1,16)))
        deliver(self.state.db,1101,self.send)
        self.send.assert_called_once_with('Stop seviyesine ulaşıldı.')

    @patch('notify.HTTPSConnection')
    def test_api_rejection(self, conn):
        response=conn.return_value.getresponse.return_value
        response.status=200
        response.read.return_value=b'{"ok":false}'
        with self.assertRaises(RuntimeError):
            telegram('test','test','test')
        conn.return_value.close.assert_called_once()

    def test_near_stop_expires_during_outage(self):
        self.assertFalse(deliver(self.state.db,4001,self.send))
        self.send.assert_not_called()
