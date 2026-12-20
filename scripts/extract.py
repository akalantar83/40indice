from array import array
import osmium
import shapely
import pickle
import numpy as np

roads = array('d')
places, boundaries, green, services, preview = [], [], [], [], []
facilities = []
factory = osmium.geom.WKBFactory()
locations = {'neighbourhood', 'suburb', 'quarter', 'city', 'town', 'city_block', 'borough'}
walking = set('primary secondary tertiary primary_link secondary_link tertiary_link unclassified residential living_street pedestrian service track footway steps path'.split())
filters = osmium.filter.KeyFilter('highway', 'place', 'landuse', 'amenity', 'leisure', 'boundary', 'natural', 'tourism', 'railway', 'public_transport', 'historic')
stream = osmium.FileProcessor('/tmp/iran.pbf').with_locations().with_areas().with_filter(filters)
for item in stream:
    tags = item.tags
    place = tags.get('place', '')
    name = tags.get('name:fa') or tags.get('name', '')
    highway = tags.get('highway', '')
    if item.is_relation():
        continue
    if item.is_way():
        if not highway or len(item.nodes) < 2:
            continue
        if not item.nodes[0].location.valid():
            continue
        if 51.29 < item.nodes[0].lon < 51.52 and 35.67 < item.nodes[0].lat < 35.85:
            preview.append((highway, name, [(node.lon, node.lat) for node in item.nodes if node.location.valid()]))
        if highway not in walking or tags.get('access') in ('private', 'no') or tags.get('foot') == 'no' or tags.get('area') == 'yes':
            continue
        previous = None
        for node in item.nodes:
            if node.location.valid():
                point = (node.ref, node.lon, node.lat)
                if previous:
                    roads.extend(previous + point)
                previous = point
        continue
    leisure = tags.get('leisure')
    is_green = leisure in ('park', 'garden') or tags.get('natural') in ('wood', 'grassland', 'scrub') or tags.get('landuse') in ('forest', 'grass', 'recreation_ground', 'meadow', 'village_green')
    service = None
    if tags.get('access') not in ('no', 'private'):
        if tags.get('amenity') in ('school', 'college', 'library', 'university'):
            service = 'education'
        if tags.get('amenity') in ('clinic', 'doctors', 'hospital', 'pharmacy', 'health_post'):
            service = 'health'
        if highway == 'bus_stop' or tags.get('railway') in ('subway_entrance', 'tram_stop', 'station') or tags.get('public_transport') == 'platform':
            service = 'transit'
        if leisure in ('park', 'garden'):
            service = 'park'
    if item.is_node():
        coords = item.location.lon, item.location.lat
        if name and place in locations:
            places.append((name, place, coords))
    else:
        boundary = name and (place in locations or tags.get('boundary') == 'administrative')
        if not (boundary or service or is_green or tags.get('amenity') in ('arts_centre','theatre','cinema') or tags.get('tourism') in ('museum','gallery')):
            continue
        try:
            shape = shapely.from_wkb(factory.create_multipolygon(item))
        except (RuntimeError, ValueError):
            continue
        if not shape.is_valid:
            shape = shape.buffer(0)
        if shape.is_empty:
            continue
        coords = shape.representative_point().coords[0]
        if boundary:
            boundaries.append((name, place, tags.get('admin_level'), shape))
        if is_green:
            green.append(shape)
    if service:
        services.append((service, coords))
        facilities.append((service, name, coords))
    if tags.get('amenity') in ('arts_centre', 'theatre', 'cinema', 'library') or tags.get('tourism') in ('museum', 'gallery'):
        services.append(('culture', coords))
        facilities.append(('culture', name, coords))
with open('/tmp/facilities','wb') as output:
    pickle.dump(facilities,output)
np.save('/tmp/edges.npy', np.frombuffer(roads, dtype=np.float64).reshape(-1,6))
with open('/tmp/objects', 'wb') as output:
    pickle.dump((places, boundaries, green, services, preview), output)
print(len(roads)//6, len(places), len(boundaries), len(green), len(services))
