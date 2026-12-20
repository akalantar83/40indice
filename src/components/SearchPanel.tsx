import { useEffect, useId, useRef, useState, type KeyboardEvent } from 'react'
import { Building2, Check, ChevronDown, Map as MapIcon, MapPin, Search, type LucideIcon } from 'lucide-react'
import { getCity, getDistrict, listCities, listDistricts } from '../lib/atlas.functions'
import { initial } from '../lib/initial'
import { normalize, number, type Area, type City, type Entry } from '../lib/indicators'

type Option = { id:string; name:string; hint?:string }

function Picker({icon:Icon,label,options,value,onChange,disabled,busy}: {
  icon:LucideIcon; label:string; options:Option[]; value:Option; onChange:(id:string)=>void; disabled?:boolean; busy?:boolean
}) {
  const [open,setOpen] = useState(false)
  const [query,setQuery] = useState('')
  const [active,setActive] = useState(0)
  const button = useRef<HTMLButtonElement>(null)
  const input = useRef<HTMLInputElement>(null)
  const id = useId()
  const term = normalize(query)
  const choices = !term ? options : options.filter(option=>normalize(option.name).includes(term))
    .sort((first,second)=>Number(normalize(second.name).startsWith(term))-Number(normalize(first.name).startsWith(term)))
  useEffect(()=>{ if (open) input.current?.focus() },[open])
  function choose(option:Option) {
    onChange(option.id)
    setOpen(false)
    button.current?.focus()
  }
  function keys(event:KeyboardEvent<HTMLInputElement>) {
    if (event.key==='Escape') { setOpen(false); button.current?.focus() }
    if (event.key==='Enter') {
      event.preventDefault()
      if (choices[active]) choose(choices[active])
    }
    if (['ArrowUp','ArrowDown'].includes(event.key)) {
      event.preventDefault()
      const next=Math.max(0,Math.min(choices.length-1,active+(event.key==='ArrowUp'?-1:1)))
      setActive(next)
      document.getElementById(`${id}-${next}`)?.scrollIntoView({block:'nearest'})
    }
  }
  return <div className="picker" onBlur={event=>{if(!event.currentTarget.contains(event.relatedTarget))setOpen(false)}}>
    <button type="button" ref={button} className="field" aria-expanded={open} aria-haspopup="listbox" disabled={disabled}
      onClick={()=>{setQuery('');setActive(0);setOpen(!open)}}>
      <Icon/><span><small>{label}</small><strong>{busy?'در حال دریافت…':value.name}</strong></span><ChevronDown size={17}/>
    </button>
    {open && <div className="dropdown">
      <input ref={input} aria-label={'جست‌وجوی '+label} placeholder={'جست‌وجوی '+label+'…'} role="combobox" aria-expanded="true"
        aria-controls={id} aria-activedescendant={choices[active]?`${id}-${active}`:undefined} autoComplete="off" value={query}
        onKeyDown={keys} onChange={event=>{setQuery(event.target.value);setActive(0);document.getElementById(id)?.scrollTo(0,0)}}/>
      <div className="options" role="listbox" id={id}>
        {choices.map((option,index)=><button tabIndex={-1} type="button" role="option" id={`${id}-${index}`} key={option.id}
          aria-selected={option.id===value.id} className={index===active?'focused':''} onMouseDown={event=>event.preventDefault()} onClick={()=>choose(option)}>
          <span>{option.name}{option.hint&&<small>{option.hint}</small>}</span>{option.id===value.id&&<Check size={16}/>}
        </button>)}
        {!choices.length&&<p>نتیجه‌ای در این فهرست نیست.</p>}
      </div>
    </div>}
  </div>
}

export const capital:City = { id:initial.geography.cityId!, name:initial.city, province:'تهران', county:'تهران' }
const defaultEntry:Entry = {id:initial.id,name:initial.name,polygon:true,estate:false,point:initial.geography.point,region:initial.geography.region??null}
const byName = (first:Option,second:Option)=>first.name.localeCompare(second.name,'fa')

export function SearchPanel({area,select}:{area:Area; select:(area:Area)=>void}) {
  const [cities,setCities] = useState<City[]>([capital])
  const [province,setProvince] = useState(capital.province)
  const [cityId,setCityId] = useState(capital.id)
  const [entryId,setEntryId] = useState(initial.id)
  const [entries,setEntries] = useState<Entry[]>([defaultEntry])
  const [loading,setLoading] = useState(false)
  const [pending,setPending] = useState(false)
  const [error,setError] = useState('')
  const [retry,setRetry] = useState(0)
  useEffect(()=>{
    let active=true
    listCities().then(result=>{if(active&&result.length)setCities(result)})
      .catch(()=>{if(active)setError('فهرست شهرها دریافت نشد.')})
    return ()=>{active=false}
  },[retry])
  useEffect(()=>{
    if(!cityId)return
    let active=true
    setLoading(true)
    listDistricts({data:cityId}).then(result=>{if(active)setEntries(result)})
      .catch(()=>{if(active)setError('فهرست محله‌ها دریافت نشد.')}).finally(()=>{if(active)setLoading(false)})
    return ()=>{active=false}
  },[cityId,retry])
  useEffect(()=>{
    if(area.context){setProvince(area.context.province);setCityId(area.context.id);setEntryId(area.id)}
  },[area])
  const provinces = Array.from(new Set(cities.map(city=>city.province))).map(name=>({id:name,name})).sort(byName)
  const visibleCities = cities.filter(city=>city.province===province).map(city=>({...city,hint:[city.county?'شهرستان '+city.county:'گروه نقشه',city.count!==undefined?number(city.count)+' محدوده':''].filter(Boolean).join(' · ')})).sort(byName)
  const city = cities.find(item=>item.id===cityId)
  const seen = new Map<string,number>()
  for(const item of entries)seen.set(item.name,(seen.get(item.name)??0)+1)
  const options:Option[] = [{id:'0',name:'نمای کل شهر'},...entries.map(item=>({id:String(item.id),name:item.name,
    hint:[item.estate?'محدودهٔ مسکونی':item.polygon?'مرز نقشه':'شعاع ۶۰۰ متر',item.region?'منطقهٔ '+number(item.region):'',
    (seen.get(item.name)??0)>1?item.point.map(value=>number(value,4)).join('، '):''].filter(Boolean).join(' · ')})).sort(byName)]
  function changeCity(id:string) {
    setEntries([]);setEntryId(0);setCityId(id);setError('')
  }
  async function submit() {
    if(!city || pending)return
    setPending(true);setError('')
    try {
      const next = entryId===initial.id?initial:entryId?await getDistrict({data:entryId}):await getCity({data:city.id})
      select({...next,context:city})
    } catch {setError('دریافت محدوده ناموفق بود.')} finally {setPending(false)}
  }
  return <section className="search-area" aria-label="جست‌وجوی محدوده">
    <div className="filters">
      <Picker label="استان" icon={MapIcon} value={{id:province,name:province}} options={provinces} disabled={pending}
        onChange={name=>{if(name!==province){setProvince(name);changeCity('')}}}/>
      <Picker label="شهر" icon={Building2} value={city??{name:'انتخاب شهر',id:''}} options={visibleCities} disabled={pending} onChange={id=>{if(id!==cityId)changeCity(id)}}/>
      <Picker label="محله" icon={MapPin} value={!city?{id:'',name:'انتخاب محله'}:options.find(option=>option.id===String(entryId))??options[0]}
        options={options} disabled={!city||pending||loading} busy={loading&&!entries.length&&!!city} onChange={id=>setEntryId(Number(id))}/>
      <button className="primary" disabled={!city||pending} onClick={submit}><Search size={20}/>{pending?'در حال دریافت…':'نمایش روی نقشه'}</button>
    </div>
    {error&&<div className="error" role="alert">{error} <button onClick={()=>{setRetry(retry+1);setError('')}}>تلاش مجدد</button></div>}
    {!error&&city&&!loading&&city.count===0&&<div className="notice">برای این شهر هنوز محله‌ای ثبت نشده است. نمای کل شهر را ببینید.</div>}
  </section>
}
