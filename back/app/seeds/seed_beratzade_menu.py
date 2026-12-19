"""Idempotently import the approved Beratzade menu into its tenant Product catalog.

This command requires explicit opt-in and tenant confirmation in production. It never deletes
products, alters scheduled availability, or touches other tenants. It activates
approved menu products, applies their reviewed static photo map, and inactivates
only known duplicate or non-sellable legacy headings while preserving history.
"""

from __future__ import annotations

import os
import re
import unicodedata
import argparse

from sqlmodel import Session, select, text

from app import models
from app.db import engine
from app.settings import settings
from app.seeds.beratzade_menu_images import menu_image_filename


TENANT_NAME = "Beratzade Kebap & Kahvaltı Salonu"
TENANT_ID = 89
TENANT_SLUG = "beratzade-kebap-kahvalti-salonu"
MENU = [
    # Category, name, price in kuruş, description
    ("Börekler & Hamur İşleri", "Sigara Böreği (Adet)", 2500, None),
    ("Börekler & Hamur İşleri", "Muska Böreği (Adet)", 3000, None),
    ("Börekler & Hamur İşleri", "Avcı Böreği (Adet)", 8000, None),
    ("Börekler & Hamur İşleri", "Gözleme", 17500, None),
    ("Börekler & Hamur İşleri", "Pankek", 10000, None),
    ("Börekler & Hamur İşleri", "Krep", 10000, None),
    ("Börekler & Hamur İşleri", "Poğaça", 3000, None),
    ("Börekler & Hamur İşleri", "Simit", 4000, None),
    ("Börekler & Hamur İşleri", "Açma", 4000, None),
    ("Tost Çeşitleri", "Kaşarlı Tost", 15000, "Yarım ekmek ile hazırlanır."),
    ("Tost Çeşitleri", "Sucuklu Tost", 15000, "Yarım ekmek ile hazırlanır."),
    ("Tost Çeşitleri", "Kavurmalı Tost", 20000, "Yarım ekmek ile hazırlanır."),
    ("Tost Çeşitleri", "Hellimli Tost", 15000, "Yarım ekmek ile hazırlanır."),
    ("Tost Çeşitleri", "Sucuklu Kaşarlı Tost", 20000, "Yarım ekmek ile hazırlanır."),
    ("Tost Çeşitleri", "Sucuklu Kavurmalı Kaşarlı Tost", 30000, "Yarım ekmek ile hazırlanır."),
    ("Beratzade Sandviç Menüsü", "Normal Sandviç", 10000, "Kendi sandviçini oluştur. 1 çeşit 100 TL; 2 çeşit 130 TL; sonraki her çeşit +30 TL. Kavurma +80 TL, eski kaşar +40 TL."),
    ("Beratzade Sandviç Menüsü", "Çeyrek Sandviç", 8000, "Kendi sandviçini oluştur. 1 çeşit 80 TL; 2 çeşit 95 TL; sonraki her çeşit +15 TL. Kavurma +40 TL, eski kaşar +20 TL."),
    ("Menemen Çeşitleri", "Sade Menemen", 20000, None),
    ("Menemen Çeşitleri", "Kaşarlı Menemen", 25000, None),
    ("Menemen Çeşitleri", "Sucuklu Menemen", 25000, None),
    ("Menemen Çeşitleri", "Karışık Menemen", 30000, None),
    ("Omlet & Sahanda Yumurta", "Sade Omlet", 20000, None),
    ("Omlet & Sahanda Yumurta", "Kaşarlı Omlet", 22500, None),
    ("Omlet & Sahanda Yumurta", "Sucuklu Omlet", 22500, None),
    ("Omlet & Sahanda Yumurta", "Kavurmalı Omlet", 27500, None),
    ("Omlet & Sahanda Yumurta", "Karışık Omlet", 35000, None),
    ("Omlet & Sahanda Yumurta", "Sahanda Göz Yumurta", 20000, None),
    ("Kahvaltı Tabağı", "Kahvaltı Tabağı", 45000, "Beyaz peynir, çeçil peyniri, kaşar peyniri, salatalık, domates, zeytin, bal, kaymak, haşlanmış yumurta, salam ve hindi füme."),
    ("Serpme Kahvaltı", "Serpme Kahvaltı (Minimum 2 Kişilik)", 140000, "Kahvaltılık çeşitleri: Beyaz peynir, çeçil peyniri, kaşar peyniri, rokfor peyniri, tereyağı, bal, çilek reçeli, kayısı reçeli, pastırma, kavurma, zeytin, domates, salatalık ve mevsim yeşillikleri. 2 çeşit sıcak dahildir: Kızarmış Hellim Peyniri ve Sigara Böreği. Kişi başı 1 seçim: Sade, Kaşarlı, Sucuklu veya Karışık Menemen; Sade, Kaşarlı, Sucuklu veya Karışık Omlet."),
    ("Izgara & Kebap Çeşitleri", "Adana Dürüm", 30000, None),
    ("Izgara & Kebap Çeşitleri", "Urfa Dürüm", 30000, None),
    ("Izgara & Kebap Çeşitleri", "Ciğer Dürüm", 28000, None),
    ("Izgara & Kebap Çeşitleri", "Et Dürüm", 37500, None),
    ("Izgara & Kebap Çeşitleri", "Köfte Ekmek", 25000, None),
    ("Izgara & Kebap Çeşitleri", "Adana Kebap Porsiyon", 45000, "Közlenmiş domates, közlenmiş biber, sumaklı soğan, lavaş, bulgur pilavı ve ezme eşliğinde servis edilir."),
    ("Izgara & Kebap Çeşitleri", "Urfa Kebap Porsiyon", 45000, "Közlenmiş domates, közlenmiş biber, sumaklı soğan, lavaş, bulgur pilavı ve ezme eşliğinde servis edilir."),
    ("Izgara & Kebap Çeşitleri", "Et Şiş Porsiyon", 45000, "Közlenmiş domates, közlenmiş biber, sumaklı soğan, lavaş, bulgur pilavı ve ezme eşliğinde servis edilir."),
    ("Izgara & Kebap Çeşitleri", "Tavuk Şiş Porsiyon", 30000, "Közlenmiş domates, közlenmiş biber, sumaklı soğan, lavaş, bulgur pilavı ve ezme eşliğinde servis edilir."),
    ("Izgara & Kebap Çeşitleri", "Tavuk Kanat Porsiyon", 35000, "Közlenmiş domates, közlenmiş biber, sumaklı soğan, lavaş, bulgur pilavı ve ezme eşliğinde servis edilir."),
    ("Izgara & Kebap Çeşitleri", "Tavuk Pirzola Porsiyon", 35000, "Közlenmiş domates, közlenmiş biber, sumaklı soğan, lavaş, bulgur pilavı ve ezme eşliğinde servis edilir."),
    ("Izgara & Kebap Çeşitleri", "Köfte Porsiyon", 40000, "Közlenmiş domates, közlenmiş biber, sumaklı soğan, lavaş, bulgur pilavı ve ezme eşliğinde servis edilir."),
    ("Izgara & Kebap Çeşitleri", "Ciğer Porsiyon", 40000, "Közlenmiş domates, közlenmiş biber, sumaklı soğan, lavaş, bulgur pilavı ve ezme eşliğinde servis edilir."),
    ("Pilav", "Tavuklu Pilav", 22000, None),
    ("Dürüm Çeşitleri", "Tavuk Fajita Dürüm", 25000, None),
    ("Dürüm Çeşitleri", "Kavurmalı Kaşarlı Dürüm", 40000, None),
    ("Aperatifler & Ara Sıcaklar", "Çıtır Tavuk", 20000, None),
    ("Aperatifler & Ara Sıcaklar", "Viyana Usulü Tavuk Şnitzel", 28000, None),
    ("Aperatifler & Ara Sıcaklar", "Çıtır Peynir Çubukları", 12500, None),
    ("Aperatifler & Ara Sıcaklar", "Soğan Halkası", 10000, None),
    ("Aperatifler & Ara Sıcaklar", "Patates Kroket", 10000, None),
    ("Hamburger", "Hamburger", 32500, None),
    ("Tatlılar", "Fırın Sütlaç", 15000, None),
    ("İçecek Çeşitleri", "Taze Sıkılmış Portakal Suyu", 15000, None),
    ("İçecek Çeşitleri", "Küçük Çay", 2500, None),
    ("İçecek Çeşitleri", "Büyük Çay", 4000, None),
    ("İçecek Çeşitleri", "Nescafe", 4000, None),
    ("İçecek Çeşitleri", "Oralet Çeşitleri", 3000, None),
    ("İçecek Çeşitleri", "Uludağ Limonata (Şişe 250 ml)", 100, None),
    ("İçecek Çeşitleri", "Coca-Cola (330 ml)", 8000, None),
    ("İçecek Çeşitleri", "Pepsi (330 ml)", 8000, None),
    ("İçecek Çeşitleri", "Ayran", 5000, None),
    ("İçecek Çeşitleri", "Küçük Ayran", 4000, None),
    ("İçecek Çeşitleri", "Coca-Cola (1 L)", 10000, None),
    ("İçecek Çeşitleri", "Fanta (1 L)", 10000, None),
    ("İçecek Çeşitleri", "Doğanay Acılı Şalgam (300 ml)", 7000, None),
    ("İçecek Çeşitleri", "Ekşi Ayran", 8000, None),
    ("İçecek Çeşitleri", "Acılı Ayran", 8000, None),
    ("İçecek Çeşitleri", "Naneli Ayran", 8000, None),
    ("İçecek Çeşitleri", "Capri-Sun Multivitamin (200 ml)", 3500, None),
    ("İçecek Çeşitleri", "Beypazarı Maden Suyu (200 ml)", 2500, None),
    ("İçecek Çeşitleri", "Coca-Cola Cam Şişe", 8000, None),
    ("İçecek Çeşitleri", "Coca-Cola Zero (330 ml)", 8000, None),
    ("İçecek Çeşitleri", "Fanta Portakal (330 ml)", 8000, None),
    ("İçecek Çeşitleri", "Yedigün Portakal (250 ml)", 7000, None),
    ("İçecek Çeşitleri", "Yedigün Portakal (330 ml)", 7000, None),
    ("İçecek Çeşitleri", "Sprite (330 ml)", 7000, None),
    ("İçecek Çeşitleri", "Lipton Ice Tea Limon (250 ml)", 7000, None),
    ("İçecek Çeşitleri", "Lipton Ice Tea Limon (330 ml)", 7000, None),
    ("İçecek Çeşitleri", "Lipton Ice Tea Çilek Aşkı (330 ml)", 7000, None),
    ("İçecek Çeşitleri", "Lipton Ice Tea Ahududu (330 ml)", 7000, None),
    ("İçecek Çeşitleri", "Lipton Ice Tea Mango ve Egzotik Meyve (330 ml)", 7000, None),
    ("İçecek Çeşitleri", "Lipton Sparkling Limon ve Yuzu (330 ml)", 7000, None),
    ("İçecek Çeşitleri", "Sırma Limonlu Soda", 3500, None),
    ("İçecek Çeşitleri", "Sırma Elmalı Soda", 3500, None),
    ("İçecek Çeşitleri", "Uludağ Limonata (1 L)", 100, None),
    ("İçecek Çeşitleri", "Meyöz Karışık Meyve Nektarı (1 L)", 3000, None),
    ("İçecek Çeşitleri", "Dimes Şeftali Nektarı (250 ml)", 8000, None),
    ("İçecek Çeşitleri", "Dimes Vişne İçeceği (250 ml)", 8000, None),
    ("İçecek Çeşitleri", "Su (500 ml)", 2500, None),
    ("İçecek Çeşitleri", "Capri-Sun Mystic Dragon (200 ml)", 3500, None),
    ("Çorba Çeşitleri", "Mercimek Çorbası", 10000, None),
    ("Çorba Çeşitleri", "Tavuk Suyu Çorbası", 10000, None),
]

CATEGORIES = [
    "Börekler & Hamur İşleri", "Tost Çeşitleri", "Beratzade Sandviç Menüsü",
    "Menemen Çeşitleri", "Omlet & Sahanda Yumurta", "Kahvaltı Tabağı",
    "Serpme Kahvaltı", "Izgara & Kebap Çeşitleri", "Pilav", "Dürüm Çeşitleri",
    "Aperatifler & Ara Sıcaklar", "Hamburger", "Günlük Sulu Yemekler",
    "Tatlılar", "İçecek Çeşitleri", "Çorba Çeşitleri",
]

SUBCATEGORIES = {
    "Beratzade Sandviç Menüsü": ["Normal Sandviç", "Çeyrek Sandviç"],
    "Izgara & Kebap Çeşitleri": ["Dürümler & Ekmek Arası", "Porsiyonlar"],
}


def menu_subcategory(category: str, name: str) -> str | None:
    if category == "Beratzade Sandviç Menüsü":
        return name
    if category == "Izgara & Kebap Çeşitleri":
        return "Porsiyonlar" if name.endswith("Porsiyon") else "Dürümler & Ekmek Arası"
    return None


LEGACY_NAME_ALIASES = {
    normalize_name("Adana Kebap Porsiyon"): ("Adana Kebap Servis",),
    normalize_name("Et Şiş Porsiyon"): ("Et Şiş Servis",),
    normalize_name("Tavuk Şiş Porsiyon"): ("Tavuk Şiş Servis",),
    normalize_name("Tavuk Kanat Porsiyon"): ("Tavuk Kanat Servis",),
    normalize_name("Tavuk Pirzola Porsiyon"): ("Tavuk Pirzola Servis",),
    normalize_name("Köfte Porsiyon"): ("Köfte Servis",),
    normalize_name("Ciğer Porsiyon"): ("Ciğer Servis",),
}


def normalize_name(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def _menu_product_id_map() -> dict[str, int]:
    """Known menu rows whose established identity takes precedence over name matching."""
    return {
        normalize_name("Urfa Kebap Porsiyon"): 613,
        normalize_name("Fırın Sütlaç"): 621,
    }


def _ensure_beratzade_tenant(
    session: Session, *, advance_id_sequence: bool = True
) -> models.Tenant:
    """Use the existing restaurant or recreate its known identity in a truly empty DB."""
    tenant = session.get(models.Tenant, TENANT_ID)
    if tenant is not None:
        if normalize_name(tenant.name) != normalize_name(TENANT_NAME):
            raise RuntimeError(
                f"Expected tenant {TENANT_ID} to be the Beratzade restaurant; refusing import."
            )
        if tenant.public_slug not in (None, "", TENANT_SLUG):
            raise RuntimeError(
                f"Tenant {TENANT_ID} has a different public slug; refusing to change existing links."
            )
        slug_owner = session.exec(
            select(models.Tenant.id).where(
                models.Tenant.public_slug == TENANT_SLUG,
                models.Tenant.id != TENANT_ID,
            )
        ).first()
        if slug_owner is not None:
            raise RuntimeError("Beratzade public slug is already assigned; refusing import.")
        tenant.public_slug = TENANT_SLUG
        return tenant

    existing_tenant = session.exec(select(models.Tenant).limit(1)).first()
    if existing_tenant is not None:
        raise RuntimeError(
            f"Tenant {TENANT_ID} is missing but tenant {existing_tenant.id} exists; "
            "refusing to create a second tenant during recovery."
        )

    slug_owner = session.exec(
        select(models.Tenant.id).where(models.Tenant.public_slug == TENANT_SLUG)
    ).first()
    if slug_owner is not None:
        raise RuntimeError("Beratzade public slug is already assigned; refusing import.")

    tenant = models.Tenant(id=TENANT_ID, name=TENANT_NAME, public_slug=TENANT_SLUG)
    session.add(tenant)
    session.flush()
    # Explicitly restoring ID 89 must advance the SERIAL sequence for later tenants.
    if advance_id_sequence:
        session.exec(text(
            "SELECT setval(pg_get_serial_sequence('tenant', 'id'), "
            "(SELECT MAX(id) FROM tenant), true)"
        ))
    return tenant


def _deactivate_known_legacy_rows(session: Session, tenant_id: int) -> int:
    """Preserve history while removing the known duplicate and headings from sale."""
    expected = {
        612: normalize_name("Urfa Kebap Servis"),
        604: normalize_name("günlük taze çorba"),
        620: normalize_name("Günlük Sulu Yemekler"),
    }
    changed = 0
    for product_id, expected_name in expected.items():
        product = session.get(models.Product, product_id)
        if product is None or product.tenant_id != tenant_id:
            continue
        if normalize_name(product.name) != expected_name:
            raise RuntimeError(
                f"Refusing to change tenant {tenant_id} product {product_id}: "
                "its name does not match the approved legacy mapping."
            )
        if product.is_active:
            product.is_active = False
            session.add(product)
            changed += 1
    return changed


def validate_seed_environment(
    *,
    production: bool,
    opt_in: bool,
    production_opt_in: bool = False,
    confirmed_tenant_id: int | None = None,
    database_host: str | None,
    database_name: str | None,
    tenant_ref: str,
) -> None:
    if production:
        if not production_opt_in or confirmed_tenant_id != TENANT_ID:
            raise RuntimeError(
                "production import requires ALLOW_BERATZADE_MENU_PRODUCTION_IMPORT=1 "
                "and BERATZADE_MENU_CONFIRM_TENANT_ID=89."
            )
        if not database_host or not database_name:
            raise RuntimeError("Refusing production import without a configured database target.")
        if not database_host.lower().endswith(".neon.tech"):
            raise RuntimeError("Refusing production import: database host is not a Neon endpoint.")
        return
    if not opt_in:
        raise RuntimeError("Set ALLOW_BERATZADE_MENU_IMPORT=1 to explicitly run this local import.")
    if database_host != "db" or database_name != "pos":
        raise RuntimeError("Refusing import: expected the local Docker pos database.")
    if normalize_name(tenant_ref) != normalize_name("beratzade-kebap-kahvalti-salonu"):
        raise RuntimeError("LOCAL_DEV_TENANT_REF must identify the Beratzade public slug.")


def run(*, dry_run: bool = False) -> None:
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
    with Session(engine) as session:
        tenant = _ensure_beratzade_tenant(
            session, advance_id_sequence=not dry_run
        )
        tenant.custom_subcategories = {
            category: SUBCATEGORIES.get(category, []) for category in CATEGORIES
        }
        session.add(tenant)

        products = session.exec(
            select(models.Product).where(models.Product.tenant_id == tenant.id)
        ).all()
        by_name: dict[str, list[models.Product]] = {}
        for product in products:
            by_name.setdefault(normalize_name(product.name), []).append(product)

        menu_names = {normalize_name(name) for _, name, _, _ in MENU}
        product_id_map = _menu_product_id_map()
        for menu_product in session.exec(
            select(models.TenantProduct).where(models.TenantProduct.tenant_id == tenant.id)
        ).all():
            key = normalize_name(menu_product.name)
            if key not in menu_names:
                continue
            if menu_product.product_id is None:
                raise RuntimeError(
                    f"Menu import stopped: existing menu item {menu_product.name!r} has no linked Product row."
                )
            linked_product = session.get(models.Product, menu_product.product_id)
            if linked_product is None or linked_product.tenant_id != tenant.id:
                raise RuntimeError(
                    f"Menu import stopped: existing menu item {menu_product.name!r} has an invalid Product link."
                )
            key_products = by_name.setdefault(key, [])
            if not any(product.id == linked_product.id for product in key_products):
                key_products.append(linked_product)

        created = updated = 0
        for category, name, price_cents, description in MENU:
            key = normalize_name(name)
            preferred_id = product_id_map.get(key)
            if preferred_id is not None:
                preferred = session.get(models.Product, preferred_id)
                if preferred is not None and preferred.tenant_id != tenant.id:
                    raise RuntimeError(
                        f"Expected approved product ID {preferred_id} for {name!r} in tenant {tenant.id}."
                    )
                matches = [preferred] if preferred is not None else list(by_name.get(key, []))
                if preferred is None:
                    for alias in LEGACY_NAME_ALIASES.get(key, ()):
                        matches.extend(by_name.get(normalize_name(alias), []))
                    matches = list({product.id: product for product in matches}.values())
            else:
                matches = list(by_name.get(key, []))
                for alias in LEGACY_NAME_ALIASES.get(key, ()):
                    matches.extend(by_name.get(normalize_name(alias), []))
                matches = list({product.id: product for product in matches}.values())
            if len(matches) > 1:
                raise RuntimeError(
                    f"Ambiguous product mapping for {name!r}: "
                    f"{', '.join(str(product.id) for product in matches)}."
                )
            if matches:
                product = matches[0]
                # Keep identity, stock and scheduled availability; the approved
                # photo manifest is authoritative for the Beratzade menu assets.
                product.name = name
                product.category = category
                product.subcategory = menu_subcategory(category, name)
                product.price_cents = price_cents
                product.description = description
                product.image_filename = menu_image_filename(name)
                product.is_active = True
                session.add(product)
                updated += 1
            else:
                product = models.Product(
                    tenant_id=tenant.id,
                    name=name,
                    category=category,
                    subcategory=menu_subcategory(category, name),
                    price_cents=price_cents,
                    description=description,
                    image_filename=menu_image_filename(name),
                    is_active=True,
                )
                session.add(product)
                by_name[key] = [product]
                created += 1

        session.flush()
        fillings = [
            "Kaşar", "Hindi salam", "Macar salam", "Eski kaşar", "Çeçil peyniri",
            "Zeytin salatası", "Yeşil biber", "Yumurta", "Beyaz peynir",
            "Salatalık", "Domates", "Patates kızartması", "Kavurma",
        ]
        for product_name, second_delta, extra_delta, kavurma_delta, eski_kasar_delta in (
            ("Normal Sandviç", 3000, 3000, 8000, 4000),
            ("Çeyrek Sandviç", 1500, 1500, 4000, 2000),
        ):
            product = by_name[normalize_name(product_name)][0]
            question = session.exec(
                select(models.ProductQuestion).where(
                    models.ProductQuestion.tenant_id == tenant.id,
                    models.ProductQuestion.product_id == product.id,
                    models.ProductQuestion.label == "Sandviç malzemeleri",
                )
            ).first()
            options = {
                "choices": fillings,
                "multi": True,
                "pricing": {
                    "type": "item_count",
                    "included": 1,
                    "second_item_delta_cents": second_delta,
                    "additional_item_delta_cents": extra_delta,
                    "choice_surcharges_cents": {
                        "Kavurma": kavurma_delta,
                        "Eski kaşar": eski_kasar_delta,
                    },
                },
            }
            if question is None:
                session.add(models.ProductQuestion(
                    tenant_id=tenant.id,
                    product_id=product.id,
                    type=models.ProductQuestionType.choice,
                    label="Sandviç malzemeleri",
                    options=options,
                    sort_order=0,
                    required=True,
                ))
            else:
                question.type = models.ProductQuestionType.choice
                question.options = options
                question.required = True
                session.add(question)

        serpme = by_name[normalize_name("Serpme Kahvaltı (Minimum 2 Kişilik)")][0]
        serpme_questions = [
            (
                "Kişi sayısı",
                {"min": 2, "max": 99},
                0,
            ),
            (
                "Ara sıcak seçimi (2 çeşit dahildir)",
                {
                    "choices": ["Kızarmış Hellim Peyniri", "Sigara Böreği"],
                    "multi": True,
                    "min_choices": 2,
                    "max_choices": 2,
                },
                1,
            ),
            (
                "Kişi başı ana sıcak seçimi",
                {
                    "choices": [
                        "Sade Menemen", "Kaşarlı Menemen", "Sucuklu Menemen", "Karışık Menemen",
                        "Sade Omlet", "Kaşarlı Omlet", "Sucuklu Omlet", "Karışık Omlet",
                    ],
                    "multi": True,
                    "per_person": True,
                    "selection_count_question_label": "Kişi sayısı",
                },
                2,
            ),
        ]
        for label, options, sort_order in serpme_questions:
            question = session.exec(
                select(models.ProductQuestion).where(
                    models.ProductQuestion.tenant_id == tenant.id,
                    models.ProductQuestion.product_id == serpme.id,
                    models.ProductQuestion.label == label,
                )
            ).first()
            if question is None:
                session.add(models.ProductQuestion(
                    tenant_id=tenant.id,
                    product_id=serpme.id,
                    type=(
                        models.ProductQuestionType.scale
                        if label == "Kişi sayısı"
                        else models.ProductQuestionType.choice
                    ),
                    label=label,
                    options=options,
                    sort_order=sort_order,
                    required=True,
                ))
            else:
                question.type = (
                    models.ProductQuestionType.scale
                    if label == "Kişi sayısı"
                    else models.ProductQuestionType.choice
                )
                question.options = options
                question.sort_order = sort_order
                question.required = True
                session.add(question)
        deactivated = _deactivate_known_legacy_rows(session, tenant.id)
        if dry_run:
            session.flush()
            session.rollback()
            print(
                f"Dry run rolled back: tenant={tenant.id}, would_create={created}, "
                f"would_update={updated}, legacy_rows_to_deactivate={deactivated}, "
                f"listed_items={len(MENU)}, categories={len(CATEGORIES)}"
            )
        else:
            session.commit()
            print(
                f"Beratzade menu import: tenant={tenant.id}, created={created}, "
                f"updated={updated}, deactivated_legacy={deactivated}, "
                f"listed_items={len(MENU)}, categories={len(CATEGORIES)}"
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Import the approved Beratzade menu")
    parser.add_argument(
        "--dry-run", action="store_true",
        help="apply inside a transaction and roll it back after validating the import",
    )
    run(dry_run=parser.parse_args().dry_run)
