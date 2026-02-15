-- Source DB (A): Schema für Data Engineering Full Project
-- Wird beim ersten Start von PostgreSQL aus docker-entrypoint-initdb.d ausgeführt.

CREATE TABLE IF NOT EXISTS public.sales (
    id          SERIAL PRIMARY KEY,
    product_id  INTEGER NOT NULL,
    amount      NUMERIC(12,2) NOT NULL,
    sold_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    region      VARCHAR(50),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_sales_sold_at ON public.sales (sold_at);
CREATE INDEX IF NOT EXISTS idx_sales_region ON public.sales (region);

COMMENT ON TABLE public.sales IS 'Beispiel-Quelltabelle für ETL nach ADLS Gen2';
