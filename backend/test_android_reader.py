import os
import time
import unittest
from unittest.mock import patch
from xml.etree.ElementTree import fromstring
from android_reader import Rotation, ScreenGate, decode, cells
from android_ui import StockTicker


def frame(n,levels):
    return dict(symbol='ABC',exchange_ts_ms=n,market='BIST',session='OPEN',mode='LIVE',
                currency='TRY',bid='9,99',ask='10,01',last='10,00',volume='1000',
                levels=[['3',f'9,{99-i}',f'10,{i+1:02}','7'] for i in range(levels)],
                akd=[['C','1','0']],akde=[['B','3','2'],['C','2','3']],
                trade=['id1','10,00','5','BUY'])


class Android(unittest.TestCase):
    def test_universe(self):
        symbols=['S%03d'%i for i in range(576)]
        r=Rotation(symbols)
        seen=[r.next({'S001','S002'},{'S001':{'status':'NEAR_STOP'}}) for _ in range(4*576)]
        self.assertEqual(seen[:4],['S001','S002','S001','S000'])
        self.assertEqual(set(seen),set(symbols))

    def test_strict(self):
        for count in (10,15,20,25):
            with patch.dict(os.environ,BIST_DEPTH=str(count)):
                row=frame(500,count)
                self.assertEqual(len(decode('ABC',row,510,100)['order-book']['asks']),count)
                for change in (dict(symbol='ABD'),dict(last='10.00'),dict(last='11,00'),
                        dict(levels=row['levels'][:-1]),dict(mode='DELAYED'),dict(session='CLOSED'),
                        dict(exchange_ts_ms=410),dict(exchange_ts_ms=511),dict(volume='3M')):
                    with self.assertRaises(ValueError):
                        decode('ABC',dict(row,**change),510,100)

    def test_gate(self):
        n=time.time_ns()//1000000
        row=frame(n,25)
        out=[]
        with patch.dict(os.environ,BIST_DEPTH='25'):
            confirm=decode('ABC',row,n,3000)
            def ref(s,k):
                return dict(confirm[k],symbol=s,exchange_ts_ms=n,source='REF',status='LIVE')
            gate=ScreenGate('SCREEN','REF',ref,out.append,3000)
            with self.assertRaises(ValueError):
                gate.submit('ABC',dict(row,volume='1'))
            self.assertEqual(out,[])
            gate.submit('ABC',row)
            self.assertEqual([x[0].split('/')[-1] for x in out],['order-book','akde','trade','quote'])
            with self.assertRaises(ValueError):gate.submit('ABC',row)

    def test_device(self):
        with self.assertRaises(ValueError):StockTicker('phone')
        d=StockTicker('emulator-5580')
        d.ready=True
        with patch.object(d,'_adb',return_value=b'<hierarchy><node package="unknown"/></hierarchy>'):
            with self.assertRaises(PermissionError):d.screen()
            self.assertFalse(d.ready)

    def test_duplicate_cell(self):
        cell='<node package="p" text="1700000000000" resource-id="p:id/t"/>'
        with self.assertRaises(ValueError):
            cells(fromstring('<hierarchy>'+cell*2+'</hierarchy>'),'p',{'exchange_ts_ms':'t'})

    def test_expiry_and_reconnect(self):
        from android_reader import monitor
        from unittest.mock import Mock
        stop=Mock()
        stop.is_set.return_value=False
        driver=Mock()
        driver.connect.side_effect=[ConnectionError(),PermissionError()]
        report=Mock()
        invalidate=Mock()
        with patch('feed.universe',return_value=(['ABC'],'verified_catalog')):
            monitor(driver,None,None,stop,invalidate,report)
        self.assertEqual(invalidate.call_count,2)
        self.assertEqual(driver.close.call_count,2)
        self.assertEqual(report.call_args.args[0],'SESSION_REQUIRED')
        stop.wait.assert_called_once_with(1)

    def test_real_gateway_boundary(self):
        import server,storage
        n=time.time_ns()//1000000
        row=frame(n,10)
        with patch.dict(os.environ,BIST_DEPTH='10',BIST_FEED_SOURCE='',BIST_REFERENCE_SOURCE='REF'), \
                patch.multiple(server,_store=storage.SnapshotStore(':memory:'),_quotes={},_books={},
                               _akde={},_trades={},_counters=server._counters.copy(),_position_pipeline=None):
            confirm=decode('ABC',row,n,3000)
            def ref(s,k):
                return dict(confirm[k],symbol=s,exchange_ts_ms=n,source='REF',status='LIVE')
            gate=ScreenGate('ANDROID_SCREEN','REF',ref,server.accept_record,3000)
            gate.submit('ABC',row)
            self.assertEqual(server._quotes['ABC']['last'],10)
            self.assertEqual(len(server._books['ABC']['asks']),10)
            self.assertEqual(server._akde['ABC']['lots']['B'],[3,2])
            self.assertEqual(len(server._trades['ABC']),1)

    def test_slow_screen_and_catalog(self):
        from android_reader import monitor
        from unittest.mock import Mock
        from threading import Event
        clock=[0]
        driver,gate,report,invalidate=Mock(),Mock(),Mock(),Mock()
        stop=Event()
        def slow_read(s):
            clock[0]+=31
            return {'symbol':s}
        driver.read.side_effect=slow_read
        def refresh(now):
            if clock[0]==93:
                stop.set()
                return ['XYZ'],'verified_catalog'
            return ['ABC'],'verified_catalog'
        with patch('feed.universe',side_effect=refresh),patch('time.monotonic',side_effect=lambda:clock[0]):
            monitor(driver,gate,lambda:({},{}),stop,invalidate,report)
        driver.connect.assert_called_once()
        driver.close.assert_called_once()
        self.assertEqual(gate.submit.call_count,2)
        report.assert_any_call('CONFIRMED_REVISIT',31)
        invalidate.assert_called_once()

    def test_stop_during_read(self):
        from android_reader import monitor
        from unittest.mock import Mock
        from threading import Event
        stop=Event()
        driver,gate=Mock(),Mock()
        driver.read.side_effect=lambda symbol:stop.set()
        with patch('feed.universe',return_value=(['ABC'],'verified_catalog')):
            monitor(driver,gate,lambda:({},{}),stop,Mock(),Mock())
        gate.submit.assert_not_called()
        driver.close.assert_called_once()

    def test_reference_outlives_session(self):
        from android_reader import monitor
        from threading import Event
        from unittest.mock import Mock
        for mode in ('stop','catalog','partial','expired','rejected'):
            with self.subTest(mode=mode),patch.dict(os.environ,BIST_DEPTH='10'):
                stop=Event()
                clock=[0]
                driver,report,invalidate=Mock(),Mock(),Mock()
                row=frame(1000,10)
                driver.read.return_value=row
                parts=decode('ABC',row,1000,3000)
                events=[]
                now=[1000000000]
                def ref(symbol,kind):
                    if mode=='stop':
                        stop.set()
                    if mode=='catalog':
                        clock[0]=31
                    return dict(parts[kind],symbol=symbol,exchange_ts_ms=1000,source='REF',status='LIVE')
                def receive(event):
                    if events and mode=='rejected':
                        raise ValueError('rejected')
                    events.append(event)
                    if mode=='expired':
                        now[0]+=3000000000
                    if mode=='partial':
                        stop.set()
                def catalog(now):
                    return (['XYZ'] if clock[0] else ['ABC']),'verified_catalog'
                invalidate.side_effect=stop.set
                gate=ScreenGate('SCREEN','REF',ref,receive,3000)
                with patch('time.time_ns',side_effect=lambda:now[0]),patch('time.monotonic',side_effect=lambda:clock[0]),patch('feed.universe',side_effect=catalog):
                    monitor(driver,gate,lambda:({},{}),stop,invalidate,report)
                self.assertEqual(len(events),int(mode in ('partial','expired','rejected')))
                self.assertFalse(any(path.endswith('/quote') for path,_ in events))
                self.assertFalse(gate.last)
                invalidate.assert_called_once()
                driver.close.assert_called_once()
                report.assert_not_called()
