import { ChartPie, Info, MapPin, Scan, UsersRound, Building2 } from 'lucide-react'
import { boundaryLabel, labels, number, type Area, type Row } from '../lib/indicators'

export function Overview({area,rows,filter,guide}:{area:Area;rows:Row[];filter:(status:number)=>void;guide:()=>void}) {
  const counts=labels.map((_,index)=>rows.filter(item=>item.status===index).length)
  const geo=area.geography
  const size=geo?.area
  const population=geo?.population
  const stats = [
    {icon:UsersRound,title:'جمعیت برآوردی',value:population!=null?number(population):'—',unit:'نفر'},
    {icon:Scan,title:!geo?.outline.length&&area.id?'مساحت تحلیلی':'مساحت',value:size?number(size,3):'—',unit:'کیلومتر مربع'},
    {icon:Building2,title:'تراکم جمعیت',value:size&&population?number(Math.round(population/size)):'—',unit:'نفر در کیلومتر مربع'},
  ]
  return <aside className="panel overview">
    <div className="area-title">
      {area.city==='تهران'&&<img src="/img/skyline.svg" alt=""/>}
      <div><h1>{area.id?'محلهٔ':'شهر'} {area.name}</h1>
        <p><MapPin size={15}/>{area.id?area.city:area.context?.province}{geo?.region?'، منطقهٔ '+number(geo.region):area.id?'، استان '+area.context?.province:area.context?.county?'، شهرستان '+area.context.county:''}</p>
      </div>
    </div>
    <div className="stats">
      {stats.map(({title,icon:Icon,value,unit})=><div className="stat" key={title}>
        <span className="stat-icon"><Icon size={20}/></span><span>{title}</span>
        <strong>{value}</strong>{value!=='—'&&<small>{unit}</small>}
      </div>)}
    </div>
    {area.id!==0?<div className="coverage">
      <div className="line-header"><h2><ChartPie size={20}/>وضعیت شاخص‌ها</h2><button aria-label="راهنمای شاخص‌ها" onClick={guide}><Info size={18}/></button></div>
      <div className="chart">
        <div className="ring" aria-label="توزیع وضعیت چهل شاخص">
          <svg viewBox="0 0 120 120" aria-hidden="true">
            {counts.map((count,index)=>count>0&&<circle key={index} className={`color-${index}`} cx="60" cy="60" r="51" pathLength="100" stroke="currentColor" strokeWidth="13" strokeDasharray={`${count===40?100:count*2.5-1.15} 100`} strokeDashoffset={-counts.slice(0,index).reduce((sum,value)=>sum+value,0)*2.5} fill="none"/>)}
          </svg>
          <div><strong>۴۰</strong><span>شاخص</span></div>
        </div>
        <div className="legend">{labels.map((label,index)=><button key={label} onClick={()=>filter(index)}><i className={`color-${index}`}/><span>{label}</span><b>{number(counts[index])}</b></button>)}</div>
      </div>
    </div>:<div className="city-info"><h2>{boundaryLabel(area)}</h2><p>تعداد محدوده‌ها: {number(area.context?.count??0)}</p><p>شاخص‌های محله‌ای در سطح شهر محاسبه نمی‌شوند. برای بررسی شاخص‌ها، یک محله را انتخاب کنید.</p></div>}
  </aside>
}
