import argparse,json,time
from pathlib import Path
from PIL import Image,ImageDraw
import torch
from torchvision.models.detection import maskrcnn_resnet50_fpn,MaskRCNN_ResNet50_FPN_Weights
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--input',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 weights=MaskRCNN_ResNet50_FPN_Weights.DEFAULT;model=maskrcnn_resnet50_fpn(weights=weights).eval().cuda();im=Image.open(a.input).convert('RGB');x=weights.transforms()(im).cuda();start=time.time()
 with torch.inference_mode():out=model([x])[0]
 d=ImageDraw.Draw(im);rows=[]
 for box,score,label in zip(out['boxes'].cpu(),out['scores'].cpu(),out['labels'].cpu()):
  if score<.5:continue
  b=[round(float(v),1) for v in box];d.rectangle(b,outline='lime',width=3);rows.append({'box':b,'coco_label':int(label),'model_score':float(score),'score_type':'COCO detector confidence; not character identity'})
 im.save(a.output);Path(str(a.output)+'.json').write_text(json.dumps({'model':'maskrcnn_resnet50_fpn_coco','runtime_seconds':time.time()-start,'regions':rows},indent=2));print(json.dumps({'regions':len(rows),'runtime':time.time()-start}))
if __name__=='__main__':main()
