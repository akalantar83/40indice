import { createServerFn } from '@tanstack/react-start'
import { eq, sql } from 'drizzle-orm'
import { cities, districts } from '../../db/schema'
import type { Point } from './indicators'

function cityKey(value:string) {
  if (typeof value !== 'string' || !/^(osm-)?\d{1,20}$/.test(value)) throw Error('Invalid city')
  return value
}

const parent = sql<string>`${districts.geography}->>'cityId'`

export const listCities = createServerFn({method:'GET'}).handler(async()=>{
  const {db} = await import('../../db')
  const counts = db.select({cityId:parent.as('city_id'),total:sql<number>`count(*)::int`.as('total')})
    .from(districts).groupBy(parent).as('counts')
  return db.select({id:cities.id,name:cities.name,province:cities.province,county:cities.county,
    count:sql<number>`coalesce(${counts.total},0)`}).from(cities).leftJoin(counts,eq(cities.id,counts.cityId))
})

export const listDistricts = createServerFn({method:'GET'}).validator(cityKey).handler(async({data})=>{
  const {db} = await import('../../db')
  return db.select({id:districts.id,name:districts.name,
    polygon:sql<boolean>`jsonb_array_length(${districts.geography}->'outline') > 0`,
    estate:sql<boolean>`${districts.geography} ? 'estate'`,
    point:sql<Point>`${districts.geography}->'point'`,
    region:sql<number|null>`(${districts.geography}->>'region')::int`,
  }).from(districts).where(eq(parent,data)).orderBy(districts.id)
})

export const getCity = createServerFn({method:'GET'}).validator(cityKey).handler(async({data})=>{
  const {db} = await import('../../db')
  const [city] = await db.select().from(cities).where(eq(cities.id,data)).limit(1)
  if (!city) throw Error('Missing city')
  return {id:0,city:city.name,name:city.name,geography:city.geography ? {...city.geography,cityId:city.id} : null}
})

export const getDistrict = createServerFn({method:'GET'}).validator((id:number)=>{
  if (!Number.isSafeInteger(id)||id<1) throw Error('Invalid district')
  return id
}).handler(async({data})=>{
  const {db} = await import('../../db')
  const [district] = await db.select().from(districts).where(eq(districts.id,data)).limit(1)
  if (!district) throw Error('Missing district')
  return district
})
