"""Offline review of an authorized, pre-cropped numeric table. No capture or data feed."""
import csv,io,json,re,subprocess,sys
from decimal import Decimal

def parse(tsv,levels,image=None):
    retries=0
    if type(levels)!=int or not 1<=levels<=25:raise ValueError('Kademe sayısı')
    lines={}
    for r in csv.DictReader(io.StringIO(tsv),delimiter='\t'):
        if r['level']!='5':continue
        if not 85<=float(r['conf'])<=100:
            if image is None or retries>=6 or not 65<=float(r['conf'])<85:
                raise ValueError('Okuma güveni düşük')
            retries+=1
            x,y,w,h=(int(r[k]) for k in ('left','top','width','height'))
            crop=image.crop((max(0,x-18),max(0,y-18),min(image.width,x+w+18),min(image.height,y+h+18)))
            for scale in (2,1.5):
                buf=io.BytesIO()
                crop.resize((round(crop.width*scale),round(crop.height*scale))).save(buf,'PNG')
                run=subprocess.run(['tesseract','stdin','stdout','--psm','7','-c','tessedit_char_whitelist=0123456789,','tsv'],input=buf.getvalue(),
                                   timeout=2,check=True,capture_output=True)
                cells=[v for v in csv.DictReader(io.StringIO(run.stdout.decode()),delimiter='\t') if v['level']=='5']
                if len(cells)!=1 or cells[0]['text']!=r['text']:
                    raise ValueError('İkinci okuma uyuşmadı')
                if 85<=float(cells[0]['conf'])<=100:break
            else:raise ValueError('İkinci okuma doğrulanmadı')
        key=tuple(r[k] for k in ('page_num','block_num','par_num','line_num'))
        lines.setdefault(key,[]).append(r['text'])
    if len(lines)!=levels:raise ValueError('Satır sayısı uyuşmuyor')
    rows=[]
    for qty,bid,ask,size in lines.values():
        if not all(re.fullmatch('[1-9][0-9]{0,11}',x) for x in (qty,size)):raise ValueError('Lot')
        if not all(re.fullmatch('[0-9]{1,7},[0-9]{2}',x) for x in (bid,ask)):raise ValueError('Fiyat')
        b,a=[Decimal(x.replace(',','.')) for x in (bid,ask)]
        if not 0<b<a or rows and not (b<prev_b and a>prev_a):raise ValueError('Sıra')
        rows.append([int(qty),str(b),str(a),int(size)])
        prev_b,prev_a=b,a
    return dict(status='UNVERIFIED_OCR',live=False,signal_allowed=False,rows=rows)

def review(png,levels):
    if not png.startswith(b'\x89PNG\r\n\x1a\n') or len(png)>4000000 or not all(1<=int.from_bytes(png[i:i+4],'big')<=4096 for i in (16,20)):
        raise ValueError('PNG boyutu')
    result=subprocess.run(['tesseract','stdin','stdout','--psm','6','tsv'],input=png,timeout=8,check=True,capture_output=True)
    from PIL import Image
    with Image.open(io.BytesIO(png),formats=['PNG']) as image:
        return parse(result.stdout.decode(),levels,image)

if __name__=='__main__':
    print(json.dumps(review(sys.stdin.buffer.read(4000001),int(sys.argv[1]))))
