from pathlib import Path

from app.public_tenant_menu import (
    beratzade_product_image_fallback,
    beratzade_menu_category_description,
    beratzade_menu_category_names,
    group_products_into_category_tree,
)
from app.seeds.beratzade_menu_images import PHOTO_BY_PRODUCT, menu_image_filename


def test_beratzade_menu_exposes_the_same_sixteen_categories_even_when_empty():
    names = beratzade_menu_category_names()
    assert len(names) == 16
    tree = group_products_into_category_tree([], {name: [] for name in names})
    assert [category["name"] for category in tree] == names
    assert all(category["products"] == [] and category["subcategories"] == [] for category in tree)


def test_daily_meal_category_notes_match_the_approved_menu_and_other_categories_stay_blank():
    meals = beratzade_menu_category_description("Günlük Sulu Yemekler")
    soups = beratzade_menu_category_description("Çorba Çeşitleri")
    assert meals == (
        "Her gün taze hazırlanan 5-6 çeşit sulu yemek. Günün yemekleri günlük olarak "
        "değişir. Çeşitler ve fiyatlar günlük menüde belirtilir."
    )
    assert soups == "Günün taze çorbaları değişiklik gösterir."
    assert beratzade_menu_category_description("Pilav") is None


def test_approved_beverage_and_lentil_soup_images_resolve_from_static_assets():
    assert beratzade_product_image_fallback(89, "Coca-Cola (330 ml)") == (
        "/menu-images/beratzade/coca-cola-kutu-330.jpg"
    )
    assert beratzade_product_image_fallback(89, "Pepsi (330 ml)") == (
        "/menu-images/beratzade/pepsi-330.jpg"
    )
    assert beratzade_product_image_fallback(89, "Mercimek Çorbası") == (
        "/menu-images/beratzade/mercimek-corbasi.jpg"
    )
    assert beratzade_product_image_fallback(1, "Coca-Cola (330 ml)") is None
    assert menu_image_filename("Mercimek Çorbası") == "menu-images/beratzade/mercimek-corbasi.jpg"
    assert beratzade_product_image_fallback(89, "Tavuk Suyu Çorbası") == (
        "/menu-images/beratzade/tavuk-suyu-corbasi.png"
    )
    assert menu_image_filename("Tavuk Suyu Çorbası") == "menu-images/beratzade/tavuk-suyu-corbasi.png"


def test_every_beratzade_image_mapping_has_a_bundled_static_file():
    image_root = Path(__file__).resolve().parents[2] / "front" / "public" / "menu-images" / "beratzade"
    missing = sorted(set(PHOTO_BY_PRODUCT.values()) - {path.name for path in image_root.iterdir()})
    assert missing == []
