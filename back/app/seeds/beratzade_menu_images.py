"""Product photo choices for the approved Beratzade menu."""

from __future__ import annotations

import re
import unicodedata


def _key(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


# One primary photo per sellable menu product; alternates remain in the static
# asset folder and are listed separately in its manifest.
PHOTO_BY_PRODUCT = {
    _key("Sigara Böreği (Adet)"): "sigara-boregi-1111.avif",
    _key("Muska Böreği (Adet)"): "muska-borek.webp",
    _key("Avcı Böreği (Adet)"): "avc-boregi.png",
    _key("Gözleme"): "gozleme1111.jpg",
    _key("Pankek"): "pankekbu.jpg",
    _key("Krep"): "krep11111.avif",
    _key("Poğaça"): "pogoca.jpg",
    _key("Simit"): "simit-orjinal.jpg",
    _key("Açma"): "acma.jpg",
    _key("Kaşarlı Tost"): "kasarl-tost.png",
    _key("Sucuklu Tost"): "sucuklu-tost.png",
    _key("Kavurmalı Tost"): "kavurmal-tost.png",
    _key("Hellimli Tost"): "hellimli-tost.png",
    _key("Sucuklu Kaşarlı Tost"): "sucuklu-kasarl-tost.png",
    _key("Sucuklu Kavurmalı Kaşarlı Tost"): "kavurmal-kasarl-sucuklu-tost.png",
    _key("Normal Sandviç"): "sandvic-tam.png",
    _key("Çeyrek Sandviç"): "ceyrek-sandvic.png",
    _key("Sade Menemen"): "sade-menemen.png",
    _key("Kaşarlı Menemen"): "kasarl-menemen.avif",
    _key("Sucuklu Menemen"): "sucuklu-kasarl-menemen.jpg",
    _key("Karışık Menemen"): "kar-s-k-menemen.png",
    _key("Sade Omlet"): "sade-omlet.png",
    _key("Kaşarlı Omlet"): "kasarl-omlet.png",
    _key("Sucuklu Omlet"): "sucuklu-omlet.png",
    _key("Kavurmalı Omlet"): "kavurmal-omlet.png",
    _key("Karışık Omlet"): "kar-s-k-omlet.png",
    _key("Sahanda Göz Yumurta"): "goz-yumurta.png",
    _key("Kahvaltı Tabağı"): "kahvalt-tabag.png",
    _key("Serpme Kahvaltı (Minimum 2 Kişilik)"): "serpme-kahvalt.png",
    _key("Adana Dürüm"): "adana-durum.png",
    _key("Urfa Dürüm"): "urfa-durum.png",
    _key("Ciğer Dürüm"): "ciger-durum.png",
    _key("Et Dürüm"): "et-durum.png",
    _key("Köfte Ekmek"): "izgara-kofte-sandvic-ziyafeti.png",
    _key("Adana Kebap Porsiyon"): "geleneksel-adana-kebab-tabag.png",
    _key("Urfa Kebap Porsiyon"): "urfa-kebab-ile-rustik-sofra.png",
    _key("Et Şiş Porsiyon"): "bak-r-tabakta-izgara-sis-ziyafeti.png",
    _key("Tavuk Şiş Porsiyon"): "izgara-tavuk-sis-ve-akdeniz-sofras.png",
    _key("Tavuk Kanat Porsiyon"): "turk-usulu-izgara-tavuk-kanatlar.png",
    _key("Tavuk Pirzola Porsiyon"): "tavuk-pirzola.png",
    _key("Köfte Porsiyon"): "izgarada-turk-kofte-tabag.png",
    _key("Ciğer Porsiyon"): "ciger-servis.png",
    _key("Tavuklu Pilav"): "tavuk-pilav.png",
    _key("Tavuk Fajita Dürüm"): "tavuk-fajita-duruo.png",
    _key("Kavurmalı Kaşarlı Dürüm"): "kavurmal-kasarl-durum.png",
    _key("Çıtır Tavuk"): "c-t-r-tavuk.png",
    _key("Viyana Usulü Tavuk Şnitzel"): "viyana-usulu-tavuk-sinitz.png",
    _key("Çıtır Peynir Çubukları"): "peynir-cubuklar.png",
    _key("Soğan Halkası"): "c-t-r-sogan-halkalar-ve-patates-tabag.png",
    _key("Patates Kroket"): "c-t-r-kroketler-ve-patates-tabag.png",
    _key("Hamburger"): "brger.png",
    _key("Fırın Sütlaç"): "f-st-kl-f-r-n-sutlac-close-up.png",
    _key("Taze Sıkılmış Portakal Suyu"): "portakal-suyu.jpg",
    _key("Küçük Çay"): "kucuk-cay.png",
    _key("Büyük Çay"): "buyuk-cay.png",
    _key("Nescafe"): "nescafe.png",
    _key("Oralet Çeşitleri"): "oralet-cesitleri.png",
    _key("Küçük Ayran"): "kucuk-ayran.jpg",
    _key("Ayran"): "buyuk-ayran.jpg",
    _key("Acılı Ayran"): "acili-ayran.jpg",
    _key("Ekşi Ayran"): "eksi-ayran.jpg",
    _key("Uludağ Limonata (Şişe 250 ml)"): "uludag-limonata.jpg",
    _key("Coca-Cola (330 ml)"): "coca-cola-kutu-330.jpg",
    _key("Pepsi (330 ml)"): "pepsi-330.jpg",
    _key("Coca-Cola (1 L)"): "coca-cola-1l.webp",
    _key("Fanta (1 L)"): "fanta-1l.jpg",
    _key("Doğanay Şalgam (Küçük)"): "doganay-salgam-acili.jpg",
    _key("Doğanay Acılı Şalgam (300 ml)"): "doganay-acili-salgam-300.jpg",
    _key("Capri-Sun"): "capri-sun-multivitamin.jpg",
    _key("Capri-Sun Multivitamin (200 ml)"): "capri-sun-multivitamin.jpg",
    _key("Bardak Ayran"): "buyuk-ayran.jpg",
    # Used automatically if the owner adds the confirmed-price product later.
    _key("Mercimek Çorbası"): "mercimek-corbasi.jpg",
    _key("Tavuk Suyu Çorbası"): "tavuk-suyu-corbasi.png",
    # Additional products visible in the owner's supplied beverage photos.
    _key("Beypazarı Maden Suyu (200 ml)"): "beypazari-karakoca-maden-suyu-200.png",
    _key("Doğanay Acılı Şalgam (300 ml)"): "doganay-acili-salgam-300.jpg",
    _key("Coca-Cola Cam Şişe"): "coca-cola-cam-sise.jpg",
    _key("Coca-Cola Zero (330 ml)"): "coca-cola-zero-330.jpg",
    _key("Fanta Portakal (330 ml)"): "fanta-portakal-kutu-330.jpg",
    _key("Lipton Ice Tea Limon (250 ml)"): "lipton-limon-250.jpg",
    _key("Lipton Ice Tea Limon (330 ml)"): "lipton-limon-330.webp",
    _key("Lipton Sparkling Limon ve Yuzu (330 ml)"): "lipton-sparkling-limon-yuzu-330.jpg",
    _key("Lipton Ice Tea Ahududu (330 ml)"): "lipton-ahududu-330.jpg",
    _key("Lipton Ice Tea Çilek Aşkı (330 ml)"): "lipton-cilek-330.jpg",
    _key("Lipton Ice Tea Mango ve Egzotik Meyve (330 ml)"): "lipton-mango-egzotik-330.jpg",
    _key("Lipton Ice Tea Mango (330 ml)"): "lipton-mango-330.jpg",
    _key("Yedigün Portakal (250 ml)"): "yedigun-portakal-250.jpg",
    _key("Yedigün Portakal (330 ml)"): "yedigun-portakal-330.jpg",
    _key("Sprite (330 ml)"): "sprite-limon-330.jpg",
    _key("Uludağ Limonata (1 L)"): "uludag-limonata-sise.webp",
    _key("Meyöz Karışık Meyve Nektarı (1 L)"): "meyoz-karisik-1l.jpg",
    _key("Sırma Limonlu Soda"): "sirma-limonlu-soda.jpg",
    _key("Sırma Elmalı Soda"): "sirma-elmali-soda.jpg",
    _key("Capri-Sun Multivitamin (200 ml)"): "capri-sun-multivitamin.jpg",
    _key("Capri-Sun Mystic Dragon (200 ml)"): "capri-sun-mystic-dragon.jpg",
    _key("Su (500 ml)"): "su-500ml.jpg",
    _key("Dimes Şeftali Nektarı (250 ml)"): "dimes-seftali-250.png",
    _key("Dimes Vişne İçeceği (250 ml)"): "dimes-visne-250.png",
}


def menu_image_filename(product_name: str) -> str | None:
    filename = PHOTO_BY_PRODUCT.get(_key(product_name))
    return f"menu-images/beratzade/{filename}" if filename else None
