"""Genuine pretrained ResNet-50 embedding benchmark; no colour-statistics path."""
import argparse,json,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--character',required=True);p.add_argument('--limit',type=int,default=50);a=p.parse_args()
 import torch
 from torchvision.models import resnet50,ResNet50_Weights
 from PIL import Image,ImageDraw
 refs=[x for x in (ROOT/'character-canon/references'/a.character).iterdir() if x.is_file() and x.name!='.gitkeep']
 candidates=json.loads((ROOT/'outputs/character-candidates-manifest.json').read_text())['candidates'][:a.limit]
 weights=ResNet50_Weights.IMAGENET1K_V2;model=resnet50(weights=weights);model.fc=torch.nn.Identity();model.eval();pre=weights.transforms()
 device='cuda' if torch.cuda.is_available() else 'cpu';model.to(device)
 def emb(path):
  with torch.inference_mode():return torch.nn.functional.normalize(model(pre(Image.open(path).convert('RGB')).unsqueeze(0).to(device)),dim=1).cpu()[0]
 start=time.time();seed=torch.stack([emb(x) for x in refs]).mean(0);seed=torch.nn.functional.normalize(seed,dim=0)
 rows=[]
 for item in candidates:
  path=ROOT/item['path']
  if not path.exists():continue
  score=float(torch.dot(seed,emb(path)));rows.append(dict(item,model='ResNet50_Weights.IMAGENET1K_V2',cosine_similarity=score,confidence_label='uncalibrated cosine similarity; not a probability'))
 rows.sort(key=lambda x:x['cosine_similarity'],reverse=True);out=ROOT/'character-templates'/a.character/'review';out.mkdir(parents=True,exist_ok=True)
 sheet=Image.new('RGB',(1000,800),'white');d=ImageDraw.Draw(sheet);d.text((10,10),f'{a.character} pretrained ResNet50 regions — uncalibrated cosine',fill='black')
 for i,row in enumerate(rows[:20]):
  im=Image.open(ROOT/row['path']).convert('RGB');im.thumbnail((180,110));x=(i%5)*200;y=40+(i//5)*185;sheet.paste(im,(x,y));d.text((x,y+115),f"{row['episode_id']} {row['timestamp_seconds']}s",fill='black');d.text((x,y+132),f"cos {row['cosine_similarity']:.3f}",fill='black')
 sheet.save(out/'pretrained-ranked-regions.png');(out/'pretrained-benchmark.json').write_text(json.dumps({'model':'ResNet50_Weights.IMAGENET1K_V2','device':device,'runtime_seconds':time.time()-start,'results':rows[:20]},indent=2));print(json.dumps({'results':len(rows),'device':device,'runtime':time.time()-start}))
if __name__=='__main__':main()
