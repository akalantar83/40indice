from collections import defaultdict
from pathlib import Path
import csv
import json
import pickle
import re
import shapely as geo
from shapely.affinity import scale
from math import radians, cos

folder = Path('netlify/database/migrations')
root = Path('/tmp')
csv.field_size_limit(8_000_000)

def read(label):
    with (root/f'{label}.pickle').open('rb') as source:
        return pickle.load(source)

def key(value):
    return re.sub(r'[\s‌ـً-ٟ]', '', value.translate(str.maketrans('يکكآأۀؤ', 'یککااهو')))

def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':'))

def quote(value):
    return "'"+value.replace("'", "''")+"'"

def rows(pattern):
    for file in sorted(folder.glob(pattern)):
        for line in file.read_text().splitlines():
            if not line.startswith('('):
                continue
            line = line[1:].split(') ON CONFLICT')[0].split(') AS updates')[0].split(') AS patch')[0].removesuffix('),').removesuffix(');').removesuffix(')').removesuffix('::jsonb')
            yield next(csv.reader([line],quotechar="'"))

def shape_for(data):
    if not data['outline']:
        lon, lat = data['point']
        return scale(geo.Point(lon,lat).buffer(1,quad_segs=8),600/(111320*cos(radians(lat))),600/110950)
    holes = data.get('holes') or [[] for ring in data['outline']]
    return geo.union_all([geo.Polygon(ring,interior).buffer(0) for ring,interior in zip(data['outline'],holes)])

catalog = {identifier:dict(name=name,province=province,county=county,info=json.loads(data) if data!='NULL' else {})
           for identifier,name,province,county,data in rows('202612182053*_catalog.sql')}
areas = {int(identifier):dict(city=city,name=name,geography=json.loads(data),id=int(identifier))
         for pattern in ['202612182053*_areas.sql','20261218213520_enrich.sql']
         for identifier,city,name,data in rows(pattern)}
for identifier,data in rows('20261218213500_enrich.sql'):
    catalog[identifier]['info'].update(json.loads(data))
for identifier,data in rows('202612182135[01][0-9]_enrich.sql'):
    if not identifier.isdecimal() or len(identifier)>6:
        continue
    info = areas[int(identifier)]['geography']
    update = json.loads(data)
    info['demographics'] = update['demographics']
    info['places'].extend(update['extra'])

admin = read('admin') if (root/'admin.pickle').exists() else []
towns = read('towns') if (root/'towns.pickle').exists() else []
counties = defaultdict(list)
names = defaultdict(list)
for name,kind,level,ref,shape in admin:
    if kind=='county' and level=='5':
        counties[key(name.removeprefix('شهرستان '))].append(shape)
for name,kind,point in towns:
    names[key(name)].append((kind,point))

if __name__=='__main__':
    print(len(catalog),len(areas))
    for identifier,row in catalog.items():
        if not row['info']:
            print(row['name'],row['county'],len(counties[key(row['county'])]),[kind for kind,point in names[key(row['name'])]])
