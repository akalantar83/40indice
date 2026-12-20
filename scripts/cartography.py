from collections import defaultdict
import pickle
from PIL import Image, ImageDraw, ImageFont
from shapely import box, LineString
import math

places, boundaries, greens, services, roads = pickle.load(open('/tmp/objects','rb'))
width, height = 4000, 3800
ratio = width / .15
vertical = ratio / math.cos(math.radians(35.765))
def xy(longitude,latitude):
    return (round(width/2+(longitude-51.4045)*ratio),round(height/2-(latitude-35.765)*vertical))

image = Image.new('RGB',(width,height),'#e9e9e7')
pen = ImageDraw.Draw(image)
bounds = box(51.329,35.706,51.48,35.824)
for shape in greens:
    if shape.intersects(bounds):
        for part in shape.geoms:
            pen.polygon([xy(*point) for point in part.exterior.coords], '#bfdfb6' if part.area>.000001 else '#c7e2c0')
groups = defaultdict(list)
road_names = defaultdict(list)
for category,name,points in roads:
    if len(points)<2: continue
    path = [xy(*point) for point in points]
    groups[category].append(path)
    if name and category in ['trunk','primary','secondary','tertiary'] and len(name)<30:
        road_names[category,name].append(LineString(path))

for categories, weight, fill, edge in [
    ('service footway steps pedestrian path',2,'#fafbf8',None),
    ('residential unclassified living_street',5,'#ffffff',None),
    ('tertiary tertiary_link',8,'#ffffff','#d5d7d8'),
    ('secondary secondary_link',10,'#ffffff','#d9dadb'),
    ('primary primary_link',12,'#fffdf7','#d6d6ce'),
    ('trunk_link motorway_link',8,'#fff2c2','#edd399'),
    ('trunk motorway',15,'#ffe5a0','#ebc678')]:
    paths = [path for category in categories.split() for path in groups[category]]
    if edge:
        for path in paths: pen.line(path,edge,weight+4,joint='curve')
    for path in paths: pen.line(path,fill,weight,joint='curve')

used = []
def label(name,center,size,angle,color):
    left,top = center
    font = ImageFont.truetype('/tmp/vazir.ttf',size)
    layer = Image.new('RGBA',(int(font.getlength(name))+36,size*2))
    ImageDraw.Draw(layer).text((layer.width/2,size),name,font=font,fill=color,anchor='mm',direction='rtl',stroke_width=4,stroke_fill='#ffffffea')
    layer = layer.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
    footprint = box(left-layer.width/2-25,top-layer.height/2-30,left+layer.width/2+25,top+layer.height/2+30)
    if any(footprint.intersects(other) for other in used): return False
    used.append(footprint)
    image.paste(layer,(round(left-layer.width/2),round(top-layer.height/2)),layer)
    return True

for category in ['trunk','primary','secondary','tertiary']:
    for (kind,name),lines in sorted(road_names.items(),key=lambda pair:-max(line.length for line in pair[1])):
        if category!=kind: continue
        for line in sorted(lines,key=lambda line:-line.length):
            if line.length<max(96,9*len(name)): continue
            center = line.interpolate(.5,normalized=True)
            if not 0<center.x<width or not 0<center.y<height: continue
            first = line.interpolate(.2,normalized=True)
            last = line.interpolate(.8,normalized=True)
            angle = math.degrees(math.atan2(first.y-last.y,last.x-first.x))
            if label(name,(center.x,center.y),30 if category=='trunk' else 26,(angle+90)%180-90,'#847758' if category=='trunk' else '#848788'): break
image.resize((3200,3040),Image.Resampling.LANCZOS).save('public/img/vanak.webp',quality=93)
image.crop((880,950,3120,2850)).resize((960,815),Image.Resampling.LANCZOS).save('/tmp/base.png')
