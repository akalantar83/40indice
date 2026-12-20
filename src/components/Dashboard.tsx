import { useRef, useState } from 'react'
import { BarChart3, BookOpen, ChevronDown, Download, FileSpreadsheet, FileJson, Landmark, Map, MapPin, Search, UsersRound, X, Globe, LocateFixed } from 'lucide-react'
import { capital, SearchPanel } from './SearchPanel'
import { Overview } from './Overview'
import { AtlasMap, palette } from './AtlasMap'
import { initial, totals } from '../lib/initial'
import { research } from '../lib/research.functions'
import { boundaryLabel, categories, demographicFields, download, formatted, geoDownload, groups, labels, locationMethods, normalize, number, reportFor, sources, type Area, type Category, type Findings } from '../lib/indicators'

const tabs=[{label:'شاخص‌های محله',icon:BarChart3},{label:'آمار جمعیتی',icon:UsersRound},{label:'خدمات و امکانات',icon:Landmark},{label:'اطلاعات مکانی',icon:LocateFixed}]
const scrollToSection=(id:string)=>document.getElementById(id)?.scrollIntoView({behavior:'smooth',block:'start'})

function Guide({close}:{close:()=>void}) {
  return <div className="guide-body">
    <div className="line-header"><h2><BookOpen/>راهنما و منابع داده</h2><button onClick={close} aria-label="بستن"><X/></button></div>
    <h3>پوشش اطلس</h3>
    <p>فهرست شامل {number(totals.cities)} رکورد شهری و {number(totals.additional)} گروه مکانی تکمیلی از نقشه است. برای {number(totals.adminMapped)} رکورد از فهرست شهرها و در مجموع {number(totals.mapped)} گروه، دادهٔ زیرمجموعه وجود دارد. {number(totals.cityPoints)} مرکز و {number(totals.cityShapes)} مرز شهری در دسترس است.</p>
    <p>از {number(totals.districts)} محدوده، {number(totals.shapes-totals.estates)} رکورد مرز محله‌ای، {number(totals.estates)} رکورد محدودهٔ مسکونی نام‌دار و {number(totals.districts-totals.shapes)} رکورد فقط نقطه دارند. برای نقاط از شعاع تحلیلی ۶۰۰ متر استفاده شده که مرز محله نیست. انتساب به شهر بر اساس موقعیت و گاهی نزدیک‌ترین مرکز انجام شده است. نام‌های همسان و مرزهای هم‌پوشان ممکن است تکراری باشند. این فهرست نشان‌دهندهٔ همهٔ محله‌های رسمی نیست.</p>
    <h3>جمعیت و نقشه</h3>
    <p>جمعیت برآوردی {number(totals.population)} محدوده از <a href={sources.world}>WorldPop R2025A</a> است، نه سرشماری. مرکز هر سلول شبکهٔ حدوداً ۱۰۰ متری باید در محدوده باشد. برآوردهای ۲۰۱۵، ۲۰۲۰ و ۲۰۲۵ روی هندسهٔ ثابت مقایسه می‌شوند. <a href={sources.age}>سن و جنسیت ۲۰۲۵</a> از لایه‌های جداگانه استخراج شده‌اند؛ به دلیل مدل‌سازی، گرد کردن و ساده‌سازی مرزها، مجموع آن‌ها ممکن است با جمعیت کل تفاوت داشته باشد. جمعیت محدوده‌های هم‌پوشان را جمع نزنید.</p>
    <p>مرزها و خدمات: <a href={sources.osm}>Geofabrik، دادهٔ ایران، ۱۷ دسامبر ۲۰۲۶</a>، <a href={sources.licence}>© مشارکت‌کنندگان OpenStreetMap، ODbL</a> و <a href={sources.polygons}>Iran Geo Database</a> (<a href="/boundaries-license.txt">MIT</a>). فهرست اداری: <a href={sources.admin}>شهرهای ایران</a> (<a href="/cities-license.txt">GPLv3</a>) و <a href="https://www.geonames.org/">GeoNames، CC BY 4.0</a>. این مرزها تأیید رسمی شهرداری نیستند.</p>
    <h3>۴۰ شاخص در ۸ سرمایه</h3>
    <p>با باز کردن هر ردیف، تعریف، روش و ورودی‌ها را ببینید. شاخص محاسبه‌شده می‌تواند برآورد مکانی باشد. نبود داده به معنی صفر نیست؛ برای بعضی شاخص‌ها پیمایش یا دادهٔ ثبتی لازم است. گزارش هر سرمایه با کمتر از سه شاخص، پوشش ناکافی دارد.</p>
    <p>در پژوهش آنلاین، نام شهر، محله و شاخص‌های خالی برای یافتن اسناد به Tavily و Firecrawl و سپس سرویس هوش مصنوعی ارسال می‌شود. هر نشانی استنادشده باید از میان منابع بازیابی‌شده باشد. نتیجه فقط با تأیید شما و تا تغییر محدوده یا بازخوانی صفحه در گزارش قرار می‌گیرد.</p>
  </div>
}

function Population({area}:{area:Area}) {
  const geo=area.geography
  const demographics=geo?.demographics
  const values=[...Object.entries(demographicFields).map(([key,title])=>({title,value:demographics?.[key as keyof typeof demographics]})),{title:'جمعیت ۲۰۲۵',value:geo?.population}]
  const ordered=[values[0],values[1],values[6],...values.slice(2,6)]
  const maximum=Math.max(...ordered.map(row=>row.value??0),1)
  return <div className="subsection"><h3>برآورد جمعیت {area.name} (نفر)</h3>
    {ordered.map(({title,value})=><div key={title} className="population"><span>{title}</span><div><i style={{width:`${(value??0)/maximum*100}%`}}/></div><strong>{value!=null?number(value):'—'}</strong></div>)}
    <p>منبع: <a href={sources.world}>WorldPop</a> · گروه‌های سنی و جنسیت مربوط به ۲۰۲۵ هستند. این اعداد برآورد مدل‌اند، نه سرشماری. خط تیره نشان‌دهندهٔ نبود داده است.</p>
  </div>
}

function GeographyDetails({area}:{area:Area}) {
  const geo=area.geography
  return <div className="subsection"><h3>{boundaryLabel(area)} · {area.name}</h3>
    <p>استان {area.context?.province} {area.context?.county&&`· شهرستان ${area.context.county}`} · شناسهٔ شهر <bdi>{geo?.cityId??area.context?.id}</bdi>{area.id?` · شناسهٔ محدوده ${area.id}`:''}</p>
    {geo&&<><p>طول و عرض جغرافیایی (WGS84): <bdi dir="ltr">{geo.point.map(value=>value.toFixed(6)).join(', ')}</bdi> · منبع: {geo.source}</p>
      {geo.estate&&<p>این <a href={'https://www.openstreetmap.org/'+geo.estate}>محدودهٔ کاربری مسکونی</a> مرز رسمی محله نیست. {geo.nearestCity?'انتساب شهر بر اساس نزدیک‌ترین مرکز تا چهار کیلومتر است.':'نقطهٔ نماینده در مرز شهر قرار دارد.'}</p>}
      {!geo.outline.length&&area.id!==0&&<p>مرز ثبت‌شده وجود ندارد. داده‌ها به شعاع ۶۰۰ متری پیرامون نقطه مربوط‌اند؛ خروجی مکانی فقط نقطه را به‌عنوان هندسهٔ محله ثبت می‌کند.</p>}
      {geo.metrics.N2&&<p>سطح سبز ترسیم‌شده: {number(geo.metrics.N2[0])} متر مربع</p>}
      {geo.metrics.P2&&<p>طول شبکهٔ قابل پیاده‌روی: {number(geo.metrics.P2[1]/1000,2)} کیلومتر</p>}
      <button className="outline" onClick={()=>geoDownload(area)}><Download size={17}/>دریافت GeoJSON</button></>}
  </div>
}

export function Dashboard(){
  const [area,setArea]=useState<Area>({...initial,context:capital})
  const [findings,setFindings]=useState<Findings>({})
  const [status,setStatus]=useState(-1)
  const [message,setMessage]=useState('')
  const [busy,setBusy]=useState(false)
  const [tab,setTab]=useState(0)
  const [exporting,setExporting]=useState(false)
  const [group,setGroup]=useState('')
  const [term,setTerm]=useState('')
  const [highlight,setHighlight]=useState<Category|null>(null)
  const guide=useRef<HTMLDialogElement>(null)
  const version=useRef(0)
  const rows=reportFor(area,findings)
  const places=area.geography?.places??[]
  const visible=rows.filter(row=>(status===-1||row.status===status)&&(!group||group===row.group)&&normalize(row.title+' '+row.code).toLowerCase().includes(normalize(term).toLowerCase()))
    .sort((first,second)=>Number(Boolean(second.finding))-Number(Boolean(first.finding))||first.status-second.status)
  function showIndicators(value=-1){
    setTab(area.id?0:1);setStatus(value);setGroup('');setTerm('');scrollToSection('report')
  }
  function select(next:Area){
    version.current++;setArea(next);setFindings({});setStatus(-1);setMessage('');setBusy(false);setTab(next.id?0:1);setGroup('');setTerm('');setHighlight(null)
    if(window.innerWidth<820)scrollToSection('map')
  }
  async function search(){
    const request=++version.current
    setBusy(true);setMessage('در حال بررسی منابع آنلاین…')
    try{
      const result=await research({data:{city:area.city,name:area.name,codes:rows.filter(row=>row.value===null).map(row=>row.code)}})
      if(request!==version.current)return
      setFindings(previous=>({...previous,...result}));setStatus(-1);setTerm('');setGroup('')
      setMessage(Object.keys(result).length?'سند ردیف‌های «نیازمند بررسی» را پیش از تأیید بخوانید.':'در این جست‌وجو دادهٔ مستند و منطبق پیدا نشد.')
    }catch{if(request===version.current)setMessage('جست‌وجو انجام نشد. دوباره تلاش کنید.')}
    finally{if(request===version.current)setBusy(false)}
  }
  return <><header><div className="wrap toolbar">
    <a className="brand" href="#atlas"><img src="/favicon.svg" alt=""/>محله‌نما</a>
    <nav>
      <a className="current" href="#atlas"><Map/>اطلس محله‌ها</a>
      <button onClick={()=>showIndicators()}><BarChart3/>تحلیل شاخص‌ها</button>
      <button onClick={()=>guide.current?.showModal()}><BookOpen/>راهنما و منابع</button>
    </nav>
    <div className="exports" onKeyDown={event=>{if(event.key==='Escape')setExporting(false)}} onBlur={event=>{if(!event.currentTarget.contains(event.relatedTarget))setExporting(false)}}>
      <button className="outline" aria-expanded={exporting} onClick={()=>setExporting(!exporting)}><Download size={18}/>دریافت خروجی<ChevronDown size={15}/></button>
      {exporting&&<div className="dropdown"><button onClick={()=>{download(area,rows);setExporting(false)}}><FileSpreadsheet size={18}/>گزارش CSV</button><button disabled={!area.geography} onClick={()=>{geoDownload(area);setExporting(false)}}><FileJson size={18}/>نقشه و دادهٔ GeoJSON</button></div>}
    </div>
  </div></header>
  <main className="wrap" id="atlas">
    <SearchPanel area={area} select={select}/>
    <div className="workspace">
      <AtlasMap key={area.id||area.context?.id} area={area} highlight={highlight}/>
      <Overview area={area} rows={rows} filter={showIndicators} guide={()=>guide.current?.showModal()}/>
    </div>
    <section className="panel report" id="report">
      <div className="tabs">{tabs.map(({icon:Icon,label},index)=>!area.id&&(index===0||index===2)?null:<button key={label} aria-pressed={tab===index} onClick={()=>setTab(index)}><Icon/>{label}{index===0&&<b>۴۰</b>}</button>)}</div>
      {tab===0&&<>
        <div className="controls">
          <label><Search size={18}/><input aria-label="جست‌وجوی شاخص" placeholder="جست‌وجو در شاخص‌ها…" value={term} onChange={event=>setTerm(event.target.value)}/></label>
          <select aria-label="سرمایه" value={group} onChange={event=>setGroup(event.target.value)}><option value="">همهٔ سرمایه‌ها</option>{groups.map(item=><option key={item.code}>{item.group}</option>)}</select>
          <select aria-label="وضعیت داده" value={status} onChange={event=>setStatus(Number(event.target.value))}><option value={-1}>همهٔ وضعیت‌ها</option>{labels.map((label,index)=><option key={label} value={index}>{label}</option>)}</select>
          <button className="online" disabled={busy||rows.every(row=>row.value!==null)} onClick={search}><Globe size={17}/>پژوهش آنلاین</button>
        </div>
        {message&&<p role="status">{message}</p>}
        {!visible.length&&<p>شاخصی با این فیلترها پیدا نشد. <button onClick={()=>showIndicators()}>حذف فیلترها</button></p>}
        {visible.map(row=><details key={area.id+row.code}><summary><bdi>{row.code}</bdi><strong>{row.title}</strong><small>{row.group}</small><b className={'status-'+row.status}>{row.value!==null?formatted(row.code,row.value):row.finding?'نیازمند بررسی':labels[row.status]}</b><ChevronDown size={17}/></summary>
          <p>{row.formula} · {row.role}</p><p>منبع مورد نیاز: {row.source}</p>
          {row.inputs&&<p>{row.estimate?'برآورد مکانی':'محاسبه از نقشه'}: {locationMethods[row.code]} ورودی‌ها: {row.inputs.map(value=>number(value,3)).join(' و ')} · <button onClick={()=>guide.current?.showModal()}>منابع مکانی</button></p>}
          {row.finding&&<p>{row.finding.evidence} · {row.finding.year} · <a href={row.finding.url} target="_blank" rel="noreferrer">بررسی سند اصلی</a> · {formatted(row.code,row.finding.value)} <button onClick={()=>setFindings({...findings,[row.code]:{...findings[row.code],confirmed:!findings[row.code].confirmed}})}>{row.finding.confirmed?'لغو تأیید':'سند را بررسی کردم؛ افزودن به گزارش'}</button></p>}
        </details>)}
      </>}
      {tab===1&&<Population area={area}/>}
      {tab===2&&<div className="subsection"><h3>خدمات ثبت‌شده در محدودهٔ {area.name}</h3>
        <p>هر ردیف یک عارضهٔ نقشه است. ثبت‌نشدن به معنی نبود خدمت نیست؛ ممکن است یک مرکز در چند دسته ثبت شده باشد.</p>
        {!(places.length)&&<p>دادهٔ خدماتی برای این محدوده پیدا نشد.</p>}
        {(Object.keys(categories) as Category[]).map(kind=>{
          const items=places.filter(place=>place[0]===kind)
          return items.length?<details key={kind}><summary><i style={{background:palette[kind]}}/><strong>{categories[kind]}</strong><b>{number(items.length)} مورد</b><ChevronDown size={16}/></summary>
            <button className="outline" onClick={()=>{setHighlight(null);requestAnimationFrame(()=>setHighlight(kind));scrollToSection('map')}}><MapPin size={18}/>نمایش روی نقشه</button>
            <ul>{items.map(([,name,lon,lat],index)=><li key={index}><a href={`https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=18/${lat}/${lon}`} target="_blank" rel="noreferrer">{name||'بدون نام'} · <bdi dir="ltr">{lon}, {lat}</bdi></a></li>)}</ul>
          </details>:null
        })}
      </div>}
      {tab===3&&<GeographyDetails area={area}/>}
    </section>
    <footer>محله‌نما · {number(totals.cities)} رکورد شهری و {number(totals.districts)} محدوده <button onClick={()=>guide.current?.showModal()}>پوشش داده‌ها و منابع</button></footer>
  </main>
  <dialog ref={guide} onClick={event=>{if(event.currentTarget===event.target)guide.current?.close()}}><Guide close={()=>guide.current?.close()}/></dialog></>
}
