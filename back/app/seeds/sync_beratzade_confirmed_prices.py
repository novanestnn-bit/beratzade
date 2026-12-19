"""Idempotently apply the owner-approved Beratzade drink and soup prices."""

from __future__ import annotations

import argparse
import os

from sqlmodel import Session, select

from app import models
from app.db import engine
from app.seeds.beratzade_menu_images import menu_image_filename
from app.seeds.seed_beratzade_menu import (
    TENANT_ID,
    TENANT_NAME,
    TENANT_SLUG,
    normalize_name,
    validate_seed_environment,
)
from app.settings import settings


CATEGORY = "İçecek Çeşitleri"
SOUP_CATEGORY = "Çorba Çeşitleri"
# Prices are stored in kuruş. 1 TL entries are kept exactly as supplied.
APPROVED_ITEMS: tuple[tuple[str, int], ...] = (
    ("Beypazarı Maden Suyu (200 ml)", 2500),
    ("Doğanay Acılı Şalgam (300 ml)", 7000),
    ("Coca-Cola Cam Şişe", 8000),
    ("Coca-Cola (330 ml)", 8000),
    ("Coca-Cola Zero (330 ml)", 8000),
    ("Coca-Cola (1 L)", 10000),
    ("Pepsi (330 ml)", 8000),
    ("Fanta Portakal (330 ml)", 8000),
    ("Fanta (1 L)", 10000),
    ("Yedigün Portakal (250 ml)", 7000),
    ("Yedigün Portakal (330 ml)", 7000),
    ("Sprite (330 ml)", 7000),
    ("Lipton Ice Tea Limon (250 ml)", 7000),
    ("Lipton Ice Tea Limon (330 ml)", 7000),
    ("Lipton Ice Tea Çilek Aşkı (330 ml)", 7000),
    ("Lipton Ice Tea Ahududu (330 ml)", 7000),
    ("Lipton Ice Tea Mango ve Egzotik Meyve (330 ml)", 7000),
    ("Lipton Sparkling Limon ve Yuzu (330 ml)", 7000),
    ("Sırma Limonlu Soda", 3500),
    ("Sırma Elmalı Soda", 3500),
    ("Uludağ Limonata (Şişe 250 ml)", 100),
    ("Uludağ Limonata (1 L)", 100),
    ("Meyöz Karışık Meyve Nektarı (1 L)", 3000),
    ("Dimes Şeftali Nektarı (250 ml)", 8000),
    ("Dimes Vişne İçeceği (250 ml)", 8000),
    ("Su (500 ml)", 2500),
    ("Ayran", 5000),
    ("Acılı Ayran", 8000),
    ("Ekşi Ayran", 8000),
    ("Capri-Sun Multivitamin (200 ml)", 3500),
    ("Capri-Sun Mystic Dragon (200 ml)", 3500),
    ("Mercimek Çorbası", 10000),
    ("Tavuk Suyu Çorbası", 10000),
)

# Preserve the IDs of equivalent rows already on the menu.
LEGACY_ALIASES = {
    normalize_name("Doğanay Acılı Şalgam (300 ml)"): ("Doğanay Şalgam (Küçük)",),
    normalize_name("Ayran"): ("Bardak Ayran",),
    normalize_name("Capri-Sun Multivitamin (200 ml)"): ("Capri-Sun",),
}


def _validate_target() -> None:
    validate_seed_environment(
        production=settings.is_production,
        opt_in=os.environ.get("ALLOW_BERATZADE_MENU_IMPORT") == "1",
        production_opt_in=os.environ.get("ALLOW_BERATZADE_MENU_PRODUCTION_IMPORT") == "1",
        confirmed_tenant_id=(
            int(os.environ["BERATZADE_MENU_CONFIRM_TENANT_ID"])
            if os.environ.get("BERATZADE_MENU_CONFIRM_TENANT_ID", "").isdigit()
            else None
        ),
        database_host=engine.url.host,
        database_name=engine.url.database,
        tenant_ref=settings.local_dev_tenant_ref,
    )


def run(*, dry_run: bool = False) -> tuple[int, int]:
    _validate_target()
    created = updated = 0

    with Session(engine) as session:
        session.begin()
        try:
            tenant = session.get(models.Tenant, TENANT_ID)
            if (
                tenant is None
                or normalize_name(tenant.name) != normalize_name(TENANT_NAME)
                or tenant.public_slug != TENANT_SLUG
            ):
                raise RuntimeError("Expected Beratzade tenant 89 and its known slug; refusing import.")

            products = session.exec(
                select(models.Product).where(models.Product.tenant_id == TENANT_ID)
            ).all()
            by_name: dict[str, list[models.Product]] = {}
            for product in products:
                by_name.setdefault(normalize_name(product.name), []).append(product)

            for name, price_cents in APPROVED_ITEMS:
                canonical_key = normalize_name(name)
                candidates = list(by_name.get(canonical_key, []))
                for alias in LEGACY_ALIASES.get(canonical_key, ()):
                    candidates.extend(by_name.get(normalize_name(alias), []))
                candidates = list({product.id: product for product in candidates}.values())
                if len(candidates) > 1:
                    raise RuntimeError(f"Ambiguous Beratzade product mapping: {name!r}.")

                category = SOUP_CATEGORY if name in {"Mercimek Çorbası", "Tavuk Suyu Çorbası"} else CATEGORY
                if candidates:
                    product = candidates[0]
                    product.name = name
                    product.category = category
                    product.price_cents = price_cents
                    product.image_filename = menu_image_filename(name)
                    product.is_active = True
                    session.add(product)
                    updated += 1
                else:
                    product = models.Product(
                        tenant_id=TENANT_ID,
                        name=name,
                        category=category,
                        subcategory=None,
                        price_cents=price_cents,
                        description=None,
                        image_filename=menu_image_filename(name),
                        is_active=True,
                    )
                    session.add(product)
                    session.flush()
                    by_name.setdefault(canonical_key, []).append(product)
                    created += 1

            session.flush()
            if dry_run:
                session.rollback()
            else:
                session.commit()
        except Exception:
            session.rollback()
            raise

    print(
        f"Beratzade confirmed menu {'dry-run' if dry_run else 'import'}: "
        f"tenant={TENANT_ID}, items={len(APPROVED_ITEMS)}, created={created}, updated={updated}, "
        f"transaction={'rolled back' if dry_run else 'committed'}"
    )
    return created, updated


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Apply approved Beratzade drink and soup prices")
    parser.add_argument("--dry-run", action="store_true", help="roll back all changes after validation")
    run(dry_run=parser.parse_args().dry_run)
