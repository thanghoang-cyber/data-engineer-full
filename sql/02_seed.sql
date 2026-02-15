-- Beispieldaten für public.sales (optional, für Tests/Demos)

INSERT INTO public.sales (product_id, amount, sold_at, region)
VALUES
    (101, 99.50, '2025-01-15 10:00:00+01', 'EU'),
    (102, 149.00, '2025-01-15 11:30:00+01', 'US'),
    (103, 49.99, '2025-01-16 09:00:00+01', 'EU'),
    (101, 199.00, '2025-01-16 14:00:00+01', 'EU'),
    (104, 299.99, '2025-01-17 08:00:00+01', 'APAC')
ON CONFLICT DO NOTHING;
