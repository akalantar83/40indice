CREATE TABLE "districts" (
	"id" integer PRIMARY KEY,
	"city" text NOT NULL,
	"name" text NOT NULL,
	"geography" jsonb NOT NULL
);
--> statement-breakpoint
CREATE INDEX "district_city" ON "districts" ("city");