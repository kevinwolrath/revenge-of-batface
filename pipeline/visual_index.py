#!/usr/bin/env python3
"""Persistent, local, non-generative episode-frame index and conservative gates."""
import argparse, hashlib, json, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageStat
from io import BytesIO
ROOT=Path(__file__).resolve().parents[1]; INDEX=ROOT/'outputs/visual-index.json'
GATES={'identity':85,'completeness':90,'angle':80,'isolation':85,'overall':85}
def episodes(): return sorted([p for p in (ROOT/'sources').rglob('*.mkv') if p.name!='.gitkeep'])
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def duration(p): return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(p)],text=True).strip())
def frame(p,t):
 raw=subprocess.check_output(['ffmpeg','-hide_banner','-loglevel','error','-ss',str(t),'-i',str(p),'-frames:v','1','-f','image2pipe','-vcodec','png','pipe:1']);return Image.open(BytesIO(raw)).convert('RGB')
def feature(im):
 small=im.resize((16,16)); stat=ImageStat.Stat(small); return [round(x,2) for x in stat.mean+stat.var]
def dist(a,b): return sum((x-y)**2 for x,y in zip(a,b))**.5
def confidence_label():return 'estimated visual similarity; not calibrated probability'
def qualifies(s,slot):
 if any(s.get(k) is None or s[k]<v for k,v in GATES.items()):return False
 return slot!='head' or s.get('head_visible') is True
def build(sample=30):
 old=json.loads(INDEX.read_text()) if INDEX.exists() else {'episodes':{}}
 for p in episodes():
  rel=str(p.relative_to(ROOT)).replace('\\','/'); digest=sha(p)
  if old['episodes'].get(rel,{}).get('checksum')==digest:continue
  frames=[]
  try:
   for t in range(0,int(duration(p)),sample): frames.append({'timestamp':t,'feature':feature(frame(p,t))})
   old['episodes'][rel]={'checksum':digest,'status':'completed','sample_seconds':sample,'frames':frames,'failures':[]}
  except Exception as e: old['episodes'][rel]={'checksum':digest,'status':'failed','frames':frames,'failures':[str(e)]}
 INDEX.parent.mkdir(exist_ok=True);INDEX.write_text(json.dumps(old));return old
def search(seed,limit=20):
 data=json.loads(INDEX.read_text()); f=feature(Image.open(seed).convert('RGB'));rows=[]
 for source,entry in data['episodes'].items():
  for item in entry['frames']:
   d=dist(f,item['feature']); rows.append({'source_path':source,'timestamp':item['timestamp'],'distance':d,'estimated_identity_confidence':round(max(0,100-d/8),1),'confidence_basis':confidence_label()})
 return sorted(rows,key=lambda x:x['distance'])[:limit]
def contact(character,seed,rows):
 out=ROOT/'character-templates'/character/'review';out.mkdir(parents=True,exist_ok=True);sheet=Image.new('RGB',(1200,900),'white');d=ImageDraw.Draw(sheet);d.text((10,10),f'{character}: ranked visual candidates — {confidence_label()}',fill='black')
 for i,row in enumerate(rows):
  im=frame(ROOT/row['source_path'],row['timestamp']);im.thumbnail((220,130));x=(i%5)*240;y=40+(i//5)*210;sheet.paste(im,(x,y));d.text((x,y+135),f"{Path(row['source_path']).name[:12]} {row['timestamp']}s",fill='black');d.text((x,y+152),f"estimated {row['estimated_identity_confidence']}%",fill='black')
 sheet.save(out/'ranked-contact-sheet.png')
def main():
 p=argparse.ArgumentParser();p.add_argument('command',choices=['build','search']);p.add_argument('--character');p.add_argument('--seed');a=p.parse_args()
 if a.command=='build':print(json.dumps({'indexed':len(build()['episodes'])}))
 else:
  rows=search(a.seed);contact(a.character,a.seed,rows);print(json.dumps(rows))
if __name__=='__main__':main()
