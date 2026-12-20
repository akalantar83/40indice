from pathlib import Path
from collections import defaultdict, Counter
import math, json, re, pickle, csv
import numpy as np
import shapely as geo
import rasterio
from rasterio.windows import from_bounds, Window

def normalize(text):
    return text.strip().replace('ي','ی').replace('ك','ک').replace('‌',' ')

def key(text):
    normalized = re.sub(r'[\sـ]+','',normalize(text)).replace('آ','ا').replace('ئ','ی').replace('أ','ا')
    return {'شهرقدس':'قدس','کوتعبدالله':'کوتعبداله','علیابادکتول':'علیاباد','صدرا':'شهرصدرا','چاهبهار':'چابهار','مراغه':'مراغه','بندرانزلی':'انزلی','هشتپر(تالش)':'هشتپر','شهرکرد':'شهرکرد','دوگنبدان':'گچساران','شهرداوداباد':'داوداباد','داووداباد':'داوداباد','تازهشهر':'تازهشهر','بندرماهشهر':'ماهشهر'}.get(normalized, normalized)

def records(filename):
    return csv.DictReader(open('/tmp/'+filename+'.csv'))

def as_json(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)

def literal(text):
    return "'" + text.replace("'", "''") + "'"

def geo_sql(data):
    return literal(as_json(data)) if data else 'NULL'

places,boundaries,*_ = pickle.load(open('/tmp/objects','rb'))
towns = defaultdict(list)
limits = defaultdict(list)
provinces = {item['id']:item['name'] for item in records('provinces-full')}
counties = {item['id']:item['name'] for item in records('counties-full')}
centers = {item['county_id']:item for item in records('county-centers')}
provinceShapes = [(name.removeprefix('استان '),shape) for name,kind,level,shape in boundaries if level=='4' and kind=='province']
for name,kind,point in places:
    if kind in ('city','town'): towns[key(name)].append(point)
for name,kind,level,shape in boundaries:
    if kind in ('city','town') or (not kind and level=='7'):
        limits[key(name)].append(shape)

raster = rasterio.open('/tmp/iran25.tif')
def city_geo(point, name, source):
    longitude,latitude = point
    result = dict(point=point,outline=[],metrics={},area=None,population=None,places=[],source=source)
    options = [shape for shape in limits[key(name)] if shape.contains(geo.Point(point)) and shape.area<.25]
    if not options: return result
    shape = min(options,key=lambda item:item.area)
    result['area'] = round(shape.area*111.32*110.95*math.cos(math.radians(latitude)),3)
    result['holes'] = []
    for part in geo.get_parts(shape.simplify(.0001)):
        result['outline'].append([[round(lon,5),round(lat,5)] for lon,lat in part.exterior.coords])
        result['holes'].append([[[round(lon,5),round(lat,5)] for lon,lat in ring.coords] for ring in part.interiors])
    window = from_bounds(*shape.bounds,transform=raster.transform)
    window = Window(int(window.col_off),int(window.row_off),int(window.width)+2,int(window.height)+2)
    pixels = raster.read(1,window=window)
    rows,cols = np.nonzero(pixels>0)
    coords = raster.window_transform(window)*(cols+.5,rows+.5)
    total = float(pixels[rows,cols][geo.contains_xy(shape,*coords)].sum())
    if total>1: result['population'] = round(total)
    return result

catalog = {}
lookup = {}
admin = list(records('cities'))
for item in admin:
    identifier,name = item['id'],normalize(item['name'])
    province,county = provinces[item['province_id']],counties[item['county_id']]
    seat = centers[item['county_id']]
    origin = (float(seat['longitude']),float(seat['latitude']))
    nearby = [point for point in towns[key(name)] if point not in lookup and math.dist(origin,point)<1.6]
    candidate = min(nearby,key=lambda point:math.dist(origin,point)) if nearby else None
    if candidate and any(shape.contains(geo.Point(candidate)) and key(region)!=key(province) for region,shape in provinceShapes): candidate = None
    info = None
    if candidate:
        lookup[candidate] = identifier
        info = city_geo(candidate,name,'OSM')
    elif key(seat['center_name'])==key(name):
        info = city_geo(origin,name,'GeoNames')
    catalog[identifier] = dict(id=identifier,name=name,province=province,county=county,geography=info)

rows = []
for line in open('/tmp/districts.ndjson'):
    row=json.loads(line)
    if key(row['name']) in ('مرزمحله','محله') or re.fullmatch(r'(ناحیه|منطقه)\s*\d+',row['name']): continue
    center=tuple(row.pop('center'))
    if center not in lookup:
        label=normalize(row['city'])
        province=next((region for region,shape in provinceShapes if shape.contains(geo.Point(center))),'تعیین نشده')
        identifier='osm-'+str(len(catalog)+1)
        lookup[center]=identifier
        catalog[identifier]=dict(id=identifier,name=label,province=province,county='',geography=city_geo(center,label,'OSM'))
    identifier=lookup[center]
    row['name']=normalize(row['name'])
    row['city']=catalog[identifier]['name']
    row['geography']['cityId']=identifier
    rows.append(row)

rows.sort(key=lambda row:(row['city']!='تهران',row['name']!='نارمک',not row['geography']['outline'],row['city'],row['name']))
for index,row in enumerate(rows,1): row['id']=index
initial=next(row for row in rows if row['city']=='تهران' and row['name']=='ونک' and row['geography']['source']=='OSM')
nearby=[]
for row in rows:
    info=row['geography']
    if row['id']!=initial['id'] and info['outline'] and info['source']=='OSM' and math.dist(info['point'],initial['geography']['point'])<.065:
        nearby.append(dict(id=row['id'],name=row['name'],point=info['point'],outline=info['outline']))
metadata = dict(cities=len(admin),groups=len(lookup.keys() & {tuple(info['geography']['point']) for info in catalog.values() if info['geography']}),cityPoints=sum(bool(item['geography']) for item in catalog.values()),cityShapes=sum(bool(item['geography'] and item['geography']['outline']) for item in catalog.values()),districts=len(rows),shapes=sum(bool(row['geography']['outline']) for row in rows),population=sum(row['geography']['population']!=None for row in rows),mapped=len(set(row['geography']['cityId'] for row in rows)),additional=len(catalog)-len(admin))
print(metadata,Counter(row['geography']['source'] for row in rows))
print('Other geographic groups:',[item['name'] for item in catalog.values() if item['id'].startswith('osm-')])
Path('src/lib/initial.ts').write_text("import type { District, Neighbor } from './indicators'\n\nexport const initial: District = "+as_json(initial)+"\nexport const surroundings: Neighbor[] = "+as_json(nearby)+"\nexport const totals = "+as_json(metadata)+"\n")

directory = Path('netlify/database/migrations')
def export(name,table,values,suffix=''):
    start = 0 if name=='catalog' else 2
    for offset in range(0,len(values),900):
        with (directory/f'202612182053{start+offset//900:02d}_{name}.sql').open('w') as output:
            for index in range(offset,min(offset+900,len(values)),80):
                batch = values[index:min(index+80,offset+900)]
                output.write('INSERT INTO '+table+' VALUES\n'+',\n'.join(batch)+suffix+';\n')

export('catalog','cities (id,name,province,county,geography)',[f"({literal(record['id'])},{literal(record['name'])},{literal(record['province'])},{literal(record['county'])},{geo_sql(record['geography'])})" for record in catalog.values()])
export('areas','districts (id,city,name,geography)',[f"({row['id']},{literal(row['city'])},{literal(row['name'])},{geo_sql(row['geography'])})" for row in rows], ' ON CONFLICT (id) DO UPDATE SET city=excluded.city,name=excluded.name,geography=excluded.geography')
