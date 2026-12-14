"""Create review-only reference sheets from supplied source-backed candidate crops.

This is deliberately a layout/provenance utility, not a recognition or view
classifier.  Empty view slots stay empty until independently reviewed model
evidence supports them.
"""
import argparse, json, hashlib
from pathlib import Path
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
SLOTS=("front","rear","left","right","front_3q","rear_3q","head","full_body")
def digest(p):
 h=hashlib.sha256(); h.update(p.read_bytes()); return h.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument("character",nargs="+");a=p.parse_args()
 for char in a.character:
  refs=sorted(x for x in (ROOT/"character-canon/references"/char).glob("*") if x.is_file() and x.name!='.gitkeep')
  out=ROOT/"character-templates"/char/"provisional";out.mkdir(parents=True,exist_ok=True)
  sheet=Image.new("RGB",(1600,1200),"white");d=ImageDraw.Draw(sheet);d.text((20,15),f"{char} — PROVISIONAL SOURCE CANDIDATES / PENDING REVIEW",fill="black")
  for i,slot in enumerate(SLOTS):
   x=20+(i%4)*395;y=55+(i//4)*220;d.rectangle((x,y,x+370,y+185),outline="gray",width=2);d.text((x+10,y+10),f"{slot}: unavailable / unverified",fill="gray")
  records=[]
  for i,ref in enumerate(refs):
   im=Image.open(ref).convert("RGB");im.thumbnail((180,150));x=20+(i%8)*195;y=520+(i//8)*200;sheet.paste(im,(x,y));d.text((x,y+155),ref.stem[:26],fill="black")
   records.append({"path":str(ref.relative_to(ROOT)).replace('\\\\','/'),"sha256":digest(ref),"identity_status":"pending_review","view":"unclassified","isolation":"not_claimed"})
  sheet.save(out/"reference-sheet-pending.png")
  (out/"manifest.json").write_text(json.dumps({"character":char,"status":"pending_review","slots":{s:"unavailable_unverified" for s in SLOTS},"candidates":records},indent=2)+"\n")
if __name__=='__main__':main()
