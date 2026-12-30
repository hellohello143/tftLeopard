import io,json,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',42);out=[]
for text in ['123','10','0','3-2']:
 im=Image.new('L',(190,90),255);ImageDraw.Draw(im).text((16,13),text,font=f,fill=0);b=io.BytesIO();im.save(b,format='PNG')
 for name,data in [('installed','/usr/share/tesseract-ocr/5/tessdata'),('best',str(ROOT/'tesseract-best'))]:
  r=subprocess.run(['tesseract','stdin','stdout','--tessdata-dir',data,'--oem','1','--psm','7','-l','eng','-c','tessedit_char_whitelist=0123456789-'],input=b.getvalue(),capture_output=True,timeout=10)
  word=r.stdout.decode().strip();out.append({'generated_text':text,'model':name,'returncode':r.returncode,'output':word,'equal':word==text})
(ROOT/'tesseract-crisp-positive-control.json').write_text(json.dumps({'scope':'original generic clean high-resolution synthetic digits, smoke control only','records':out},indent=2))
assert all(x['equal'] and x['returncode']==0 for x in out)
