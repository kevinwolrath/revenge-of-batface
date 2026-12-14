"""DINOv2-backed pending-review retrieval/contact sheets for extracted regions."""
import argparse,json
from pathlib import Path
import torch
from PIL import Image,ImageDraw
from torchvision.transforms import Compose,Resize,CenterCrop,ToTensor,Normalize
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('character');p.add_argument('regions');p.add_argument('--limit',type=int,default=12);a=p.parse_args()
 refs=list((ROOT/'character-canon/references'/a.character).glob('*.png')); regions=list((ROOT/a.regions).glob('*-r[0-9][0-9].png'))
 m=torch.hub.load('facebookresearch/dinov2','dinov2_vits14').eval().cuda();t=Compose([Resize(256),CenterCrop(224),ToTensor(),Normalize((.485,.456,.406),(.229,.224,.225))])
 def e(x):
  with torch.inference_mode():return torch.nn.functional.normalize(m(t(Image.open(x).convert('RGB')).unsqueeze(0).cuda()),dim=1)[0].cpu()
 seed=torch.nn.functional.normalize(torch.stack([e(x) for x in refs]).mean(0),dim=0); rows=sorted(((float(seed@e(x)),x) for x in regions),reverse=True)[:a.limit]
 out=ROOT/'character-templates'/a.character/'provisional';out.mkdir(parents=True,exist_ok=True);sheet=Image.new('RGB',(1200,900),'white');d=ImageDraw.Draw(sheet);d.text((10,10),f'{a.character}: DINOv2 ranked pending candidates',fill='black')
 for i,(score,x) in enumerate(rows):
  im=Image.open(x).convert('RGB');im.thumbnail((180,130));px=(i%6)*200;py=45+(i//6)*210;sheet.paste(im,(px,py));d.text((px,py+135),f'{score:.3f} {x.stem}',fill='black')
 sheet.save(out/'dino-ranked-pending.png');(out/'dino-ranked-pending.json').write_text(json.dumps([{'path':str(x.relative_to(ROOT)).replace('\\','/'),'similarity':s,'status':'pending_review'} for s,x in rows],indent=2))
if __name__=='__main__':main()
