-- Add the owner-approved 100 TL soup to Beratzade's public menu.
-- The migration is scoped to the verified tenant and safe to apply once.
UPDATE product
SET name = 'Tavuk Suyu Çorbası',
    is_active = TRUE,
    price_cents = 10000,
    category = 'Çorba Çeşitleri'
WHERE tenant_id = 89
  AND lower(name) IN (lower('Tavuk Suyu Çorbası'), lower('Tavuk Suyu Corbasi'))
  AND EXISTS (
      SELECT 1 FROM tenant
      WHERE tenant.id = 89
        AND tenant.public_slug = 'beratzade-kebap-kahvalti-salonu'
  );

INSERT INTO product (
    tenant_id,
    is_active,
    name,
    price_cents,
    category,
    stock_alert_enabled,
    stock_qty,
    stock_alert_level
)
SELECT
    89,
    TRUE,
    'Tavuk Suyu Çorbası',
    10000,
    'Çorba Çeşitleri',
    FALSE,
    0,
    0
WHERE EXISTS (
    SELECT 1 FROM tenant
    WHERE tenant.id = 89
      AND tenant.public_slug = 'beratzade-kebap-kahvalti-salonu'
)
  AND NOT EXISTS (
      SELECT 1 FROM product
      WHERE product.tenant_id = 89
        AND lower(product.name) IN (lower('Tavuk Suyu Çorbası'), lower('Tavuk Suyu Corbasi'))
  );
