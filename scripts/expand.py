from collections import defaultdict, Counter
from math import radians, cos
from pathlib import Path
import re
import csv
import numpy as np
import rasterio
import shapely as geo
from scipy.spatial import cKDTree
from snapshot import admin, areas, catalog, counties, encode, folder, key, names, quote, read, root, shape_for, towns

aliases = {
    'مرجقل':'مرجغل', 'زرگر':'زرگر شهر', 'بناب مرند':'بناب جدید', 'نوشین':'نوشین شهر', 'سیلوانه':'سیلوانا',
    'هلشی':'اهلشی','بانوره':'بانه وره','آزادی':'شهر آزادی','صفاییه':'صفائیه (فردوسیه)','بایک':'بایگ',
    'چناره':'شهر جدید چناره','فرادبنه':'فرادنبه','کیان':'شهر کیان','سردشت':'سردشت لردگان',
    'امام حسن':'بندر امام حسن','تنب بزرگ':'جزیره تنب بزرگ','کنگ':'بندر کنگ','چارک':'بندر چارک',
    'لافت':'بندر لافت','بیکاء':'بیکاه','هنگوییه':'هنگویه','کوهیچ':'کوهیج','حسن آباد':'حسن آباد فشافویه',
    'قیام دشت':'شهرک قیامدشت','هشتجین':'هشجین','زهرا':'شهر زهرا','اسلام اباد':'اسلام آباد مغان',
    'ضیاآباد':'ضیاء آباد','مزرعه':'مزرعه کتول','آبیز':'آبیز جدید','شرفخانه':'بندر شرفخانه',
    'آبش احمد':'آبیش احمد','دینور':'دینور (میان راهان)','حر':'حر ریاحی','میداود':'ميداوود','خانیمن':'Khaniman',
    'مبارک آباد دیز':'مبارک آباد','کارزین/فتح آباد':'کارزین','خیرآباد':'خیرآباد توللی','پاسفید':'هور پاسفید',
    'اسحق آباد':'اسحاق آباد','چگرد':'چگردک','هیدوچ':'هیدوج','گتیج':'کتیج','بلبان آباد':'بلبلان آباد',
    'گوزلدره  سفلی':'گوزلدره','پل':'بندر پل','گروک':'گروگ','کوهستک':'بندر کوهستک',
}

def dataset(name):
    with (root/name).open(encoding='utf-8-sig') as source:
        return list(csv.DictReader(source))

def new_info(point):
    return dict(point=point, outline=[], area=None, population=None, places=[], metrics={}, source='OSM')

def attach_geometry(info, shape):
    parts = geo.get_parts(shape.simplify(.000015))
    info['outline'] = [list(part.exterior.coords) for part in parts]
    info['holes'] = [[list(ring.coords) for ring in part.interiors] for part in parts]
    info['area'] = round(shape.area*111.32*110.95*cos(radians(info['point'][1])),5)

last = max(areas)
city_updates, renamed, moved = {}, {}, {}
supplement = {tuple(city['info']['point']):ident for ident,city in catalog.items() if ident.startswith('osm-')}
used = {tuple(city['info']['point']) for ident,city in catalog.items() if city['info'] and not ident.startswith('osm-')}
for identifier, city in catalog.items():
    if city['info']:
        continue
    county = counties[key(city['county'])]
    proposed = aliases.get(city['name'],city['name'])
    matches = [point for kind,point in names[key(proposed)] if kind in ('city','town') and len(county)==1 and county[0].covers(geo.Point(point)) and point not in used]
    if len(matches)!=1:
        continue
    center = matches[0]
    used.add(center)
    if center in supplement:
        previous = supplement[center]
        moved[previous] = identifier
        info = catalog[previous]['info'].copy()
    else:
        info = new_info(center)
    info['alias'] = proposed
    city_updates[identifier] = city['info'] = info
    renamed[identifier] = proposed

for previous, identifier in moved.items():
    for row in areas.values():
        if row['geography']['cityId']==previous:
            row['geography']['cityId'] = identifier
            row['city'] = catalog[identifier]['name']
    del catalog[previous]

limits = defaultdict(list)
for name,kind,level,ref,shape in admin:
    if kind in ('city','town') or (level=='7' and not kind and not name.startswith('دهستان')):
        limits[key(name.removeprefix('شهر '))].append((shape,ref))
new_shapes = {}
for identifier,city in catalog.items():
    info = city['info']
    if not info or info['outline']:
        continue
    matches = [(shape,ref) for name in {city['name'],renamed.get(identifier,city['name'])} for shape,ref in limits[key(name)] if shape.area<.25 and shape.contains(geo.Point(info['point']))]
    if matches:
        shape,ref = min(matches,key=lambda item:item[0].area)
        attach_geometry(info,shape)
        info['reference'] = ref
        new_shapes[identifier] = shape
        city_updates[identifier] = info

for zone in dataset('zones.csv'):
    info = catalog[zone['city_id']]['info']
    if info:
        info.setdefault('zones',[]).append([zone['id'],zone['name']])

capitals = {key(row['center_name']):row['province_id'] for row in dataset('capitals.csv')}
for row in dataset('official.csv'):
    if row['dataset']!='population' or row['scope']!='city' or row['quality_flag']!='verified':
        continue
    name = key(row['geography'])
    matches = [city for ident,city in catalog.items() if ident.startswith(capitals.get(name,'!')) and key(city['name'])==name]
    if len(matches)==1 and matches[0]['info']:
        matches[0]['info'].setdefault('census',{})[row['period']]=int(row['value'])

city_shapes = {ident:shape_for(city['info']) for ident,city in catalog.items() if city['info'].get('outline')}
polygon_keys = list(city_shapes)
polygons = geo.STRtree(list(city_shapes.values()))
centers = {ident:city['info']['point'] for ident,city in catalog.items() if city['info']}
center_keys = list(centers)
tree = cKDTree(np.array(list(centers.values()))*[91,111])
known = defaultdict(list)
for row in areas.values():
    known[key(row['name']).removeprefix('محله')].append(geo.Point(row['geography']['point']))
villages = geo.STRtree([geo.Point(point) for name,kind,point in towns if kind in ('village','hamlet')])

def register(name,shape,reference,estate):
    name = name.strip().replace('ي','ی').replace('ك','ک')
    label = key(name).removeprefix('محله')
    if not re.search('[آ-ی]',label) or not .00000065<shape.area<.0015 or len(label)<3 or re.match(r'^(ناحیه|منطقه|روستا|دهستان|محدوده|شهرستان|بخش|مرز)',label):
        return
    if any(shape.distance(point)<.004 for point in known[label]):
        return
    center = shape.representative_point()
    within = polygons.query(center,predicate='within')
    distance, nearest = tree.query(np.array(center.coords[0])*[91,111])
    if len(within)==1:
        identifier = polygon_keys[within[0]]
    elif not len(within) and distance<3 and center_keys[nearest] not in city_shapes and re.match(r'^(شهرک|کوی|محله|مسکن|مجتمع|فاز|برزن|خانه‌های|منازل)',name):
        identifier = center_keys[nearest]
    else:
        return
    if len(villages.query(shape,predicate='contains')) or key(catalog[identifier]['name'])==label or shape.contains(geo.Point(centers[identifier])):
        return
    if estate and not re.match(r'^(شهرک|کوی|محله|مسکن|مجتمع|فاز|برزن|خانه‌های|منازل|آپارتمان|شهرک‌|تعاونی|کوی‌|کوی |بلوک|ساختمان|کوهسار|کوی|کوی‌|محلۀ)',name):
        return
    info = new_info(center.coords[0])
    attach_geometry(info,shape)
    info.update(cityId=identifier,nearestCity=not len(within),reference=reference)
    if estate:
        info['estate']=reference
    index = max(areas)+1
    areas[index]=dict(city=catalog[identifier]['name'],name=name,id=index,geography=info)
    new_shapes[index] = shape
    known[label].append(center)

for name,kind,level,reference,shape in admin:
    if kind in ('quarter','suburb','neighbourhood','city_block') or (not kind and level in ('10','11')):
        register(name,shape,reference,False)
for name,reference,shape,kind in read('estates'):
    if not kind:
        register(name,shape,reference,True)

def info_for(index):
    return areas[index]['geography'] if isinstance(index,int) else catalog[index]['info']

for field, suffix in [('population',''), ('year2020','20'), ('year2015','15')]:
    with rasterio.open(root/f'pop{suffix}.tif') as layer:
        for index,shape in new_shapes.items():
            window = rasterio.windows.from_bounds(*shape.bounds,transform=layer.transform)
            window = rasterio.windows.Window(int(window.col_off),int(window.row_off),int(window.width)+2,int(window.height)+2)
            cells = layer.read(1,window=window)
            rows,columns = np.nonzero(cells>0)
            coords = layer.window_transform(window)*(columns+.5,rows+.5)
            value = round(float(cells[rows,columns][geo.contains_xy(shape,*coords)].sum()))
            if value>0:
                info = info_for(index)
                if field=='population':
                    info[field]=value
                else:
                    info.setdefault('demographics',{})[field]=value

services = read('services')
service_tree = geo.STRtree(geo.points([item[2:] for item in services]))
land = read('land')
land_tree = geo.STRtree([shape for kind,shape in land])
buildings = read('buildings')
building_tree = geo.STRtree(geo.points([item[:2] for item in buildings]))
updates = {}
shapes = {ident:shape_for(row['geography']) for ident,row in areas.items()}
shapes.update(city_shapes)
for index,shape in shapes.items():
    info = info_for(index)
    geo.prepare(shape)
    surface = 111320*110950*cos(radians(info['point'][1]))
    urban = {}
    parts = defaultdict(list)
    for position in land_tree.query(shape,predicate='intersects'):
        kind, polygon = land[position]
        category = {'retail':'commercial','orchard':'farmland'}.get(kind,kind)
        parts[category].append(polygon)
    for category,polygons_here in parts.items():
        clipped = geo.intersection(geo.union_all(polygons_here),shape)
        size = round(clipped.area*surface)
        if size>0:
            urban[category] = size
    indices = building_tree.query(shape,predicate='contains')
    if len(indices):
        urban['buildings'] = len(indices)
        urban['footprint'] = round(sum(buildings[position][2] for position in indices)*surface)
        levels = [int(buildings[position][3]) for position in indices if re.fullmatch('[1-9][0-9]?',buildings[position][3] or '')]
        if levels:
            urban.update(levelSamples=len(levels),meanLevels=round(sum(levels)/len(levels),2))
    if urban:
        info['urban']=urban
    if isinstance(index,int):
        extra = []
        for position in sorted(service_tree.query(shape,predicate='contains')):
            kind,name,longitude,latitude = services[position]
            extra.append([kind,name,round(longitude,6),round(latitude,6)])
        info['places'].extend(extra)
        if index<=last and (extra or urban):
            updates[index] = dict(urban=urban,extra=extra)
    else:
        city_updates.setdefault(index,{})['urban']=urban

def write(batch, statement):
    (folder/f'2026121822{batch:04d}_spatial.sql').write_text(statement+'\n')

for ident,city in catalog.items():
    for field in ['zones','census']:
        if field in city['info']:
            city_updates.setdefault(ident,{})[field] = city['info'][field]

def batches(items,size):
    for offset in range(0,len(items),size):
        yield items[offset:offset+size]

for batch,chunk in enumerate(batches(list(city_updates.items()),100)):
    records = ',\n'.join(f'({quote(ident)},{quote(encode(data))}::jsonb)' for ident,data in chunk)
    write(batch,"UPDATE cities AS target SET geography=coalesce(geography,'{}'::jsonb) || patch.data FROM (VALUES\n"+records+") AS patch(id,data) WHERE target.id=patch.id;")
if moved:
    records = ',\n'.join(f'({quote(old)},{quote(new)})' for old,new in moved.items())
    write(10,"UPDATE districts AS target SET geography=jsonb_set(target.geography,'{cityId}',to_jsonb(city_list.id)),city=city_list.name FROM (VALUES\n"+records+") AS patch(old_id,new_id) JOIN cities city_list ON city_list.id=patch.new_id WHERE target.geography->>'cityId'=patch.old_id;\nDELETE FROM cities WHERE id IN ("+','.join(map(quote,moved))+");")
for batch,chunk in enumerate(batches(list(updates.items()),640)):
    records = ',\n'.join(f'({ident},{quote(encode(data))}::jsonb)' for ident,data in chunk)
    write(11+batch,"UPDATE districts AS target SET geography=target.geography || jsonb_build_object('places',(target.geography->'places') || (patch.data->'extra'),'urban',patch.data->'urban') FROM (VALUES\n"+records+") AS patch(id,data) WHERE target.id=patch.id;")
for batch,chunk in enumerate(batches([row for index,row in areas.items() if index>last],150)):
    records = ',\n'.join(f"({row['id']},{quote(row['city'])},{quote(row['name'])},{quote(encode(row['geography']))}::jsonb)" for row in chunk)
    write(40+batch,'INSERT INTO districts (id,city,name,geography) VALUES\n'+records+';')

counts = Counter(row['geography']['cityId'] for row in areas.values())
districts = [row['geography'] for row in areas.values()]
totals = dict(cities=sum(not ident.startswith('osm-') for ident in catalog),cityPoints=len(centers),cityShapes=len(city_shapes),
    districts=len(areas),shapes=sum(bool(info['outline']) for info in districts),estates=sum('estate' in info for info in districts),
    population=sum(info['population'] is not None for info in districts),mapped=len(counts),adminMapped=sum(not ident.startswith('osm-') for ident in counts),
    additional=sum(ident.startswith('osm-') for ident in catalog),urban=sum(bool(info.get('urban')) for info in districts),
    newPlaces=sum(len(data['extra']) for data in updates.values())+sum(len(row['geography']['places']) for index,row in areas.items() if index>last),
    buildings=sum('buildings' in info.get('urban',{}) for info in districts), census=sum('census' in city['info'] for city in catalog.values()),
    zones=sum(len(city['info'].get('zones',[])) for city in catalog.values()))
initial_path = Path('src/lib/initial.ts')
content = initial_path.read_text().splitlines()
import json
initial = areas[json.loads(content[2].split(' = ',1)[1])['id']]
content[2] = 'export const initial: District = '+encode(initial)
content[4] = 'export const totals = '+encode(totals)
initial_path.write_text('\n'.join(content)+'\n')
print('Added centers:',len(renamed),'merged:',len(moved),'added outlines:',len(new_shapes),'new areas:',len(areas)-last)
print(totals)
print('Example:',initial['geography']['urban'])
print('Additional boundaries:',[(row['city'],row['name']) for index,row in areas.items() if index>last and 'estate' not in row['geography']][:40])
