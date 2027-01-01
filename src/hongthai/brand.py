"""對外名稱。新站驗收後才改 SITE_BRAND，並跑 python tools/brand_readme.py。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Brand:
    names: dict[str, str]
    native: str
    address: str
    meaning: str
    screenshot_prefix: str

    @property
    def user_agent(self) -> str:
        return f"{self.names['en'].lower()}/0.1 (+https://github.com/Duadoapp/hongthai)"


BRANDS = {
    "hongthai": Brand(
        dict.fromkeys(("zh-TW", "zh-HK", "zh-CN", "en"), "HongThai"),
        "風颱",
        "duado.app/hongthai",
        '"typhoon" in Taiwanese',
        "",
    ),
    "hsingyun": Brand(
        {"zh-TW": "行雲", "zh-HK": "行雲", "zh-CN": "行云", "en": "Hsingyun"},
        "行雲",
        "hsingyun.com",
        '"moving clouds" in Chinese',
        "hsingyun-",
    ),
}

SITE_BRAND = "hongthai"
BRAND = BRANDS[SITE_BRAND]


def render_readme(text: str, brand: Brand = BRAND) -> str:
    """只換產品名稱、英文由來、截圖與公開網址，保留 repo、徽章及資料源頭。"""
    for old in BRANDS.values():
        if old == brand:
            continue
        for filename in ("overview.png", "mobile.png"):
            text = text.replace(
                f"docs/readme/{old.screenshot_prefix}{filename}",
                f"docs/readme/{brand.screenshot_prefix}{filename}",
            )
        text = (
            text.replace(old.address, brand.address)
            .replace(f"{old.native}, {old.meaning}", f"{brand.native}, {brand.meaning}")
            .replace(f"{old.names['en']} {old.native}", f"{brand.names['en']} {brand.native}")
            .replace(old.names["en"], brand.names["en"])
        )
    return text
