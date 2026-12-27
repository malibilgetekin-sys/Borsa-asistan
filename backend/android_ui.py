"""Dedicated local emulator only. No screenshots, credential input or transaction actions."""
import time
import re
import subprocess
import xml.etree.ElementTree as ET

STOCK='com.github.premnirmal.tickerwidget.dev'
HOME='com.github.premnirmal.ticker.home.HomeActivity'
DIGEST='fcabc3599a38d8aab728fd2b953463f6238b924fc7ddbd01333fb5e6b5959176'


class StockTicker:
    def __init__(self,serial):
        if not re.fullmatch('emulator-[0-9]{4,5}',serial):
            raise ValueError('Yalnız yerel emülatör')
        self.serial=serial
        self.ready=False

    def _adb(self,*args):
        try:
            return subprocess.run(['adb','-s',self.serial,*args],capture_output=True,
                                  check=True,timeout=40).stdout
        except subprocess.SubprocessError:
            raise ConnectionError('Android bağlantısı kesildi') from None

    def connect(self):
        self.ready=False
        if self._adb('shell','getprop','ro.kernel.qemu').strip()!=b'1':
            raise PermissionError('Emülatör kimliği')
        path=self._adb('shell','pm','path',STOCK).decode().strip()
        if not re.fullmatch(r'package:/data/app/[A-Za-z0-9._=/~-]+/base\.apk',path):
            raise PermissionError('Paket kimliği')
        digest=self._adb('shell','sha256sum',path[8:]).split()
        if not digest or digest[0].decode()!=DIGEST:
            raise PermissionError('Sürüm değişmiş')
        self._adb('shell','am','start','-W','-n',STOCK+'/'+HOME)
        self.ready=True

    def close(self):
        self.ready=False

    def screen(self):
        if not self.ready:
            raise PermissionError('Oturum kapalı')
        data=self._adb('exec-out','uiautomator','dump','/dev/tty')
        xml,end,_=data.partition(b'</hierarchy>')
        if not end or len(xml)>2_000_000 or b'<!' in xml:
            raise ConnectionError('Ekran okunamadı')
        try:
            root=ET.fromstring(xml+end)
        except ET.ParseError:
            raise ConnectionError('Ekran eksik') from None
        nodes=list(root.iter('node'))
        if not nodes:
            raise ConnectionError('Boş ekran')
        for node in nodes:
            a=node.attrib
            if a.get('package')!=STOCK or a.get('password')=='true' or re.search(
                    r'password|sign in|log in|şifre|oturum aç|otp\b',a.get('text','')+' '+a.get('content-desc',''),re.I):
                self.close()
                raise PermissionError('Oturum veya ekran değişti')
        return root

    @staticmethod
    def cards(root):
        if not any(n.get('text')=='Dev Today Stocks' for n in root.iter('node')):
            raise ValueError('İzleme listesi yok')
        found={}
        for node in root.iter('node'):
            if node.get('clickable')!='true' or node.get('enabled')!='true':
                continue
            labels=[x for x in node.iter('node') if x.get('class')=='android.widget.TextView']
            if len(labels)!=4:
                continue
            code,price,pct,change=[x.get('text','') for x in labels]
            if not re.fullmatch(r'[A-Z0-9^]{1,12}(?:\.IS)?',code) or not pct.endswith('%'):
                continue
            if code in found:
                raise ValueError('Tekrarlı kod')
            found[code]=(labels[0],price)
        return found

    def _focus(self, activity):
        lines=self._adb('shell','dumpsys','window','windows').decode().splitlines()
        if not any('mCurrentFocus=Window{' in line and
                   line.strip().endswith(' '+STOCK+'/'+activity+'}') for line in lines):
            self.close()
            raise ConnectionError('Pencere değişti')

    def detail(self, code):
        for attempt in range(2):
            try:
                label,_=self.cards(self.screen())[code]
                break
            except ConnectionError:
                if attempt or not self.ready:
                    raise
                time.sleep(1)
                self._focus(HOME)
        match=re.fullmatch(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]',label.get('bounds',''))
        if not match:
            raise ValueError('Konum')
        x,y,u,v=map(int,match.groups())
        if u<=x or v<=y:
            raise ValueError('Görünmeyen kod')
        self._focus(HOME)
        self._adb('shell','input','tap',str((x+u)//2),str((y+v)//2))
        # Compose renders the detail within HomeActivity. OCR only its ticker
        # header on a dedicated blank test profile, never prices or account fields.
        import io
        from PIL import Image
        for _ in range(3):
            time.sleep(.6)
            self._focus(HOME)
            png=self._adb('exec-out','screencap','-p')
            if not png.startswith(b'\x89PNG') or len(png)>4000000:
                raise PermissionError('Görüntü yok')
            with Image.open(io.BytesIO(png),formats=['PNG']) as image:
                if image.size!=(720,1280):
                    raise ValueError('Çözünürlük')
                buf=io.BytesIO()
                image.crop((20,68,420,152)).save(buf,format='PNG')
            try:
                lines=subprocess.run(['tesseract','stdin','stdout','--psm','7','tsv'],
                    input=buf.getvalue(),capture_output=True,check=True,timeout=3).stdout.decode().splitlines()
            except subprocess.SubprocessError:
                raise ConnectionError('OCR') from None
            words=[x.split('\t') for x in lines if x.startswith('5\t')]
            if len(words)==1 and words[0][-1]==code and float(words[0][-2])>=85:
                self._focus(HOME)
                self._adb('shell','input','keyevent','BACK')
                return code
        raise ConnectionError('Detay kodu doğrulanmadı')

    def read(self, symbol):
        # This specific public app supplies neither certified time nor depth.
        # Exercise navigation only. Never promote an unverified quote.
        self.detail(symbol+'.IS')
        raise ValueError('Doğrulanmış borsa zamanı ve kademe yok')
