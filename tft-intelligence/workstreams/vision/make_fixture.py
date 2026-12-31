#!/usr/bin/env python3
"""Create an original silent geometric (NOT TFT) VFR machine/annotation contract fixture."""
from pathlib import Path
import argparse, hashlib, json, shutil, subprocess, tempfile
from PIL import Image,ImageDraw,ImageFont
from vision import sha
W,H=640,400; viewport=[0,.05,1,.95]
icon_box=(448,74,512,138);digit_box=(64,74,192,138)
def norm(box):
    return [box[0]/640,(box[1]-20)/360,box[2]/640,(box[3]-20)/360]
def generate(out):
    out.mkdir(parents=True,exist_ok=True)
    fpath='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    try:font=ImageFont.truetype(fpath,44)
    except OSError:raise SystemExit('Fixture generation needs DejaVu Sans Bold. Install fonts-dejavu-core.')
    icons={}
    for name,color,shape in [('shape_triangle',(0,160,200),'tri'),('shape_square',(225,99,0),'sqr')]:
        im=Image.new('RGB',(64,64),'white'); d=ImageDraw.Draw(im)
        if shape=='tri':d.polygon([(32,3),(61,59),(3,59)],fill=color)
        else:d.rectangle((5,5,58,58),fill=color)
        icons[name]=im;im.save(out/(name+'.png'))
    durations=[.12,.28,.2,.16,.4,.2];states=[('42','shape_triangle'),('42','shape_triangle'),None,None,('57','shape_square'),('57','shape_square'),('57','shape_square')]
    with tempfile.TemporaryDirectory(dir=out) as temp:
        tmp=Path(temp); commands=[]
        for i,state in enumerate(states):
            im=Image.new('RGB',(W,H),'black');d=ImageDraw.Draw(im)
            if state:
                d.rectangle((0,20,639,379), fill=(68,105,120) if i<2 else (92,105,72))
                d.rectangle((64,74,191,137),fill='white');d.text((78,77),state[0],fill='black',font=font)
                im.paste(icons[state[1]],icon_box[:2]);d.rectangle((210,170,400,250),outline='white',width=4)
                if i==4:d.rectangle((64,74,191,137),fill=(50,50,50))
            im.save(tmp/f'f{i}.png');commands.append(f"file 'f{i}.png'\n")
            if i<len(durations):commands.append(f'duration {durations[i]}\n')
        (tmp/'list.txt').write_text(''.join(commands))
        subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','1','-i',str(tmp/'list.txt'),'-fps_mode','vfr','-c:v','ffv1','-threads','1',str(out/'fixture.mkv')],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=pts_time','-of','json',str(out/'fixture.mkv')]))
    actual=[round(float(f['pts_time'])*1_000_000) for f in probe['frames']]
    if actual != [0,120000,400000,600000,760000,1160000,1360000]:
        raise ValueError(f"Unexpected generated frame timestamps: {actual}")
    fields=[{'field':'fixture.counter_text','kind':'ocr','rect':norm(digit_box),'pattern':'[0-9]{2}','min_score':.55},
            {'field':'fixture.shape_id','kind':'template','rect':norm(icon_box),'templates':{k:k+'.png' for k in icons},'min_score':.95,'min_margin':.05},
            {'field':'fixture.board','kind':'region','rect':norm((210,170,400,250))}]
    def seg(name,start,end,mask):return {'segment_id':name,'start_us':start,'end_us':end,'view':'synthetic_test_panel','viewport':viewport,'occlusions':[norm(digit_box)] if mask else [],'fields':fields}
    prof={'source_class':'synthetic_fixture','asset_sha256':sha(out/'fixture.mkv'),'frame_size':[W,H],'segments':[seg('panel-A',0,400000,False),seg('panel-B-covered',760000,1160000,True),seg('panel-B-clear',1160000,1500000,False)]}
    (out/'calibration.json').write_text(json.dumps(prof,indent=2)+'\n')
    truth=[{'elapsed_us':v,'counter_text':None if i in (2,3,4) else states[i][0],'shape_id':None if not states[i] else states[i][1],'view':'unknown' if not states[i] else 'synthetic_test_panel'} for i,v in enumerate(actual)]
    (out/'ground_truth.json').write_text(json.dumps(truth,indent=2)+'\n')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('out',type=Path);generate(ap.parse_args().out)
