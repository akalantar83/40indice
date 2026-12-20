import { useEffect, useRef, useState } from 'react'
import { ChevronDown, Expand, Layers, LocateFixed, MapPinned, Minus, Plus, X } from 'lucide-react'
import 'leaflet/dist/leaflet.css'
import type { Map as LeafletMap, LayerGroup, LatLngTuple } from 'leaflet'
import { categories, type Area, type Category, type Point } from '../lib/indicators'
import { initial, surroundings } from '../lib/initial'
import { listDistricts } from '../lib/atlas.functions'

export const palette:Record<Category,string> = {
  water:'#187ab7',hygiene:'#4364a4',recycling:'#4f803e',crossing:'#a06a23',lodging:'#8555aa',heritage:'#bd7342',specialist:'#b94578',cycling:'#22776f',
  education:'#3673cc',health:'#d94c61',park:'#439b45',culture:'#8053bb',transit:'#2c829a',
  parking:'#677589',market:'#aea032',food:'#e48a26',finance:'#69972e',safety:'#953d67',childcare:'#ba63a9',
  worship:'#078574',civic:'#4564af',sport:'#2e98b5',fuel:'#ae6227',
}
const latLng = ([longitude,latitude]:Point):LatLngTuple=>[latitude,longitude]
const text = (content:string)=>{const span=document.createElement('span');span.textContent=content;return span}

export function AtlasMap({area,highlight}:{area:Area;highlight:Category|null}) {
  const container=useRef<HTMLDivElement>(null)
  const api=useRef<LeafletMap|null>(null)
  const fitMap=useRef<()=>void>(()=>{})
  const services=useRef<Partial<Record<Category,LayerGroup>>>({})
  const labels=useRef<LayerGroup|null>(null)
  const [expanded,setExpanded]=useState(false)
  const [menu,setMenu]=useState(false)
  const [failed,setFailed]=useState(false)
  const [selected,setSelected]=useState<Category[]>([])
  const [nearby,setNearby]=useState(true)
  const [ready,setReady]=useState(false)
  const geo=area.geography
  const hasShape=Boolean(geo?.outline.length||area.id)
  useEffect(()=>{
    if(!container.current||!geo)return
    const element=container.current
    let active=true
    let observer:ResizeObserver|undefined
    import('leaflet').then(leaflet=>{
      if(!active)return
      const center=latLng(geo.point)
      const map=leaflet.map(element,{attributionControl:false,zoomControl:false,zoomSnap:0.1,minZoom:5,maxZoom:19,scrollWheelZoom:false})
      api.current=map
      const base=leaflet.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,className:'street-tiles'})
      base.on('tileerror',()=>{if(active)setFailed(true)})
      base.on('tileload',()=>{if(active)setFailed(false)})
      const extent=leaflet.latLngBounds([35.70718,51.3295],[35.82270,51.4795])
      if(extent.contains(center)){
        const image=leaflet.imageOverlay('/img/vanak.webp',extent,{pane:'tilePane',zIndex:2}).addTo(map)
        image.on('error',()=>{if(active){image.remove();base.addTo(map)}})
        map.on('moveend',()=>{
          if(!extent.contains(map.getBounds())||map.getZoom()>15.2){
            if(!map.hasLayer(base))base.addTo(map)
            if(map.getZoom()>15.2)image.remove()
          }else if(!map.hasLayer(image))image.addTo(map)
        })
      }else base.addTo(map)
      const style={color:'#008d83',weight:3.1,fillColor:'#05af9e',fillOpacity:.23,lineJoin:'round' as const,interactive:false}
      const shape=geo.outline.length ? leaflet.polygon(geo.outline.map((ring,index)=>[ring,...(geo.holes?.[index]??[])].map(part=>part.map(latLng))),style)
        :area.id?leaflet.circle(center,{...style,dashArray:'7 6',radius:600}):null
      shape?.addTo(map)
      const context=leaflet.layerGroup().addTo(map)
      labels.current=context
      const drawLabels=(neighbors:{name:string;point:Point;id:number}[])=>{
        context.clearLayers()
        if(!area.id)return
        const used=[map.latLngToContainerPoint(center)]
        const names=new Set([area.name])
        for(const item of neighbors){
          if(item.id===area.id||item.name.length>22||names.has(item.name)||!map.getBounds().contains(latLng(item.point)))continue
          const position=map.latLngToContainerPoint(latLng(item.point))
          if(used.some(previous=>Math.abs(previous.x-position.x)<105 && Math.abs(previous.y-position.y)<64))continue
          used.push(position);names.add(item.name)
          leaflet.marker(latLng(item.point),{interactive:false,keyboard:false,zIndexOffset:-1000,icon:leaflet.divIcon({className:'map-name',html:text(item.name),iconSize:[132,26]})}).addTo(context)
        }
      }
      const attach=(entries:{name:string;point:Point;id:number}[])=>{
        if(!active)return
        const render=()=>drawLabels(entries)
        map.on('moveend',render)
        render()
      }
      const marker=leaflet.marker(center,{title:area.name,keyboard:false,interactive:false,zIndexOffset:1000,icon:leaflet.divIcon({className:'pin',html:'<svg width="46" height="56" viewBox="0 0 46 56"><path d="M23 53C20 50 3 34 3 22a20 20 0 0 1 40 0c0 12-17 28-20 31Z" fill="#008c80" stroke="white" stroke-width="3"/><circle cx="23" cy="22" r="7.5" fill="white"/></svg>',iconSize:[46,56],iconAnchor:[23,53]})}).addTo(map)
      marker.bindTooltip(text(area.name),{permanent:true,direction:'bottom',offset:[0,6],className:'pin-label',opacity:1})
      const groups:Partial<Record<Category,LayerGroup>>={}
      for(const [kind,name,longitude,latitude] of geo.places){
        const group = groups[kind]??=leaflet.layerGroup()
        leaflet.circleMarker([latitude,longitude],{radius:6,color:'white',weight:2,fillColor:palette[kind],fillOpacity:1})
          .bindTooltip(text(name||categories[kind]),{direction:'top'}).bindPopup(text(`${categories[kind]} · ${name||'بدون نام'}`)).addTo(group)
      }
      services.current=groups
      fitMap.current=()=>{
        map.invalidateSize({pan:false})
        if(shape)map.fitBounds(shape.getBounds(),{padding:[Math.min(62,element.clientWidth*.1),Math.min(69,element.clientHeight*.14)],animate:false,maxZoom:17})
        else map.setView(center,13,{animate:false})
      }
      fitMap.current()
      observer=new ResizeObserver(()=>fitMap.current())
      observer.observe(element)
      if(area.id===initial.id)attach(surroundings)
      else if(area.id&&geo.cityId)listDistricts({data:geo.cityId}).then(attach).catch(()=>{})
      setReady(true)
    }).catch(()=>{if(active)setFailed(true)})
    return ()=>{active=false;observer?.disconnect();api.current?.remove();api.current=null}
  },[area,geo])
  useEffect(()=>{setSelected(highlight?[highlight]:[])},[highlight])
  useEffect(()=>{
    const map=api.current
    if(!ready||!map)return
    for(const [kind,group] of Object.entries(services.current)){
      if(selected.includes(kind as Category))group.addTo(map)
      else group.remove()
    }
    if(nearby)labels.current?.addTo(map)
    else labels.current?.remove()
  },[selected,ready,nearby])
  useEffect(()=>{
    function escape(event:KeyboardEvent){if(event.key==='Escape'){if(menu)setMenu(false);else setExpanded(false)}}
    document.body.classList.toggle('map-open',expanded)
    window.addEventListener('keydown',escape)
    return ()=>{window.removeEventListener('keydown',escape);document.body.classList.remove('map-open')}
  },[expanded,menu])
  if(!geo)return <div className="empty-map panel"><MapPinned size={38}/><h3>برای این شهر مختصات پیدا نشد</h3><p>نام و شهرستان در فهرست شهرها ثبت شده‌اند.</p></div>
  const available=(Object.keys(categories) as Category[]).filter(kind=>geo.places.some(place=>place[0]===kind))
  return <div className="map-space" id="map">
    <section className={`map-box ${expanded?'expanded':''}`} aria-label={'نقشهٔ '+area.name}>
      <div className="map-canvas" dir="ltr" ref={container} onClick={()=>setMenu(false)}/>
      <div className="tools">
        <button onClick={()=>setExpanded(!expanded)} aria-label={expanded?'بستن تمام‌صفحه':'نقشهٔ تمام‌صفحه'}>{expanded?<X/>:<Expand/>}</button>
        <div><button aria-label="بزرگ‌نمایی" onClick={()=>api.current?.zoomIn()}><Plus/></button><button aria-label="کوچک‌نمایی" onClick={()=>api.current?.zoomOut()}><Minus/></button></div>
        <button aria-label="بازگشت به محدوده" onClick={()=>fitMap.current()}><LocateFixed/></button>
      </div>
      <div className="layers">
        <button className="layer-toggle" aria-expanded={menu} onClick={()=>setMenu(!menu)}><Layers size={20}/>لایه‌های نقشه{selected.length>0&&` (${selected.length.toLocaleString('fa')})`}<ChevronDown size={15}/></button>
        {menu&&<div className="layer-list">
          {area.id!==0&&<label><input type="checkbox" checked={nearby} onChange={()=>setNearby(!nearby)}/>نام محله‌های اطراف</label>}
          {available.map(kind=><label key={kind}><input type="checkbox" checked={selected.includes(kind)} onChange={()=>setSelected(selected.includes(kind)?selected.filter(value=>value!==kind):[...selected,kind])}/><i style={{background:palette[kind]}}/>{categories[kind]}</label>)}
          {!available.length&&<p>لایهٔ خدمات برای این محدوده موجود نیست.</p>}
          {selected.length>0&&<button onClick={()=>setSelected([])}>پاک کردن انتخاب‌ها</button>}
        </div>}
      </div>
      <div className="map-caption"><i className={!hasShape?'point':!geo.outline.length?'dashed':''}/>{!hasShape?'مرکز شهر':!geo.outline.length?'شعاع تحلیلی ۶۰۰ متر':geo.estate?'محدودهٔ مسکونی':area.id?'مرز محله':'مرز شهر'}</div>
      <a className="attribution" href="https://www.openstreetmap.org/copyright" dir="ltr" target="_blank" rel="noreferrer">© OpenStreetMap contributors</a>
      {failed&&<a className="map-warning" target="_blank" rel="noreferrer" href={`https://www.openstreetmap.org/#map=15/${geo.point[1]}/${geo.point[0]}`}>نقشهٔ پایه در دسترس نیست · مشاهده در OSM</a>}
    </section>
  </div>
}
