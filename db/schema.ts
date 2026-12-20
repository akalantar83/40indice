import { integer, jsonb, pgTable, text, index } from 'drizzle-orm/pg-core'
import type { Geography } from '../src/lib/indicators'

export const cities = pgTable('cities', {
  id: text().primaryKey(),
  name: text().notNull(),
  province: text().notNull(),
  county: text().notNull(),
  geography: jsonb().$type<Geography>(),
})

export const districts = pgTable('districts', {
  id: integer().primaryKey(),
  city: text().notNull(),
  name: text().notNull(),
  geography: jsonb().$type<Geography>().notNull(),
}, (table) => [index('district_city').on(table.city)])
