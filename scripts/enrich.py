from collections import defaultdict, Counter
from pathlib import Path
import csv
import json
import math
import pickle
import re
import numpy as np
import rasterio
import shapely as geo
from shapely.affinity import scale
from scipy.spatial import cKDTree

directory = Path('netlify/database/migrations')

def values(kind):
    for filename in sorted(directory.glob(f'202612182053*_{kind}.sql')):
        for line in filename.read_text().splitlines():
            if line.startswith('('):
                content = line[1:].split(') ON CONFLICT')[0].removesuffix('),').removesuffix(');')
                yield next(csv.reader([content], quotechar="'"))

def key(text):
    return re.sub(r'[\s‌ـ]+', '', text.replace('ي','ی').replace('ك','ک').replace('آ','ا'))

def dump(data):
    return json.dumps(data, ensure_ascii=False, separators=(',',':'), allow_nan=False)

def quote(value):
    return "'" + value.replace("'", "''") + "'"

def geometry(info):
    if not info['outline']:
        lon, lat = info['point']
        return scale(geo.Point(lon,lat).buffer(1,quad_segs=8),600/(111320*math.cos(math.radians(lat))),600/110950)
    holes = info.get('holes') or [[] for ring in info['outline']]
    return geo.union_all([geo.Polygon(ring,inside).buffer(0) for ring,inside in zip(info['outline'],holes)])

catalog = {identifier:dict(name=name, province=province, county=county, info=json.loads(content) if content!='NULL' else None)
           for identifier,name,province,county,content in values('catalog')}
areas = {int(identifier):dict(city=city, name=name, geography=json.loads(content),id=int(identifier))
         for identifier,city,name,content in values('areas')}
last_id = max(areas)
facilities, estates, counties, settlements = pickle.load(open('/tmp/urban.pickle','rb'))
county_index = defaultdict(list)
place_index = defaultdict(list)
for name,shape in counties:
    if name.startswith('شهرستان '):
        county_index[key(name[8:])].append(shape)
for name,point,kind in settlements:
    place_index[key(name)].append(point)
added_points = []
used = {tuple(city['info']['point']) for city in catalog.values() if city['info']}
for identifier,city in catalog.items():
    if city['info']:
        continue
    shapes = county_index[key(city['county'])]
    if len(shapes)!=1:
        continue
    matches = [point for point in place_index[key(city['name'])] if shapes[0].contains(geo.Point(point)) and point not in used]
    if len(matches)==1:
        city['info'] = dict(point=matches[0], source='OSM', outline=[], metrics={}, area=None, population=None, places=[], matched=True)
        used.add(matches[0])
        added_points.append(identifier)

city_ids = [identifier for identifier,city in catalog.items() if city['info']]
points = np.array([catalog[identifier]['info']['point'] for identifier in city_ids])
tree = cKDTree(points*[91,111])
polygons = {identifier:geometry(city['info']) for identifier,city in catalog.items() if city['info'] and city['info']['outline']}
polygon_ids = list(polygons)
urban_tree = geo.STRtree(list(polygons.values()))
existing = defaultdict(list)
for area in areas.values():
    existing[key(area['name']).removeprefix('محله')].append(geo.Point(area['geography']['point']))
for name,shape,reference in estates:
    center = shape.representative_point()
    normalized = key(name).removeprefix('محله')
    if any(shape.distance(other)<.005 for other in existing[normalized]):
        continue
    within = urban_tree.query(center,predicate='within')
    distance,nearest = tree.query(np.array(center.coords[0])*[91,111])
    if len(within)==1:
        identifier = polygon_ids[within[0]]
    elif distance<4 and not len(within) and city_ids[nearest] not in polygons:
        identifier = city_ids[nearest]
    else:
        continue
    parts = geo.get_parts(shape.simplify(.00001))
    info = dict(cityId=identifier, point=center.coords[0], outline=[list(part.exterior.coords) for part in parts],
                holes=[[list(ring.coords) for ring in part.interiors] for part in parts],
                area=round(shape.area*111.32*110.95*math.cos(math.radians(center.y)),4), source='OSM',
                population=None, metrics={}, places=[], estate=reference, nearestCity=not len(within))
    index = max(areas)+1
    areas[index]=dict(city=catalog[identifier]['name'],name=name,geography=info,id=index)
    existing[normalized].append(center)

shapes = {index:geometry(row['geography']) for index,row in areas.items()}
shapes.update(polygons)
def data_for(index):
    return catalog[index]['info'] if isinstance(index,str) else areas[index]['geography']

print('Additional centers, estates:',len(added_points),len(areas)-last_id,flush=True)
facilities_tree = geo.STRtree(geo.points([item[2:] for item in facilities]))
base_groups = {'education','health','park','culture','transit'}
for index,shape in shapes.items():
    info = data_for(index)
    info['demographics'] = {}
    if isinstance(index,str):
        continue
    for position in sorted(facilities_tree.query(shape,predicate='contains')):
        category,name,longitude,latitude = facilities[position]
        if index>last_id or category not in base_groups:
            info['places'].append([category,name,round(longitude,6),round(latitude,6)])

def raster_path(field):
    return f'/tmp/irn_{field}_CN_100m_R2025A_v1.tif'

with rasterio.open(raster_path('pop_2025')) as dataset:
    transform = dataset.transform
    masks = {}
    for index,shape in shapes.items():
        if shape.is_empty:
            continue
        window = rasterio.windows.from_bounds(*shape.bounds,transform=transform)
        window = rasterio.windows.Window(int(window.col_off),int(window.row_off),int(window.width)+2,int(window.height)+2)
        columns = np.arange(window.width)+window.col_off+.5
        rows = np.arange(window.height)+window.row_off+.5
        geo.prepare(shape)
        mask = geo.contains_xy(shape,transform.c+columns*transform.a,transform.f+rows[:,None]*transform.e)
        masks[index] = window,mask

groups = dict(year2015=['pop_2015'],year2020=['pop_2020'],year2025=['pop_2025'],women=['T_F_2025'],men=['T_M_2025'],
              under15=[f't_{age}_2025' for age in ['00','01','05','10']],senior=[f't_{age}_2025' for age in range(65,91,5)])
for label,fields in groups.items():
    sums = defaultdict(list)
    for field in fields:
        with rasterio.open(raster_path(field)) as dataset:
            if dataset.transform!=transform:
                raise ValueError('Raster grid mismatch')
            for index,(window,mask) in sorted(masks.items(),key=lambda item:item[1][0].row_off):
                cells = dataset.read(1,window=window,boundless=False)
                selected = cells[mask & (cells>0)]
                if selected.size:
                    sums[index].append(float(selected.sum(dtype=np.float64)))
    for index,parts in sums.items():
        if len(parts)!=len(fields):
            continue
        info = data_for(index)
        if label=='year2025':
            if isinstance(index,int) and index>last_id and sum(parts)>1:
                info['population']=round(sum(parts))
                cultural = sum(place[0]=='culture' for place in info['places'])
                if cultural:
                    info['metrics']['C1']=[cultural,round(sum(parts),3)]
        elif sum(parts)>=.5:
            info['demographics'][label]=round(sum(parts))
    print(label, len(sums),flush=True)

def patch(index):
    info = data_for(index)
    if isinstance(index,str):
        return info if index in added_points else {'demographics':info['demographics']}
    return dict(demographics=info['demographics'],extra=[place for place in info['places'] if place[0] not in base_groups])

def migration(number,sql):
    (directory/f'202612182135{number:02d}_enrich.sql').write_text(sql)

city_values = ',\n'.join(f'({quote(index)},{quote(dump(patch(index)))}::jsonb)' for index in added_points+polygon_ids)
migration(0,"UPDATE cities AS target SET geography = coalesce(target.geography, '{}'::jsonb) || updates.payload FROM (VALUES\n"+city_values+") AS updates(id,payload) WHERE target.id=updates.id;\n")
for offset in range(1,last_id+1,750):
    rows = ',\n'.join(f'({index},{quote(dump(patch(index)))}::jsonb)' for index in range(offset,min(offset+750,last_id+1)))
    migration(1+offset//750,"UPDATE districts AS target SET geography=target.geography || jsonb_build_object('demographics',updates.payload->'demographics','places',(target.geography->'places') || (updates.payload->'extra')) FROM (VALUES\n"+rows+") AS updates(id,payload) WHERE target.id=updates.id;\n")
rows = ',\n'.join(f"({index},{quote(row['city'])},{quote(row['name'])},{quote(dump(row['geography']))}::jsonb)" for index,row in areas.items() if index>last_id)
migration(20,"INSERT INTO districts (id,city,name,geography) VALUES\n"+rows+";\nCREATE INDEX district_city_identifier ON districts ((geography->>'cityId'));\n")
initial_path = Path('src/lib/initial.ts')
content = initial_path.read_text().splitlines()
initial = areas[json.loads(content[2].split(' = ',1)[1])['id']]
content[2] = 'export const initial: District = '+dump(initial)
counts = Counter(row['geography']['cityId'] for row in areas.values())
totals = dict(cities=sum(not identifier.startswith('osm-') for identifier in catalog),cityPoints=len(city_ids),cityShapes=len(polygons),
              districts=len(areas),shapes=sum(bool(row['geography']['outline']) for row in areas.values()),estates=len(areas)-last_id,
              population=sum(row['geography']['population'] is not None for row in areas.values()),mapped=len(counts),
              adminMapped=sum(not identifier.startswith('osm-') for identifier in counts),additional=sum(identifier.startswith('osm-') for identifier in catalog),
              fullStats=sum(len(row['geography']['demographics'])==6 for row in areas.values()),
              extraServices=sum(sum(place[0] not in base_groups for place in row['geography']['places']) for row in areas.values()))
content[-1]='export const totals = '+dump(totals)
initial_path.write_text('\n'.join(content)+'\n')
print(totals,initial['geography']['demographics'])
