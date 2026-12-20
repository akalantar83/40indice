import type { Config } from 'drizzle-kit'

export default {
  dialect: 'postgresql',
  schema: './db/schema.ts',
  out: 'netlify/database/migrations',
} satisfies Config
