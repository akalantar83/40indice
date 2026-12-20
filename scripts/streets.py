from pathlib import Path
import pickle
import osmium
import shapely as geo

root = Path('/tmp')
factory = osmium.geom.WKBFactory()
stream = osmium.FileProcessor(str(root/'iran.pbf')).with_locations().with_areas()
filters = osmium.filter.KeyFilter('highway', 'landuse', 'place', 'amenity', 'shop', 'office', 'railway', 'natural', 'leisure')
roads = {
    'arterial': 'motorway motorway_link trunk trunk_link primary primary_link secondary secondary_link tertiary tertiary_link',
    'local': 'residential living_street unclassified road',
    'pedestrian': 'steps pedestrian footway', 'bike': 'cycleway',
}
classes = {tag: group for group, tags in roads.items() for tag in tags.split()}
services = {
    'repair': 'car_repair car_parts tyres motorcycle_repair car_wash',
    'parcel': 'parcel_locker post_box courier',
    'social': 'social_facility nursing_home social_centre shelter',
    'personal': 'hairdresser beauty laundry dry_cleaning tailor',
    'books': 'books stationery copyshop',
    'electronics': 'electronics computer mobile_phone',
    'retail': 'clothes shoes fabric bag department_store',
    'taxi': 'taxi car_rental car_sharing',
}
service_tags = {tag: group for group, tags in services.items() for tag in tags.split()}
points, estates, villages = [], [], []
segments, kinds = [], []
for item in stream.with_filter(filters):
    tags = item.tags
    if item.is_way():
        kind = classes.get(tags.get('highway'))
        if not kind or tags.get('area') == 'yes' or tags.get('access') in ('private', 'no'):
            continue
        if len(item.nodes) > 1 and all(node.location.valid() for node in item.nodes):
            segments.append(factory.create_linestring(item))
            kinds.append(kind)
        continue
    if item.is_relation():
        continue
    name = (tags.get('name:fa') or tags.get('name') or '').strip()
    category = service_tags.get(tags.get('amenity')) or service_tags.get(tags.get('shop')) or service_tags.get(tags.get('office'))
    if tags.get('access') in ('private','no'):
        category = None
    if item.is_node():
        point = item.location.lon, item.location.lat
        if tags.get('place') in ('village', 'hamlet'):
            villages.append(point)
    else:
        named = name and tags.get('landuse') == 'residential' and not tags.get('place')
        if not (named or category):
            continue
        try:
            polygon = geo.from_wkb(factory.create_multipolygon(item))
            if not polygon.is_valid:
                polygon = polygon.buffer(0)
            if polygon.is_empty:
                continue
            point = polygon.representative_point().coords[0]
        except (ValueError, RuntimeError, geo.errors.GEOSException):
            continue
        if named:
            reference = ('way/' if item.from_way() else 'relation/') + str(item.orig_id())
            estates.append((name, reference, polygon))
    if category:
        points.append([category, name, *map(lambda value: round(value, 6), point)])
with (root/'streets.pickle').open('wb') as output:
    pickle.dump((segments, kinds, points, estates, villages), output)
print('Roads, facilities, residential polygons:', len(kinds), len(points), len(estates))
