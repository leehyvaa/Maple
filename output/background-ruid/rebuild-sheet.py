import json
from PIL import Image,ImageDraw
items=[x['value'] for x in json.load(open('output/background-ruid/rebuild-details.json',encoding='utf8')) if x['status']=='fulfilled']
for page in range((len(items)+11)//12):
 sheet=Image.new('RGB',(1600,1200),'#627078');d=ImageDraw.Draw(sheet)
 for i,item in enumerate(items[page*12:page*12+12]):
  x=i%4*400;y=i//4*400
  im=Image.open('output/background-ruid/rebuild-'+item['id']+'.png').convert('RGBA');im.thumbnail((385,295))
  sheet.paste(im,(x+(400-im.width)//2,y+5),im)
  d.text((x+8,y+308),str(page*12+i)+' '+item['id'][:12],fill='white')
  d.text((x+8,y+326),str(item['detail']['payload']['width'])+'x'+str(item['detail']['payload']['height']),fill='white')
  d.text((x+8,y+344),str(item['tags']['tags'].get('path',[]))[:58],fill='white')
  d.text((x+8,y+362),str(item['tags']['tags'].get('subPath',[]))[:58],fill='white')
 sheet.save('output/background-ruid/rebuild-sheet-'+str(page)+'.jpg',quality=96)
