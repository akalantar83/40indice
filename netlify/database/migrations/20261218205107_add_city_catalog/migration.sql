CREATE TABLE "cities" (
	"id" text PRIMARY KEY,
	"name" text NOT NULL,
	"province" text NOT NULL,
	"county" text NOT NULL,
	"geography" jsonb
);
