import pickle
import re
import osmium
import shapely as geo

categories = {
    'education': 'school college library university',
    'health': 'clinic doctors hospital pharmacy health_post',
    'culture': 'arts_centre theatre cinema',
    'finance': 'bank atm bureau_de_change',
    'safety': 'police fire_station',
    'childcare': 'kindergarten childcare',
    'worship': 'place_of_worship',
    'civic': 'post_office townhall community_centre courthouse',
    'food': 'restaurant cafe fast_food food_court',
    'parking': 'parking parking_entrance bicycle_parking',
    'fuel': 'fuel charging_station',
}
amenities = {tag: category for category, tags in categories.items() for tag in tags.split()}
facilities, residential, counties, settlements = [], [], [], []
factory = osmium.geom.WKBFactory()
keys = osmium.filter.KeyFilter('place', 'landuse', 'amenity', 'shop', 'leisure', 'boundary', 'tourism', 'railway', 'public_transport', 'highway')
stream = osmium.FileProcessor('/tmp/iran.pbf').with_locations().with_areas().with_filter(keys)
for item in stream:
    if item.is_relation() or item.is_way():
        continue
    tags = item.tags
    name = (tags.get('name:fa') or tags.get('name') or '').strip()
    kind = tags.get('place')
    if item.is_node() and kind in ('city', 'town', 'village') and name:
        settlements.append((name, (item.location.lon, item.location.lat), kind))
    is_county = name and tags.get('boundary') == 'administrative' and tags.get('admin_level') in ('5','6')
    is_estate = not kind and tags.get('landuse') == 'residential' and re.match(r'^(شهرک|محله|کوی|برزن|فاز)[ ‌]+[آ-ی۰-۹0-9]', name)
    category = amenities.get(tags.get('amenity'))
    if tags.get('shop') in ('bakery','supermarket','convenience','greengrocer','butcher','dairy','mall'):
        category = 'market'
    if tags.get('leisure') in ('playground','sports_centre','fitness_centre','pitch','swimming_pool','stadium'):
        category = 'sport'
    if tags.get('leisure') in ('park', 'garden'):
        category = 'park'
    if tags.get('tourism') in ('museum','gallery'):
        category = 'culture'
    if tags.get('highway') == 'bus_stop' or tags.get('railway') in ('station','subway_entrance','tram_stop') or tags.get('public_transport') == 'platform':
        category = 'transit'
    if tags.get('access') in ('private','no'):
        category = None
    if not (category or is_county or is_estate):
        continue
    if item.is_node():
        point = item.location.lon, item.location.lat
    else:
        try:
            shape = geo.from_wkb(factory.create_multipolygon(item))
            if not shape.is_valid:
                shape = shape.buffer(0)
            if shape.is_empty:
                continue
        except (RuntimeError, ValueError, geo.errors.GEOSException):
            continue
        if is_county:
            counties.append((name, shape))
        if is_estate and .000001 < shape.area < .0015:
            residential.append((name, shape, ('way/' if item.from_way() else 'relation/') + str(item.orig_id())))
        point = shape.representative_point().coords[0]
    if category:
        facilities.append((category, name, *point))
        if tags.get('amenity') == 'library':
            facilities.append(('culture', name, *point))

with open('/tmp/urban.pickle', 'wb') as output:
    pickle.dump((facilities, residential, counties, settlements), output)
print(len(facilities), len(residential), len(counties), len(settlements))
