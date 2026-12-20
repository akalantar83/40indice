from collections import defaultdict
import json
import pickle
import re
from shapely.geometry import shape as geometry

import numpy as np
import rasterio
import shapely as geo
from shapely.affinity import scale
from scipy.sparse import csr_matrix, coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

places, boundaries, parks, services, _ = pickle.load(open('/tmp/objects', 'rb'))
roads = np.load('/tmp/edges.npy', mmap_mode='r')
raster = rasterio.open('/tmp/iran25.tif')

def key(name):
    return re.sub(r'[\s‌ـ]+', '', name.replace('ي', 'ی').replace('ك', 'ک').replace('آ', 'ا'))

def units(lat):
    return np.array([111320 * np.cos(np.deg2rad(lat)), 110950])

towns = [(name, point) for name, kind, point in places if kind in ('city', 'town')]
centers = cKDTree([point for _, point in towns])
city_limits = [(name, shape) for name, kind, level, shape in boundaries if kind in ('city', 'town') or (level=='7' and kind=='')]
city_tree = geo.STRtree([shape for _, shape in city_limits])
zones = defaultdict(list)
known = defaultdict(list)
regions = {}

def register(name, shape, approximate, source='OSM', expected=None, region=None):
    point = shape.representative_point()
    if not re.search('[آ-ی]', name) or shape.area > .014 or shape.area < .0000006:
        return
    location = point.coords[0]
    nearby = centers.query(location, k=12)[1]
    matches = city_tree.query(point, predicate='within')
    city_id = nearby[0]
    for candidate in nearby:
        if expected and key(towns[candidate][0]) == key(expected) and np.linalg.norm((np.array(towns[candidate][1])-location)*units(point.y)) < 24000:
            city_id = candidate
            break
        if any(key(towns[candidate][0]) == key(city_limits[index][0]) for index in matches):
            city_id = candidate
            break
    city, center = towns[city_id]
    if not re.search('[آ-ی]', city) or np.linalg.norm((np.array(center)-location)*units(point.y)) > 35000:
        return
    reference = (city_id, key(name))
    if region and city == 'تهران':
        regions[reference] = region
    if any(other.distance(point) < .0018 or other.centroid.distance(point)<.006 or (source=='IGD' and other.intersects(shape)) for other in known[reference]):
        return
    known[reference].append(shape)
    zones[city_id].append((name, shape, approximate, source))

for name, kind, level, shape in boundaries:
    if kind in {'neighbourhood', 'suburb', 'quarter', 'city_block'} or (not kind and level == '11'):
        register(name, shape, False)
database = open('/tmp/far.sql').read()
parents = dict(re.findall(r"^\((\d+), \d+, '([^']+)', [\d.]+, [\d.]+\)[,;]", database, re.M))
for identifier, parent, name, content in re.findall(r"^\((\d+), \d+, (\d+), '(.*?)', '.*?', '(.*?)'\)[,;]",database,re.M):
    shapes = [geometry(feature['geometry']).buffer(0) for feature in json.loads(content.replace('\\"','"'))]
    shape = geo.union_all(shapes)
    if not shape.is_empty and 44 < shape.centroid.x < 64 and 25 < shape.centroid.y < 40:
        expected = parents.get(parent,'')
        region = re.search(r'منطقه (\d+) تهران', expected)
        register(name.strip(),shape,False,'IGD','تهران' if region else expected,int(region[1]) if region else None)
for name, kind, point in places:
    if kind in ('neighbourhood', 'suburb', 'quarter', 'city_block'):
        radius = 600 / units(point[1])
        register(name, scale(geo.Point(point).buffer(1, quad_segs=8), *radius), True)
print('City groups',len(zones),'Areas',sum(map(len,zones.values())),flush=True)

destinations = np.array([point for _,point in services])
types = np.array([kind for kind,_ in services])
park_tree = geo.STRtree(parks)
facilities = pickle.load(open('/tmp/facilities','rb'))
facility_tree = geo.STRtree(geo.points([point for kind,name,point in facilities]))
road_tree = cKDTree((roads[:,1:3]+roads[:,4:6])/2)

def population(shape):
    window = rasterio.windows.from_bounds(*shape.bounds, transform=raster.transform)
    window = rasterio.windows.Window(int(window.col_off), int(window.row_off), int(window.width)+2, int(window.height)+2)
    pixels = raster.read(1, window=window)
    rows, cols = np.nonzero(pixels>0)
    coords = np.column_stack(raster.window_transform(window) * (cols+.5, rows+.5))
    keep = geo.contains_xy(shape, *coords.T)
    return coords[keep], pixels[rows[keep],cols[keep]].astype(float)

def compact(value):
    return round(float(value), 3)

def process(city_id):
    city, center = towns[city_id]
    areas = zones[city_id]
    factor = units(center[1])
    radius = max(np.linalg.norm((point-center)*factor) for _,shape,_,_ in areas for point in np.array(shape.bounds).reshape(2,2)) + 4700
    edges = roads[road_tree.query_ball_point(center, radius / factor.min())]
    if len(edges)<5:
        return
    ids, first, links = np.unique(edges[:,::3].T.ravel(), return_index=True, return_inverse=True)
    links = links.reshape(2,-1)
    coordinates = np.concatenate([edges[:,1:3],edges[:,4:6]])[first]
    lengths = np.linalg.norm((edges[:,4:6]-edges[:,1:3])*factor,axis=1)
    graph = coo_matrix((lengths,(links[0],links[1])),shape=(len(ids),len(ids))).tocsr()
    graph = graph.maximum(graph.T)
    nodes = cKDTree(coordinates * factor)
    midpoints = (edges[:,1:3]+edges[:,4:6])/2
    mids = cKDTree(midpoints * factor)
    near = np.linalg.norm((destinations-center)*factor,axis=1) < radius
    distances = {}
    for category in ('education','health','transit','park','center'):
        points = destinations[near & (types == category)] if category != 'center' else np.array([center])
        if not len(points):
            continue
        offsets, endpoints = nodes.query(points*factor)
        valid = offsets < 250
        if not valid.any():
            continue
        extra = np.full(len(ids), np.inf)
        np.minimum.at(extra,endpoints[valid],offsets[valid])
        end = np.where(extra < np.inf)[0]
        extended = csr_matrix((np.r_[graph.data,extra[end]], np.r_[graph.indices,end.astype(np.int32)], np.r_[graph.indptr, np.int32(graph.nnz+len(end))]),shape=(len(ids)+1,len(ids)+1))
        distances[category] = dijkstra(extended,indices=len(ids),limit=80000 if category=='center' else 8000)[:-1]
    for name,shape,approx,source in areas:
        geo.prepare(shape)
        position = shape.centroid
        area = shape.area * factor.prod()
        pixels, weights = population(shape)
        total = weights.sum()
        metrics = {}
        if total > 1:
            offset, nearest = nodes.query(pixels*factor)
            for category, path in distances.items():
                distance = path[nearest]+offset
                valid = (offset < 250) & np.isfinite(distance)
                if weights[valid].sum() < .90 * total:
                    continue
                if category in ('education','center'):
                    order = np.argsort(distance[valid])
                    med = np.searchsorted(np.cumsum(weights[valid][order]),weights[valid].sum()/2)
                    metrics['R3' if category=='education' else 'R1'] = [compact(distance[valid][order[med]]),80]
                else:
                    code, threshold = {'health':('P4',800),'transit':('P5',500),'park':('N1',800)}[category]
                    metrics[code] = [compact(weights[valid & (distance<=threshold)].sum()),compact(total)]
            cultural = destinations[near & (types=='culture')]
            count = geo.contains_xy(shape,*cultural.T).sum()
            if count:
                metrics['C1'] = [int(count),compact(total)]
        nearby = park_tree.query(shape, predicate='intersects')
        if len(nearby):
            green = geo.union_all(geo.intersection(park_tree.geometries[nearby],shape)).area * factor.prod()
            if green > 1:
                metrics['N2'] = [compact(green),compact(area)]
        bounds = np.asarray(shape.bounds).reshape(2,2)
        candidates = np.array(mids.query_ball_point(bounds.mean(axis=0)*factor, np.linalg.norm((bounds[1]-bounds[0])*factor)/2),dtype=int)
        local = candidates[geo.contains_xy(shape,*midpoints[candidates].T)]
        if len(local) >= 10:
            parts = np.unique(links[:,local],return_inverse=True)[1].reshape(2,-1)
            network = coo_matrix((lengths[local],tuple(parts)), shape=(parts.max()+1,)*2).tocsr()
            labels = connected_components(network,directed=False)[1]
            longest = np.bincount(labels[parts[0]],weights=lengths[local]).max()
            metrics['P2'] = [compact(longest),compact(lengths[local].sum())]
        outline, holes = [], []
        if not approx:
            for part in geo.get_parts(shape.simplify(.000025)):
                outline.append([[round(lon,6),round(lat,6)] for lon,lat in part.exterior.coords])
                holes.append([[[round(lon,6),round(lat,6)] for lon,lat in ring.coords] for ring in part.interiors])
        if not shape.contains(position):
            position = shape.representative_point()
        facilities_inside = [facilities[index] for index in facility_tree.query(shape, predicate='contains')]
        points = [[kind, title,round(pair[0],6),round(pair[1],6)] for kind,title,pair in facilities_inside]
        info = {'point':[round(position.x,6),round(position.y,6)],'outline':outline,'area':compact(area/1000000),'population':round(total) if total>1 else None,'metrics':metrics,'source':source,'places':points}
        if any(holes): info['holes'] = holes
        if (city_id,key(name)) in regions: info['region'] = regions[city_id,key(name)]
        yield {'city':city,'center':center,'name':name,'geography':info}

with open('/tmp/districts.ndjson','w') as output:
    for index, city_id in enumerate(sorted(zones, key=lambda item:len(zones[item]), reverse=True)):
        for record in process(city_id):
            output.write(json.dumps(record,ensure_ascii=False,separators=(',',':'))+'\n')
            if record['city']=='تهران' and record['name']=='نارمک':
                print(record,flush=True)
        output.flush()
        if index%100==0:
            print(index,towns[city_id][0],flush=True)
