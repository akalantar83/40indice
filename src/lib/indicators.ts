import { checklist } from './checklist'

export type Point = [number, number]
export const categories = {
  water:'آب آشامیدنی', hygiene:'بهداشت عمومی', recycling:'پسماند و بازیافت', crossing:'گذرگاه و چراغ راهنمایی',
  lodging:'اقامتگاه', heritage:'میراث و جاذبه‌ها', specialist:'خدمات تخصصی سلامت و دامپزشکی', cycling:'خدمات دوچرخه',
  health:'درمان و داروخانه', park:'پارک و باغ', education:'آموزش', transit:'حمل‌ونقل', culture:'فرهنگ و هنر',
  market:'فروشگاه و نانوایی', food:'غذا و نوشیدنی', finance:'بانک و خودپرداز', safety:'پلیس و آتش‌نشانی',
  childcare:'مهدکودک', worship:'عبادتگاه', civic:'خدمات عمومی', sport:'ورزش و بازی', parking:'پارکینگ', fuel:'سوخت و شارژ',
}
export type Category = keyof typeof categories
export type Place = [Category, string, number, number]
export type Neighbor = { id: number; name: string; point: Point; outline: Point[][]; holes?: Point[][][] }
export type City = { id: string; name: string; province: string; county: string; count?: number }
export type Entry = { id: number; name: string; polygon: boolean; estate: boolean; point: Point; region: number | null }
export const demographicFields = {year2015:'جمعیت ۲۰۱۵',year2020:'جمعیت ۲۰۲۰',women:'زنان',men:'مردان',under15:'زیر ۱۵ سال',senior:'۶۵ سال و بیشتر'}
export type Geography = {
  urban?: Record<string,number>
  census?: Record<string,number>
  zones?: [string,string][]
  alias?: string
  reference?: string
  point: Point
  outline: Point[][]
  holes?: Point[][][]
  cityId?: string
  estate?: string
  nearestCity?: boolean
  matched?: boolean
  demographics?: Partial<Record<keyof typeof demographicFields, number>>
  places: Place[]
  source: 'OSM' | 'IGD' | 'GeoNames'
  region?: number
  population: number | null
  area: number | null
  metrics: Record<string, Point>
}
export type District = { id: number; city: string; name: string; geography: Geography }
export type Area = Omit<District, 'geography'> & { geography: Geography | null; context?: City }
export function boundaryLabel(area:Area) {
  if (!area.geography) return 'بدون مختصات'
  if (area.geography.estate) return 'محدودهٔ مسکونی'
  if (area.geography.outline.length) return 'مرز ثبت‌شده'
  return area.id ? 'شعاع تحلیلی' : 'نقطهٔ شهر'
}
export type Indicator = (typeof checklist)[number]
export type Finding = {
  code: string
  year: string
  url: string
  title: string
  evidence: string
  inputs: number[]
  value: number
  confirmed: boolean
}
export type Findings = Record<string, Finding>
export const number = (value: number, precision = 1) =>
  value.toLocaleString('fa-IR', { maximumFractionDigits: precision })
export const normalize = (text: string) => text.trim().replace(/^محله[ٔ\s‌]+/u, '').replace(/[\s‌ـً-ٟ]/gu, '').replace(/ي/g,'ی').replace(/ك/g,'ک').replace(/آ/g,'ا').replace(/[۰-۹]/g, digit => String('۰۱۲۳۴۵۶۷۸۹'.indexOf(digit)))
export const groups = checklist.filter(item => item.code.endsWith('1'))
export const sources = {
  admin: 'https://github.com/sajaddp/list-of-cities-in-Iran/tree/0c3b77bb294b7a9c45ce6cd815a107b8065b6192',
  polygons: 'https://github.com/FarhadMZ/iran-geo-database/tree/0cf252aea0dd6e48decbeb76a6b2a19fd6007cfe',
  original: 'https://github.com/akalantar83/40indices',
  osm: 'https://download.geofabrik.de/asia/iran.html',
  world: 'https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2025/IRN/v1/100m/constrained/',
  age: 'https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2025/IRN/v1/100m/constrained/',
  licence: 'https://www.openstreetmap.org/copyright',
}
export const locationMethods: Record<string,string> = {
  P2: 'طول بزرگ‌ترین بخش متصل شبکهٔ قابل پیاده‌روی به کل طول شبکه. قطعات بر اساس نقطهٔ میانی به محدوده نسبت داده شده‌اند.',
  P4: 'خدمت پایه در این برآورد، نزدیک‌ترین مرکز درمانی یا داروخانه در ۸۰۰ متر پیاده‌روی است؛ نه همهٔ خدمات محلی.',
  P5: 'نزدیکی به ایستگاه اتوبوس، قطار یا مترو در ۵۰۰ متر پیاده‌روی. فعالیت و بسامد سرویس بررسی نشده است.',
  N1: 'فاصلهٔ شبکه‌ای تا نقطهٔ نمایندهٔ پارک یا باغ عمومی با آستانهٔ تحلیلی ۸۰۰ متر. ورودی واقعی و ضابطهٔ مصوب محلی در دسترس نیست.',
  N2: 'اتحاد مساحت پارک، باغ و پوشش گیاهی ترسیم‌شده نسبت به مساحت محدوده، بدون دوباره‌شماری هم‌پوشانی. این برآورد معادل سنجش تاج درختان نیست.',
  C1: 'تعداد کتابخانه، مرکز هنری، سالن نمایش، سینما، موزه و گالری ثبت‌شده در نقشه به ازای هزار نفر؛ فعالیت آن‌ها احراز نشده است.',
  R1: 'میانهٔ جمعیت‌وزن‌دار فاصلهٔ پیاده تا نقطهٔ مرکز شهر، تقسیم بر سرعت ۸۰ متر در دقیقه. برآورد تک‌مرکزی است.',
  R3: 'میانهٔ جمعیت‌وزن‌دار فاصلهٔ پیاده تا نزدیک‌ترین مدرسه، کتابخانه، دانشکده یا دانشگاه ثبت‌شده، با سرعت ۸۰ متر در دقیقه. دایر بودن مراکز احراز نشده است.',
}
export const surveyCodes = new Set('H2 H3 H4 H5 S1 S2 S3 S4 E1 E4 E5 P3 C2 C3 C4 C5 G1 G3 R4 R5'.split(' '))
export const labels = ['محاسبه‌شده', 'نیازمند دادهٔ پیمایش', 'نیازمند دادهٔ ثبتی']
export const units: Record<string,string> = { R1:'دقیقه', R3:'دقیقه', R2:'شغل', C1:'در هزار نفر', E2:'در هزار نفر', E1:'درصد', N3:'از ۱۰۰', N5:'از ۱۰۰', R5:'از ۱۰۰', G3:'از ۱۰۰', C3:'از ۱۰۰', S1:'از ۱۰۰', S2:'از ۱۰۰', P3:'از ۱۰۰' }
export function formatted(code: string, value: number) {
  return `${number(value, code === 'C1' ? 3 : 2)}${units[code] ? ' ' + units[code] : '٪'}`
}

export function calculate(code: string, inputs: number[]): number | null {
  if (!inputs.length || !inputs.every(value => Number.isFinite(value) && value >= 0)) return null
  const [first, second] = inputs
  if (['S1','S2','C3'].includes(code)) return inputs.length === 1 && first >= 1 && first <= 5 ? (first-1)*25 : null
  if (code === 'P1') return inputs.length === 1 && first <= 100 ? 100-first : null
  if (code === 'P3') return inputs.length === 1 && first <= 2 ? first*50 : null
  if (code === 'R5') return inputs.length === 4 && Math.max(...inputs)<=100 ? inputs.reduce((sum,value) => sum+value,0)/4 : null
  if (['N5','G3','N3','R2'].includes(code)) return inputs.length === 1 && (code==='R2'||first<=100) ? first : null
  if (['R1','R3'].includes(code)) return inputs.length===1 ? first : inputs.length===2 && second > 0 ? first/second : null
  if (inputs.length !== 2 || second <= 0) return null
  if (!['E1','E2','C1','E4'].includes(code) && first>second) return null
  return first / second * (['E2','C1'].includes(code) ? 1000 : 100)
}

export function reportFor(area: Area, findings: Findings) {
  return checklist.map(item => {
    const inputs = area.geography?.metrics[item.code]
    const finding = findings[item.code]
    const value = inputs ? calculate(item.code,inputs) : finding?.confirmed ? finding.value : null
    const status = value !== null ? 0 : surveyCodes.has(item.code) ? 1 : 2
    const estimate = Boolean(inputs && (item.code!=='P2'||!area.geography?.outline.length))
    return { ...item, value, inputs, finding, status, estimate }
  })
}
export type Row = ReturnType<typeof reportFor>[number]
export function sourceFor(row: Row) {
  if (row.inputs) return ['P2','N2'].includes(row.code) ? 'OpenStreetMap' : 'OpenStreetMap + WorldPop'
  return row.finding?.confirmed ? row.finding.title : row.source
}
export function coverage(rows: Row[], code: string) {
  return rows.filter(row=>row.code[0]===code[0] && row.value!==null).length
}
export function download(area: Area, rows: Row[]) {
  const head = ['شهر','محله','محدوده','کد','سرمایه','شاخص','تعریف','نقش','وضعیت','مقدار','واحد','داده‌های ورودی','منبع مورد نیاز','منبع داده','تاریخ منبع','توضیح','پیوند','کفایت پوشش سرمایه','تناوب','تفکیک عدالت']
  const matrix = rows.map(row=>[area.city,area.name,!area.geography?'نامشخص':area.geography.outline.length?'نقشه':'شعاع ۶۰۰ متر',row.code,row.group,row.title,row.formula,row.role,row.estimate?'برآورد مکانی':row.value===null?'MISSING':'محاسبه‌شده',row.value??'',units[row.code]||'درصد',row.inputs?.join(' / ')??(row.finding?.confirmed?row.finding.inputs.join(' / '):''),row.source,row.value===null?'':sourceFor(row),row.inputs?(['N2','P2'].includes(row.code)?'2026-12-17':'2026-12-17 / 2025'):row.finding?.confirmed?row.finding.year:'',row.inputs?locationMethods[row.code]:row.finding?.confirmed?row.finding.evidence:labels[row.status],row.inputs?sources.osm+(['N2','P2'].includes(row.code)?'':' '+sources.world):row.finding?.confirmed?row.finding.url:'',coverage(rows,row.code)>=3?'کافی':'INSUFFICIENT_COVERAGE',row.frequency,row.equity])
  const location=area.geography
  const keys=Object.keys(demographicFields) as (keyof typeof demographicFields)[]
  const more=['شناسه شهر','طول','عرض','منبع هندسه','مساحت (کیلومتر مربع)','جمعیت برآوردی ۲۰۲۵','تعداد نقاط خدماتی نقشه','استان','شهرستان','شناسه محدوده',...Object.values(demographicFields),'منبع جمعیت']
  const csv = [[...head,...more],...matrix.map(row=>[row[0],area.id?row[1]:'',boundaryLabel(area),...row.slice(3),location?.cityId,...(location?.point??['','']),location?.source,location?.area,location?.population,area.id?location?.places.length:null,area.context?.province,area.context?.county,area.id||'',...keys.map(key=>location?.demographics?.[key]),'WorldPop R2025A'])].map(line=>line.map(cell=>`"${String(cell??'').replace(/^([=+@\-\t\r])/u,"'$1").replaceAll('"','""')}"`).join(',')).join('\r\n')
  const anchor = document.createElement('a')
  anchor.href = URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}))
  anchor.download=`محله‌نما-${area.city}-${area.name}.csv`
  anchor.click()
  setTimeout(()=>URL.revokeObjectURL(anchor.href),1000)
}

export function geoDownload(area: Area) {
  const geo=area.geography
  if(!geo) return
  const geometry=geo.outline.length ? {type:'MultiPolygon',coordinates:geo.outline.map((ring,index)=>[ring,...(geo.holes?.[index]??[])])} : {type:'Point',coordinates:geo.point}
  const properties={id:area.id||null,city:area.city,name:area.name,cityId:geo.cityId,province:area.context?.province,county:area.context?.county,source:geo.source,region:geo.region,areaKm2:geo.area,populationEstimate2025:geo.population,demographics:geo.demographics,populationSource:'WorldPop R2025A',boundary:boundaryLabel(area),estate:geo.estate,nearestCity:geo.nearestCity,metrics:geo.metrics,analysisRadiusMeters:!geo.outline.length&&area.id?600:null}
  const features=[{type:'Feature',geometry,properties},...geo.places.map(([kind,title,longitude,latitude])=>({type:'Feature',properties:{kind,title,source:'OpenStreetMap'},geometry:{type:'Point',coordinates:[longitude,latitude]}}))]
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob([JSON.stringify({type:'FeatureCollection',features,attribution:'© OpenStreetMap contributors (ODbL), WorldPop 2025, Iran Geo Database (MIT), GeoNames CC BY 4.0'})],{type:'application/geo+json'}))
  link.download=`${area.city}-${area.name}.geojson`
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
