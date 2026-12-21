"""Only on a disposable CI emulator. Insert a synthetic holding through 1.7 UI."""
import os,re,subprocess,time,sys
from xml.etree import ElementTree
assert os.getenv('GITHUB_ACTIONS')=='true' and os.environ['ANDROID_SERIAL']=='emulator-5554'
def adb(*args):
    return subprocess.check_output(['adb',*args],timeout=25)
def labels():
    time.sleep(1)
    adb('shell','uiautomator','dump','/sdcard/check.xml')
    for node in ElementTree.fromstring(adb('exec-out','cat','/sdcard/check.xml')).iter('node'):
        if node.get('package')!='com.kisiselborsa.asistani.migration':continue
        label=node.get('text','').lower().replace('ı','i').replace('i̇','i')
        yield label,node
def tap(term):
    for label,node in labels():
        if (term=='input' and node.get('class')=='android.widget.EditText') or term in label:
            l,t,r,b=map(int,re.findall(r'\d+',node.get('bounds')))
            adb('shell','input','tap',str((l+r)//2),str((t+b)//2))
            return
    raise AssertionError('Missing '+term)
if sys.argv[1]=='seed':
    tap('telefondan toplu')
    tap('input')
    adb('shell','input','text','ABC%s123%s20')
    tap('listeyi denetle')
    tap('kontrol ettim')
    time.sleep(2)
# 1.7 only has two numeric fields. Use distinct integers to avoid its locale bug.
for step in range(12):
    screen=list(labels())
    fields=[(label,node) for label,node in screen if node.get('class')=='android.widget.EditText' and re.fullmatch(r'[0-9]+[.][0-9]{4}',label)]
    if len(fields)==2 and any('komisyon oran' in label and node.get('class')=='android.widget.Button' for label,node in screen):
        if sys.argv[1]=='seed':
            assert [x[0] for x in fields]==['0.0000','0.0000']
            for i,(_,node) in enumerate(fields):
                l,t,r,b=map(int,re.findall(r'\d+',node.get('bounds')))
                adb('shell','input','tap',str((l+r)//2),str((t+b)//2))
                adb('shell','input','keyevent','KEYCODE_MOVE_END',*(['KEYCODE_DEL']*6))
                adb('shell','input','text',str(i+1))
            tap('komisyon oran')
            time.sleep(2)
        else:
            assert [x[0] for x in fields]==['1.0000','2.0000'], 'Fee preferences did not survive upgrade'
            print('PASS distinct commission preferences')
        break
    adb('shell','input','swipe','540','1640','540','1020','550')
else:
    raise AssertionError('Missing commission settings')
for _ in range(3):
    adb('shell','input','swipe','540','490','540','2090','260')
for i in range(8):
    screen=list(labels())
    if any('abc' in label and '123 lot' in label for label,_ in screen):
        print('PASS 123 lot holding '+sys.argv[1])
        break
    adb('shell','input','swipe','540','1950','540','710','450')
else:
    raise AssertionError('Missing synthetic holding '+sys.argv[1])
