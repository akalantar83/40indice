from collections import defaultdict, Counter
from math import cos, radians
import json
import pickle
import re
import numpy as np
import shapely as geo
from scipy.spatial import cKDTree
from snapshot import areas, catalog, key, read, root, rows, shape_for

for identifier, data in rows('2026121822000*_spatial.sql'):
    catalog[identifier]['info'].update(json.loads(data))
for previous, identifier in rows('20261218220010_spatial.sql'):
    for area in areas.values():
        if area['geography']['cityId'] == previous:
            area['geography']['cityId'] = identifier
            area['city'] = catalog[identifier]['name']
    del catalog[previous]
for pattern in ('2026121822001[1-9]*sql', '2026121822002*sql'):
    for identifier, data in rows(pattern):
        patch = json.loads(data)
        info = areas[int(identifier)]['geography']
        info['places'].extend(patch['extra'])
        info['urban'] = patch.get('urban')
for identifier, city, name, data in rows('2026121822004*_spatial.sql'):
    areas[int(identifier)] = dict(id=int(identifier), city=city, name=name, geography=json.loads(data))
last = max(areas)
print('Imported areas and city groups:', len(areas), len(catalog), flush=True)

segments, kinds, facilities, estates, villages = read('streets')
villages = geo.STRtree(geo.points(villages))
city_shapes = {identifier: shape_for(city['info']) for identifier, city in catalog.items() if city['info'].get('outline')}
city_keys = list(city_shapes)
city_tree = geo.STRtree(list(city_shapes.values()))
known = defaultdict(list)
references = set()
for area in areas.values():
    info = area['geography']
    references.add(info.get('estate'))
    known[key(area['name']).removeprefix('محله')].append(geo.Point(info['point']))
for name, reference, shape in estates:
    if reference in references or not .000001 < shape.area < .0015:
        continue
    label = key(name).removeprefix('محله')
    if re.search('استانداری$|^استانداری|edited|خوابگاه|آزمایشگاه|^پایگاه|^شهرداری|^محل |^کوچه|^قبرستان|^بازار|^گذر|^بوستان |^اداره|^انبار|^مرکز|^آب منطقه|^سالاد|^مجموعه اداری|^ارتش|^مخابرات|^تامین اجتماعی|^سپاه|^صدا و سیما|^دانش|^مجموعه علم|^پلتفرم|^خیابان|^ترمینال|^شهربازی|^پارک |^ردیف|^یونیت|^فراساحل',name):
        continue
    if not re.search('[آ-ی]{2}', label) or re.match(r'^(روستا|دهستان|بخش|شهرستان|محدوده|ناحیه|منطقه|حریم|بافت|اراضی|پادگان|مزرعه|باغ|دانشگاه|کارخانه|زون|بیمارستان|مرز|زمین|هتل|صنعتی)', label):
        continue
    center = shape.representative_point()
    within = city_tree.query(center, predicate='within')
    if len(within) != 1 or len(villages.query(shape, predicate='contains')):
        continue
    identifier = city_keys[within[0]]
    city = catalog[identifier]
    if key(city['name']) == label or shape.covers(geo.Point(city['info']['point'])) or any(shape.distance(point)<.005 for point in known[label]):
        continue
    if shape.intersection(city_shapes[identifier]).area < shape.area*.95:
        continue
    parts = geo.get_parts(shape.simplify(.00001))
    info = dict(cityId=identifier, point=center.coords[0], estate=reference, source='OSM', places=[], metrics={},
                area=round(shape.area*111.32*110.95*cos(radians(center.y)),5), population=None,
                outline=[list(part.exterior.coords) for part in parts],
                holes=[[list(ring.coords) for ring in part.interiors] for part in parts])
    index = max(areas)+1
    areas[index] = dict(id=index, city=city['name'], name=name, geography=info)
    known[label].append(center)

def normalized(value):
    return key(value).removeprefix('محله').translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹','0123456789'))

amenities, _, counties, _ = read('urban')
county_shapes = defaultdict(list)
for name, shape in counties:
    if name.startswith('شهرستان '):
        county_shapes[key(name[8:])].append(shape)
pending = {key(city['name'].split('(')[0]):identifier for identifier,city in catalog.items() if not city['info']}
places, candidates = [], defaultdict(dict)
with (root/'IR.txt').open() as source:
    for line in source:
        fields = line.rstrip().split('\t')
        if fields[6] != 'P':
            continue
        aliases = [name.strip().replace('ك','ک').replace('ي','ی') for name in fields[3].split(',') if re.match('^[آ-ی]',name)]
        if not aliases:
            continue
        center = geo.Point(float(fields[5]),float(fields[4]))
        if fields[7] == 'PPLX':
            places.append((aliases,center,fields[0],fields[16]))
        elif fields[7] in ('PPL','PPLA','PPLA2','PPLA3') and int(fields[14]) > 0:
            for label in set(map(key,aliases)) & pending.keys():
                identifier = pending[label]
                limits = county_shapes[key(catalog[identifier]['county'])]
                if len(limits)==1 and limits[0].contains(center):
                    candidates[identifier][fields[0]] = center.coords[0]
for identifier, matches in candidates.items():
    if len(matches)==1:
        reference, point = next(iter(matches.items()))
        catalog[identifier]['info'] = dict(point=point, geoname=reference, source='GeoNames', outline=[], area=None, population=None, places=[],metrics={})
        print('New city location:',catalog[identifier]['name'],reference,flush=True)
centers = {identifier:city['info']['point'] for identifier,city in catalog.items() if city['info']}
center_keys = list(centers)
center_tree = cKDTree(np.array(list(centers.values()))*[91,111])
registered = {(area['geography']['cityId'],normalized(area['name'])) for area in areas.values()}
for aliases,center,reference,elevation in places:
    within = city_tree.query(center,predicate='within')
    distance, nearest = center_tree.query(np.array(center.coords[0])*[91,111],k=2)
    if len(within)==1:
        identifier = city_keys[within[0]]
    elif len(within)==0 and distance[0]<2.5 and distance[1]>1.5*distance[0] and center_keys[nearest[0]] not in city_shapes:
        identifier = center_keys[nearest[0]]
    else:
        continue
    labels = set(map(normalized,aliases))
    if any((identifier,label) in registered or label==normalized(catalog[identifier]['name']) or len(label)<2 for label in labels):
        continue
    if any(center.distance(point)<.015 for label in labels for point in known[label]):
        continue
    info = dict(cityId=identifier,point=center.coords[0],geoname=reference,source='GeoNames',nearestCity=not len(within),
                outline=[],area=1.131,population=None,places=[],metrics={})
    if elevation and -100< int(elevation) < 6000:
        info['elevation'] = int(elevation)
    index = max(areas)+1
    areas[index] = dict(id=index,city=catalog[identifier]['name'],name=aliases[0],geography=info)
    registered.update((identifier,label) for label in labels)
    known[normalized(aliases[0])].append(center)

directory = json.loads((root/'places').read_text())
parents = {item['id']:item for item in directory if item['type'] in ('1','2')}
lookup = defaultdict(list)
for identifier, city in catalog.items():
    if not identifier.startswith('osm-'):
        lookup[normalized(city['province']),normalized(city['name'])].append(identifier)
registered = {(area['geography']['cityId'],normalized(area['name'])) for area in areas.values()}
matches = Counter()
for item in directory:
    if item['type'] != '4' or item['parent'] not in parents:
        continue
    city = parents[item['parent']]
    province = parents[city['parent']]['name']
    candidates = lookup[normalized(province),normalized(city['name'].removesuffix('-فارس'))]
    if len(candidates) != 1 or not catalog[candidates[0]]['info']:
        continue
    identifier = candidates[0]
    label = normalized(item['name'])
    if (identifier,label) not in registered and label:
        catalog[identifier]['info'].setdefault('namesOnly',[]).append([str(item['id']),item['name']])
        registered.add((identifier,label))
        matches[city['name']] += 1
print('Added areas and directory names:',len(areas)-last,sum(matches.values()),len(matches), flush=True)

shapes = {index:shape_for(area['geography']) for index,area in areas.items()}
shapes.update(city_shapes)
ids = list(shapes)
tree = geo.STRtree(list(shapes.values()))
points = geo.STRtree(geo.points([item[2:] for item in facilities]))
amenity_tree = geo.STRtree(geo.points([item[2:] for item in amenities]))
added = {}
for index, area in areas.items():
    added[index] = [facilities[position] for position in sorted(points.query(shapes[index],predicate='contains'))]
    if index>last:
        for position in sorted(amenity_tree.query(shapes[index],predicate='contains')):
            kind, name, longitude, latitude = amenities[position]
            added[index].append([kind,name,round(longitude,6),round(latitude,6)])
    area['geography']['places'].extend(added[index])
with (root/'atlas.pickle').open('wb') as output:
    pickle.dump((catalog,areas,last,added,shapes),output)

groups = sorted(set(kinds))
codes = np.array([groups.index(kind) for kind in kinds],dtype='int32')
lengths = np.zeros((len(ids),len(groups)))
for start in range(0,len(segments),40000):
    lines = geo.from_wkb(segments[start:start+40000])
    road, region = tree.query(lines,predicate='intersects')
    clipped = geo.intersection(lines[road],tree.geometries[region])
    parts, source = geo.get_parts(clipped,return_index=True)
    coordinates, owners = geo.get_coordinates(parts, return_index=True)
    delta = np.diff(coordinates,axis=0)
    valid = np.diff(owners) == 0
    distances = np.hypot(delta[:,0]*111320*np.cos(np.radians(coordinates[:-1,1])),delta[:,1]*110950)
    per_line = np.bincount(source[owners[:-1][valid]],weights=distances[valid],minlength=len(road))
    np.add.at(lengths,(region,codes[start+road]),per_line)
network = {identifier:{group:round(float(length)) for group,length in zip(groups,values) if length>=.5} for identifier,values in zip(ids,lengths)}
with (root/'network.pickle').open('wb') as output:
    pickle.dump(network,output)
print('Areas with road segments:',sum(bool(row) for row in network.values()))
