"""Read-only verification of the restored Beratzade tenant and menu."""

from __future__ import annotations

import json
from pathlib import Path

from sqlmodel import Session, select

from app import models
from app.db import engine
from app.seeds.beratzade_menu_images import menu_image_filename
from app.seeds.seed_beratzade_menu import CATEGORIES, MENU, TENANT_ID, TENANT_NAME, TENANT_SLUG, normalize_name


def run() -> dict[str, int | bool]:
    image_root = Path(__file__).resolve().parents[3] / "front" / "public" / "menu-images" / "beratzade"
    with Session(engine) as session:
        tenant = session.get(models.Tenant, TENANT_ID)
        if tenant is None:
            raise RuntimeError("Beratzade tenant 89 is missing.")
        if normalize_name(tenant.name) != normalize_name(TENANT_NAME):
            raise RuntimeError("Tenant 89 name does not match Beratzade.")
        if tenant.public_slug != TENANT_SLUG:
            raise RuntimeError("Beratzade public slug does not match the expected value.")

        products = session.exec(
            select(models.Product).where(models.Product.tenant_id == TENANT_ID)
        ).all()
        by_name: dict[str, list[models.Product]] = {}
        for product in products:
            by_name.setdefault(normalize_name(product.name), []).append(product)

        missing_products: list[str] = []
        mismatches: list[str] = []
        mapped_images = 0
        missing_images: list[str] = []
        for category, name, price_cents, description in MENU:
            matches = by_name.get(normalize_name(name), [])
            if len(matches) != 1:
                missing_products.append(name)
                continue
            product = matches[0]
            if (
                product.category != category
                or product.price_cents != price_cents
                or product.description != description
                or product.image_filename != menu_image_filename(name)
            ):
                mismatches.append(name)
            expected_image = menu_image_filename(name)
            if expected_image:
                mapped_images += 1
                filename = expected_image.removeprefix("menu-images/beratzade/")
                if not (image_root / filename).is_file():
                    missing_images.append(filename)

        custom_categories = tenant.custom_subcategories or {}
        categories_match = len(custom_categories) == len(CATEGORIES) and set(custom_categories) == set(CATEGORIES)
        demo_products = [p.name for p in products if "DEMO" in p.name.upper()]

        report: dict[str, int | bool] = {
            "tenant_id": tenant.id == TENANT_ID,
            "slug_matches": tenant.public_slug == TENANT_SLUG,
            "product_count": len(products),
            "products_match": not missing_products and not mismatches and len(products) == len(MENU),
            "category_count": len(custom_categories),
            "categories_match": categories_match,
            "mapped_images": mapped_images,
            "image_files_present": not missing_images,
            "demo_products": len(demo_products),
            "prices_descriptions_and_images_match": not mismatches,
        }
        print(json.dumps(report, ensure_ascii=False, sort_keys=True))
        if (
            not report["tenant_id"]
            or not report["slug_matches"]
            or not report["products_match"]
            or not report["categories_match"]
            or not report["image_files_present"]
            or report["demo_products"] != 0
            or report["mapped_images"] != sum(
                menu_image_filename(name) is not None for _category, name, _price, _description in MENU
            )
        ):
            raise RuntimeError(
                f"Menu verification failed; missing_products={len(missing_products)}, "
                f"product_mismatches={len(mismatches)}, missing_images={len(missing_images)}, "
                f"demo_products={len(demo_products)}."
            )
        return report


if __name__ == "__main__":
    run()
