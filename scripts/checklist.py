from pathlib import Path
import json
import xml.etree.ElementTree as xml
import zipfile

workbook = zipfile.ZipFile('data/narmak_checklist.xlsx')
strings = [''.join(item.itertext()) for item in xml.fromstring(workbook.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in workbook.namelist() else []
sheet = xml.fromstring(workbook.read('xl/worksheets/sheet2.xml'))
keys = ['code', 'group', 'title', 'formula', 'role', 'source', 'evidence', 'frequency', 'equity']
indicators = []
for row in sheet.findall('.//{*}row')[1:]:
    fields = [strings[int(cell.findtext('{*}v'))] if cell.get('t') == 's' else ''.join(cell.itertext()) for cell in list(row)[1:10]]
    indicators.append(dict(zip(keys, fields)))
Path('src/lib/checklist.ts').write_text('export const checklist = ' + json.dumps(indicators, ensure_ascii=False, indent=2) + '\n')
