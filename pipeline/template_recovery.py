#!/usr/bin/env python3
"""Reference-guided, non-generative recovery of authentic episode imagery."""
import argparse, hashlib, json, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageStat
from io import BytesIO

ROOT=Path(__file__).resolve().parents[1]
VIEWS=['front','left','right','back','front-left-three-quarter','front-right-three-quarter','rear-left-three-quarter','rear-right-three-quarter','head']

def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''): h.update(b)
 return h.hexdigest()

def discover_references(root):
 return {p.name:[x for x in p.iterdir() if x.is_file() and x.name!='.gitkeep'] for p in root.iterdir() if p.is_dir() and any(x.is_file() and x.name!='.gitkeep' for x in p.iterdir())}

def load_candidates(): return json.loads((ROOT/'outputs/character-candidates-manifest.json').read_text())['candidates']

def resolve_reference(path,candidates):
 digest=sha(path); name=path.name
 for item in candidates:
  # A manual move intentionally removes the candidate from its former flat
  # directory; its deterministic provenance filename remains authoritative.
  if Path(item['path']).name==name: return dict(item,reference_path=str(path.relative_to(ROOT)).replace('\\','/'),reference_sha256=digest,resolution='manifest_filename_after_manual_move')
  candidate=ROOT/item['path']
  if candidate.exists() and sha(candidate)==digest: return dict(item,reference_path=str(path.relative_to(ROOT)).replace('\\','/'),reference_sha256=digest,resolution='manifest_checksum')
 return {'reference_path':str(path.relative_to(ROOT)).replace('\\','/'),'reference_sha256':digest,'source_path':None,'timestamp_seconds':None,'crop':None,'resolution':'unknown'}

def identity_allowed(requested, observed): return not (requested=='hordak' and observed=='oracle-of-zalesia')
def approved_for_canon(record): return record.get('approval_status')=='user_approved'

def frame(source,timestamp):
 raw=subprocess.check_output(['ffmpeg','-hide_banner','-loglevel','error','-ss',f'{timestamp:.3f}','-i',str(source),'-frames:v','1','-f','image2pipe','-vcodec','png','pipe:1'])
 return Image.open(BytesIO(raw)).convert('RGB')

def expanded_crop(image,crop):
 if not crop:return image
 x,y,w,h=crop['x'],crop['y'],crop['width'],crop['height']; cx=x+w//2; cy=y+h//2
 # Expand around the manually selected fragment without changing pixels.
 size=max(w,h)*2
 return image.crop((max(0,cx-size//2),max(0,cy-size//2),min(image.width,cx+size//2),min(image.height,cy+size//2)))

def surrounding(source,timestamp,crop):
 results=[]
 for delta in (-2,-1,-.5,.5,1,2):
  try:
   im=frame(source,max(0,timestamp+delta)); candidate=expanded_crop(im,crop)
   results.append((timestamp+delta,candidate))
  except subprocess.CalledProcessError: pass
 return results

def score(image):
 # Real-pixel, lightweight quality score: detail/contrast plus usable area.
 stat=ImageStat.Stat(image.convert('L')); return round(stat.var[0]+(image.width*image.height)/10000,2)

def write_sheet(character, choices, directory):
 cards=[]; width,height=1600,1000
 sheet=Image.new('RGB',(width,height),(235,233,225)); d=ImageDraw.Draw(sheet)
 d.text((30,20),f'{character} — candidate association only; identity pending visual approval',fill=(20,20,20))
 for i,view in enumerate(VIEWS):
  x=20+(i%3)*525;y=70+(i//3)*300;d.rectangle((x,y,x+500,y+270),outline=(50,50,50),width=2);d.text((x+10,y+10),view,fill=(20,20,20))
  choice=choices.get(view)
  if choice:
   image=choice['image'].copy(); image.thumbnail((470,220));sheet.paste(image,(x+15,y+40));d.text((x+10,y+245),'authentic source crop — identity pending',fill=(90,60,0))
  else:d.text((x+10,y+140),'MISSING — no authentic view recovered',fill=(130,30,30))
 sheet.save(directory/'turnaround.png')

def process_character(character, references, output_root):
 candidates=load_candidates(); out=output_root/character; auth=out/'authentic'; review=out/'review'; auth.mkdir(parents=True,exist_ok=True);review.mkdir(parents=True,exist_ok=True)
 records=[]; choices={}
 for index,ref in enumerate(references):
  resolved=resolve_reference(ref,candidates); before=sha(ref)
  if not resolved['source_path']:
   records.append(dict(resolved,approval_status='pending',status='ambiguous'));continue
  source=ROOT/resolved['source_path']; original=frame(source,resolved['timestamp_seconds']); crop=expanded_crop(original,resolved['crop'])
  recovered=auth/f'seed-{index:02d}-t{resolved["timestamp_seconds"]:.3f}.png'; crop.save(recovered)
  nearby=surrounding(source,resolved['timestamp_seconds'],resolved['crop']); best=max([(resolved['timestamp_seconds'],crop)]+nearby,key=lambda item:score(item[1]))
  best_path=auth/f'seed-{index:02d}-best-t{best[0]:.3f}.png';best[1].save(best_path)
  view='head' if crop.height<crop.width else 'front'
  record=dict(resolved,source_sha256=sha(source),recovered_path=str(recovered.relative_to(ROOT)).replace('\\','/'),best_path=str(best_path.relative_to(ROOT)).replace('\\','/'),operations=['recover_uncropped_source_frame','expand_fragment_crop','search_surrounding_frames'],view=view,asset_type='authentic_conventional_crop',segmentation_quality='fallback_conventional_crop',identity_confidence='manual-seed-provenance',completeness='partial_or_obstructed',approval_status='pending',reference_unchanged=(before==sha(ref)),score=score(best[1]))
  records.append(record)
  if view not in choices or record['score']>choices[view]['record']['score']:choices[view]={'image':best[1],'record':record}
 # Do not create named view assets unless actual recovered imagery is present.
 for view,choice in choices.items(): choice['image'].save(out/f'{view}.png')
 write_sheet(character,choices,out)
 manifest={'schema':'character-template/v1','character_id':character,'manual_references':[str(p.relative_to(ROOT)).replace('\\','/') for p in references],'records':records,'missing_views':[v for v in VIEWS if v not in choices],'approval_status':'pending','animation_eligible':False}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 return manifest

def main():
 p=argparse.ArgumentParser();p.add_argument('--character',action='append');p.add_argument('--output',default='character-templates');a=p.parse_args()
 from resource_guard import report
 if not report()['safe_to_start']:return 2
 refs=discover_references(ROOT/'character-canon/references'); selected={k:v for k,v in refs.items() if not a.character or k in a.character}
 manifests=[process_character(k,v,ROOT/a.output) for k,v in selected.items()]
 root=ROOT/a.output;root.mkdir(exist_ok=True);(root/'index.json').write_text(json.dumps({'characters':[m['character_id'] for m in manifests]},indent=2)+'\n');(root/'README.md').write_text('# Character templates\n\nLocal authentic recovery outputs; all are pending human approval.\n')
 print(json.dumps({'processed':[m['character_id'] for m in manifests]}))
if __name__=='__main__':main()
