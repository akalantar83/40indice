from pathlib import Path
import pickle
import osmium
import shapely as geo

root = Path('/tmp')
factory = osmium.geom.WKBFactory()
keys = osmium.filter.KeyFilter('building', 'landuse', 'place', 'boundary', 'amenity', 'highway', 'tourism', 'shop', 'natural', 'historic', 'office', 'leisure')
stream = osmium.FileProcessor(str(root/'iran.pbf')).with_locations().with_areas().with_filter(keys)
facilities, estates, administrative, land, buildings, towns = [], [], [], [], [], []
for item in stream:
    if item.is_relation() or item.is_way():
        continue
    tags = item.tags
    name = (tags.get('name:fa') or tags.get('name') or '').strip()
    place = tags.get('place')
    use = tags.get('landuse')
    building = tags.get('building') not in (None, 'no', 'roof', 'construction', 'ruins')
    boundary = tags.get('boundary') == 'administrative'
    service = None
    if tags.get('amenity') in ('drinking_water', 'water_point'):
        service = 'water'
    elif tags.get('amenity') in ('toilets', 'public_bath', 'shower'):
        service = 'hygiene'
    elif tags.get('amenity') in ('recycling', 'waste_disposal', 'waste_transfer_station'):
        service = 'recycling'
    elif tags.get('highway') in ('crossing', 'traffic_signals'):
        service = 'crossing'
    elif tags.get('tourism') in ('hotel', 'hostel', 'guest_house', 'motel', 'apartment'):
        service = 'lodging'
    elif tags.get('historic') or tags.get('tourism') in ('attraction', 'viewpoint', 'artwork'):
        service = 'heritage'
    elif tags.get('amenity') in ('dentist', 'veterinary') or tags.get('shop') in ('optician', 'medical_supply'):
        service = 'specialist'
    elif tags.get('amenity') in ('bicycle_rental', 'bicycle_repair_station') or tags.get('shop') == 'bicycle':
        service = 'cycling'
    if tags.get('access') in ('private','no'):
        service = None
    if item.is_node():
        point = item.location.lon, item.location.lat
        if name and place in ('city', 'town', 'village', 'hamlet', 'suburb', 'neighbourhood', 'quarter'):
            towns.append((name, place, point))
    else:
        if not (service or building or use or (name and (place or boundary))):
            continue
        try:
            shape = geo.from_wkb(factory.create_multipolygon(item))
            if shape.is_empty:
                continue
            if not shape.is_valid:
                shape = shape.buffer(0)
            if shape.is_empty:
                continue
            point = shape.representative_point().coords[0]
        except (ValueError, RuntimeError, geo.errors.GEOSException):
            continue
        reference = ('way/' if item.from_way() else 'relation/')+str(item.orig_id())
        if building:
            buildings.append((*point, shape.area, tags.get('building:levels')))
        if name and (boundary or place):
            administrative.append((name, place, tags.get('admin_level'), reference, shape))
        if use in ('residential','industrial','commercial','retail','construction','farmland','orchard'):
            land.append((use, shape))
            if use == 'residential' and name:
                estates.append((name, reference, shape, place))
    if service:
        facilities.append((service, name, *point))

for label, values in [('services', facilities), ('estates', estates), ('admin', administrative), ('land', land), ('buildings', buildings), ('towns', towns)]:
    print(label, len(values), flush=True)
    with (root / f'{label}.pickle').open('wb') as output:
        pickle.dump(values, output)
