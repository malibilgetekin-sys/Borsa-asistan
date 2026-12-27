"""Synthetic UI contracts only. No provider resource identifiers assumed."""
from unittest import TestCase
from unittest.mock import patch
from xml.etree.ElementTree import Element, SubElement, tostring
from android_ui import ForInvest
from android_reader import ScreenGate, decode
from test_android_reader import frame
import os
import time


class ForInvestUI(TestCase):
    def setUp(self):
        self.now=time.time_ns()//1000000
        self.fields=frame(self.now,10)
        self.home=Element('hierarchy')
        self.detail=Element('hierarchy')
        self.attrs={'package':'foreks.android','class':'android.widget.TextView'}
        self.row=SubElement(self.home,'node',dict(self.attrs,text='ABC',enabled='true',
            clickable='true',bounds='[4,4][44,44]',**{'resource-id':'foreks.android:id/test_row'}))
        def cell(value):
            if isinstance(value,list):
                return [cell(x) for x in value]
            key='test_'+str(len(self.detail))
            SubElement(self.detail,'node',dict(self.attrs,text=str(value),
                **{'resource-id':'foreks.android:id/'+key}))
            return key
        self.layout={k:cell(v) for k,v in self.fields.items()}
        self.driver=ForInvest('emulator-5584',{'base.apk':'a'*64,'split_config.x86.apk':'b'*64},
                              'test_row',self.layout)
        self.actions=[]
        self.pages=[self.home,self.detail]
        self.paths=b'package:/data/app/app/base.apk\npackage:/data/app/app/split_config.x86.apk'
        self.installer=b'package:foreks.android installer=com.android.vending'
        self.driver._adb=self.command

    def command(self,*args):
        if args[1]=='getprop':return b'1'
        if args[1:3]==('pm','list'):return self.installer
        if args[1:3]==('pm','path'):return self.paths
        if args[1]=='sha256sum':return (b'a' if args[2].endswith('base.apk') else b'b')*64
        if args[1]=='am':return b''
        if args[1]=='dumpsys':return b'mCurrentFocus=Window{123 u0 foreks.android/.Demo}'
        if args[1]=='uiautomator':return tostring(self.pages.pop(0))
        if args[1]=='input':
            self.actions.append(args[2:])
            return b''
        self.fail('Unexpected device command')

    def test_screen_to_gate(self):
        with patch.dict(os.environ,BIST_DEPTH='10'):
            self.driver.connect()
            original=decode('ABC',self.fields,self.now,3000)
            def ref(symbol,k):
                return dict(original[k],source='REF',status='LIVE',symbol=symbol,exchange_ts_ms=self.now)
            events=[]
            gate=ScreenGate('ANDROID_SCREEN','REF',ref,events.append,3000)
            gate.submit('ABC',self.driver.read('ABC'))
            self.assertEqual(self.actions,[('tap','24','24'),('keyevent','BACK')])
            self.assertEqual([p.split('/')[-1] for p,_ in events],['order-book','akde','trade','quote'])

    def test_pins(self):
        self.driver.hashes['split_config.x86.apk']='c'*64
        with self.assertRaises(PermissionError):self.driver.connect()
        self.driver.hashes['split_config.x86.apk']='b'*64
        self.installer=b'package:foreks.android installer=unknown'
        with self.assertRaises(PermissionError):self.driver.connect()
        self.assertFalse(self.driver.ready)

    def test_blocked_windows(self):
        for change in ({'package':'foreign'},{'password':'true'},{'text':'Emir ver'},
                       {'text':'Giriş yap'},{'class':'android.widget.EditText'}):
            self.driver.connect()
            self.pages=[self.home]
            old=self.row.attrib.copy()
            self.row.attrib.update(change)
            with self.assertRaises(PermissionError):self.driver.read('ABC')
            self.row.attrib=old
            self.assertFalse(self.driver.ready)
        self.assertFalse(self.actions)

    def test_changed_detail(self):
        self.driver.connect()
        self.detail[0].set('text','XYZ')
        with self.assertRaises(ConnectionError):self.driver.read('ABC')
        self.assertFalse(self.driver.ready)

    def test_missing_or_duplicate(self):
        self.driver.connect()
        self.home.append(self.row)
        with self.assertRaises(ValueError):self.driver.read('ABC')
        self.assertFalse(self.actions)
