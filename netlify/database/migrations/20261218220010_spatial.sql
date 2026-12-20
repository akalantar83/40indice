UPDATE districts AS target SET geography=jsonb_set(target.geography,'{cityId}',to_jsonb(city_list.id)),city=city_list.name FROM (VALUES
('osm-1520','1020002002392'),
('osm-1535','1030007002589'),
('osm-1504','1140002002123'),
('osm-1532','1180008002370'),
('osm-1544','1200004001548'),
('osm-1523','1220003001570'),
('osm-1545','1220007002006'),
('osm-1502','1230003002167'),
('osm-1494','1230003002886'),
('osm-1542','1240003002164'),
('osm-1537','1240006002750'),
('osm-1548','10600014002649'),
('osm-1539','10600015002720'),
('osm-1550','10800022001011')) AS patch(old_id,new_id) JOIN cities city_list ON city_list.id=patch.new_id WHERE target.geography->>'cityId'=patch.old_id;
DELETE FROM cities WHERE id IN ('osm-1520','osm-1535','osm-1504','osm-1532','osm-1544','osm-1523','osm-1545','osm-1502','osm-1494','osm-1542','osm-1537','osm-1548','osm-1539','osm-1550');
