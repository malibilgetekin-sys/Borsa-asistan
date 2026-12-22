from PIL import Image,ImageDraw,ImageFont
import io,ocr_review,time
img=Image.new('L',(1200,2000),255)
d=ImageDraw.Draw(img)
font=ImageFont.truetype('DejaVuSansMono.ttf',48)
for i in range(25):d.text((20,80*i),f'{1200+i}    100,{90-i}    101,{10+i}    {2300+i}',0,font)
for n in [1,10,15,20,25]:
 data=io.BytesIO()
 img.crop((0,0,1200,80*n)).save(data,'PNG')
 t=time.monotonic()
 try:
  r=ocr_review.review(data.getvalue(),n)
  assert r['rows']==[[1200+i,f'100.{90-i}',f'101.{10+i}',2300+i] for i in range(n)]
  print(n,'OK',time.monotonic()-t)
 except ValueError as e:print(n,e)
