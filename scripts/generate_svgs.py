#!/usr/bin/env python3
"""Generate every profile section as an animated SVG (dark + light), from live GitHub data.

Standard library only. Runs daily in GitHub Actions with GITHUB_TOKEN.
Static inputs live in assets/data/: icons.json (simple-icons paths) and portrait.json (pixel grid).
"""
import base64
import datetime as dt
import html
import json
import os
import pathlib
import re
import urllib.request

USER = "byluckyy17"
NAME = "LUCKY"
TAGLINE = "Web & mobile developer"
LOCATION = "Indonesia"
# Isi nilai yang kosong untuk menampilkan ikon sosial tersebut.
# ---- Konfigurasi sosial: isi username/link di bawah.
# Kosongkan ("") untuk menyembunyikan ikon tersebut sepenuhnya.
PORTFOLIO_URL = "https://luckyu.my.id/"  # isi/kosongkan (""), tampil otomatis jika terisi
SOCIAL_LINKS = {
    "github": "https://github.com/byluckyy17",
    "instagram": "",   # contoh: "https://www.instagram.com/username"
    "linkedin": "",    # contoh: "https://www.linkedin.com/in/username"
    "email": "",       # contoh: "mailto:nama@email.com"
    "portfolio": PORTFOLIO_URL,
}
SOCIAL_META = [  # (key, label, icon key). Tidak perlu diubah.
    ("github", "GitHub", "github"),
    ("instagram", "Instagram", "instagram"),
    ("linkedin", "LinkedIn", "linkedin"),
    ("email", "Email", "gmail"),
    ("portfolio", "Portfolio", "globe"),
]

CHAR_W = 9.0      # lebar karakter monospace 15px (perkiraan 0.6em)
RIGHT_CW = 7.8    # lebar karakter monospace 13px

# ---- Proyek yang ditampilkan (urutan = urutan tampil). Ganti di sini kalau mau.
FEATURED_REPOS = ["SakuSales", "Patungin", "Fintrack", "Cemiloo"]
# Cadangan jika salah satu di atas tidak ditemukan atau tidak bisa diakses.
FALLBACK_REPOS = ["luckyu.dev", "attendance-system"]

# ---- Efek header & status (ubah di sini)
TYPING_PHRASES = [
    "Web & Mobile Developer",
    "Next.js & Flutter Enthusiast",
    "Building apps from Indonesia",
]
CURRENT_PROJECT = "SakuSales"
TYPE_WINDOW = 4.0    # detik tampil per frasa
TYPE_STEP = 0.09     # detik per huruf saat mengetik
TYPE_CHAR_W = 13.2   # lebar huruf monospace 22px

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = ASSETS / "data"
TOKEN = os.environ.get("GITHUB_TOKEN", "")

MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

THEMES = {
    "dark": dict(
        bg="#0d1117", border="#30363d", text="#e6edf3", muted="#8b949e",
        empty="#161b22", accent="#60a5fa",
        ramp=["#1e3a8a", "#2563eb", "#3b82f6", "#60a5fa", "#bfdbfe"],
        portrait=["#060c1e", "#14284f", "#2563eb", "#60a5fa", "#dbeafe"],
    ),
    "light": dict(
        bg="#ffffff", border="#d0d7de", text="#0b1f3a", muted="#57606a",
        empty="#e6eefb", accent="#1d4ed8",
        ramp=["#93c5fd", "#3b82f6", "#2563eb", "#1d4ed8", "#1e3a8a"],
        portrait=["#0b1f3a", "#1e3a8a", "#2563eb", "#60a5fa", "#dbeafe"],
    ),
}

for _k, _v in THEMES.items():
    _v["name"] = _k

# Warna khusus per ikon (dark, light). Ikon lain memakai warna palet biru.
ICON_COLORS = {
    "Vercel": {"dark": "#FFFFFF", "light": "#000000"},
    "Nuxt.js": {"dark": "#00DC82", "light": "#00DC82"},
}

# Official language logos (Simple Icons, CC0). Shown next to the language name
# on project cards; languages missing here fall back to a plain accent dot.
LANG_ICONS = {
    'Dart': {"hex": '#0175C2', "d": 'M4.105 4.105S9.158 1.58 11.684.316a3.079 3.079 0 0 1 1.481-.315c.766.047 1.677.788 1.677.788L24 9.948v9.789h-4.263V24H9.789l-9-9C.303 14.5 0 13.795 0 13.105c0-.319.18-.818.316-1.105l3.789-7.895zm.679.679v11.787c.002.543.021 1.024.498 1.508L10.204 23h8.533v-4.263L4.784 4.784zm12.055-.678c-.899-.896-1.809-1.78-2.74-2.643-.302-.267-.567-.468-1.07-.462-.37.014-.87.195-.87.195L6.341 4.105l10.498.001z'},
    'TypeScript': {"hex": '#3178C6', "d": 'M1.125 0C.502 0 0 .502 0 1.125v21.75C0 23.498.502 24 1.125 24h21.75c.623 0 1.125-.502 1.125-1.125V1.125C24 .502 23.498 0 22.875 0zm17.363 9.75c.612 0 1.154.037 1.627.111a6.38 6.38 0 0 1 1.306.34v2.458a3.95 3.95 0 0 0-.643-.361 5.093 5.093 0 0 0-.717-.26 5.453 5.453 0 0 0-1.426-.2c-.3 0-.573.028-.819.086a2.1 2.1 0 0 0-.623.242c-.17.104-.3.229-.393.374a.888.888 0 0 0-.14.49c0 .196.053.373.156.529.104.156.252.304.443.444s.423.276.696.41c.273.135.582.274.926.416.47.197.892.407 1.266.628.374.222.695.473.963.753.268.279.472.598.614.957.142.359.214.776.214 1.253 0 .657-.125 1.21-.373 1.656a3.033 3.033 0 0 1-1.012 1.085 4.38 4.38 0 0 1-1.487.596c-.566.12-1.163.18-1.79.18a9.916 9.916 0 0 1-1.84-.164 5.544 5.544 0 0 1-1.512-.493v-2.63a5.033 5.033 0 0 0 3.237 1.2c.333 0 .624-.03.872-.09.249-.06.456-.144.623-.25.166-.108.29-.234.373-.38a1.023 1.023 0 0 0-.074-1.089 2.12 2.12 0 0 0-.537-.5 5.597 5.597 0 0 0-.807-.444 27.72 27.72 0 0 0-1.007-.436c-.918-.383-1.602-.852-2.053-1.405-.45-.553-.676-1.222-.676-2.005 0-.614.123-1.141.369-1.582.246-.441.58-.804 1.004-1.089a4.494 4.494 0 0 1 1.47-.629 7.536 7.536 0 0 1 1.77-.201zm-15.113.188h9.563v2.166H9.506v9.646H6.789v-9.646H3.375z'},
    'JavaScript': {"hex": '#F7DF1E', "d": 'M0 0h24v24H0V0zm22.034 18.276c-.175-1.095-.888-2.015-3.003-2.873-.736-.345-1.554-.585-1.797-1.14-.091-.33-.105-.51-.046-.705.15-.646.915-.84 1.515-.66.39.12.75.42.976.9 1.034-.676 1.034-.676 1.755-1.125-.27-.42-.404-.601-.586-.78-.63-.705-1.469-1.065-2.834-1.034l-.705.089c-.676.165-1.32.525-1.71 1.005-1.14 1.291-.811 3.541.569 4.471 1.365 1.02 3.361 1.244 3.616 2.205.24 1.17-.87 1.545-1.966 1.41-.811-.18-1.26-.586-1.755-1.336l-1.83 1.051c.21.48.45.689.81 1.109 1.74 1.756 6.09 1.666 6.871-1.004.029-.09.24-.705.074-1.65l.046.067zm-8.983-7.245h-2.248c0 1.938-.009 3.864-.009 5.805 0 1.232.063 2.363-.138 2.711-.33.689-1.18.601-1.566.48-.396-.196-.597-.466-.83-.855-.063-.105-.11-.196-.127-.196l-1.825 1.125c.305.63.75 1.172 1.324 1.517.855.51 2.004.675 3.207.405.783-.226 1.458-.691 1.811-1.411.51-.93.402-2.07.397-3.346.012-2.054 0-4.109 0-6.179l.004-.056z'},
    'Python': {"hex": '#3776AB', "d": 'M11.858 0c-.978.005-1.913.088-2.736.234C6.7.662 6.26 1.558 6.26 3.21v2.182h5.725v.727H4.111c-1.664 0-3.121 1-3.577 2.903-.526 2.181-.549 3.542 0 5.82.407 1.694 1.379 2.902 3.043 2.902h1.969v-2.616c0-1.89 1.635-3.557 3.576-3.557h5.72c1.591 0 2.862-1.31 2.862-2.91v-5.45c0-1.553-1.309-2.718-2.863-2.977A18 18 0 0 0 11.858 0M8.762 1.755c.591 0 1.074.491 1.074 1.095 0 .601-.483 1.087-1.074 1.087A1.08 1.08 0 0 1 7.688 2.85c0-.604.48-1.095 1.074-1.095m9.656 4.364v2.543c0 1.971-1.671 3.63-3.577 3.63H9.122c-1.566 0-2.862 1.34-2.862 2.91v5.452c0 1.551 1.349 2.464 2.862 2.91 1.813.532 3.55.628 5.72 0 1.44-.418 2.862-1.258 2.862-2.91V18.47h-5.719v-.727h8.582c1.664 0 2.284-1.16 2.862-2.903.598-1.793.573-3.518 0-5.819-.41-1.656-1.196-2.903-2.862-2.903zm-3.216 13.807a1.08 1.08 0 0 1 1.074 1.088c0 .604-.48 1.094-1.074 1.094-.592 0-1.075-.49-1.075-1.094 0-.601.483-1.088 1.075-1.088'},
    'HTML': {"hex": '#E34F26', "d": 'M1.5 0h21l-1.91 21.563L11.977 24l-8.564-2.438L1.5 0zm7.031 9.75l-.232-2.718 10.059.003.23-2.622L5.412 4.41l.698 8.01h9.126l-.326 3.426-2.91.804-2.955-.81-.188-2.11H6.248l.33 4.171L12 19.351l5.379-1.443.744-8.157H8.531z'},
    'CSS': {"hex": '#663399', "d": 'M0 0v20.16A3.84 3.84 0 0 0 3.84 24h16.32A3.84 3.84 0 0 0 24 20.16V3.84A3.84 3.84 0 0 0 20.16 0Zm14.256 13.08c1.56 0 2.28 1.08 2.304 2.64h-1.608c.024-.288-.048-.6-.144-.84-.096-.192-.288-.264-.552-.264-.456 0-.696.264-.696.84-.024.576.288.888.768 1.08.72.288 1.608.744 1.92 1.296q.432.648.432 1.656c0 1.608-.912 2.592-2.496 2.592-1.656 0-2.4-1.032-2.424-2.688h1.68c0 .792.264 1.176.792 1.176.264 0 .456-.072.552-.24.192-.312.24-1.176-.048-1.512-.312-.408-.912-.6-1.32-.816q-.828-.396-1.224-.936c-.24-.36-.36-.888-.36-1.536 0-1.44.936-2.472 2.424-2.448m5.4 0c1.584 0 2.304 1.08 2.328 2.64h-1.608c0-.288-.048-.6-.168-.84-.096-.192-.264-.264-.528-.264-.48 0-.72.264-.72.84s.288.888.792 1.08c.696.288 1.608.744 1.92 1.296.264.432.408.984.408 1.656.024 1.608-.888 2.592-2.472 2.592-1.68 0-2.424-1.056-2.448-2.688h1.68c0 .744.264 1.176.792 1.176.264 0 .456-.072.552-.24.216-.312.264-1.176-.048-1.512-.288-.408-.888-.6-1.32-.816-.552-.264-.96-.576-1.2-.936s-.36-.888-.36-1.536c-.024-1.44.912-2.472 2.4-2.448m-11.031.018c.711-.006 1.419.198 1.839.63.432.432.672 1.128.648 1.992H9.336c.024-.456-.096-.792-.432-.96-.312-.144-.768-.048-.888.24-.12.264-.192.576-.168.864v3.504c0 .744.264 1.128.768 1.128a.65.65 0 0 0 .552-.264c.168-.24.192-.552.168-.84h1.776c.096 1.632-.984 2.712-2.568 2.688-1.536 0-2.496-.864-2.472-2.472v-4.032c0-.816.24-1.44.696-1.848.432-.408 1.146-.624 1.857-.63'},
    'Java': {"hex": '#000000', "d": 'M11.915 0 11.7.215C9.515 2.4 7.47 6.39 6.046 10.483c-1.064 1.024-3.633 2.81-3.711 3.551-.093.87 1.746 2.611 1.55 3.235-.198.625-1.304 1.408-1.014 1.939.1.188.823.011 1.277-.491a13.389 13.389 0 0 0-.017 2.14c.076.906.27 1.668.643 2.232.372.563.956.911 1.667.911.397 0 .727-.114 1.024-.264.298-.149.571-.33.91-.5.68-.34 1.634-.666 3.53-.604 1.903.062 2.872.39 3.559.704.687.314 1.15.664 1.925.664.767 0 1.395-.336 1.807-.9.412-.563.631-1.33.72-2.24.06-.623.055-1.32 0-2.066.454.45 1.117.604 1.213.424.29-.53-.816-1.314-1.013-1.937-.198-.624 1.642-2.366 1.549-3.236-.08-.748-2.707-2.568-3.748-3.586C16.428 6.374 14.308 2.394 12.13.215zm.175 6.038a2.95 2.95 0 0 1 2.943 2.942 2.95 2.95 0 0 1-2.943 2.943A2.95 2.95 0 0 1 9.148 8.98a2.95 2.95 0 0 1 2.942-2.942zM8.685 7.983a3.515 3.515 0 0 0-.145.997c0 1.951 1.6 3.55 3.55 3.55 1.95 0 3.55-1.598 3.55-3.55 0-.329-.046-.648-.132-.951.334.095.64.208.915.336a42.699 42.699 0 0 1 2.042 5.829c.678 2.545 1.01 4.92.846 6.607-.082.844-.29 1.51-.606 1.94-.315.431-.713.651-1.315.651-.593 0-.932-.27-1.673-.61-.741-.338-1.825-.694-3.792-.758-1.974-.064-3.073.293-3.821.669-.375.188-.659.373-.911.5s-.466.2-.752.2c-.53 0-.876-.209-1.16-.64-.285-.43-.474-1.101-.545-1.948-.141-1.693.176-4.069.823-6.614a43.155 43.155 0 0 1 1.934-5.783c.348-.167.749-.31 1.192-.425zm-3.382 4.362a.216.216 0 0 1 .13.031c-.166.56-.323 1.116-.463 1.665a33.849 33.849 0 0 0-.547 2.555 3.9 3.9 0 0 0-.2-.39c-.58-1.012-.914-1.642-1.16-2.08.315-.24 1.679-1.755 2.24-1.781zm13.394.01c.562.027 1.926 1.543 2.24 1.783-.246.438-.58 1.068-1.16 2.08a4.428 4.428 0 0 0-.163.309 32.354 32.354 0 0 0-.562-2.49 40.579 40.579 0 0 0-.482-1.652.216.216 0 0 1 .127-.03z'},
    'Kotlin': {"hex": '#7F52FF', "d": 'M24 24H0V0h24L12 12Z'},
    'Swift': {"hex": '#F05138', "d": 'M7.508 0c-.287 0-.573 0-.86.002-.241.002-.483.003-.724.01-.132.003-.263.009-.395.015A9.154 9.154 0 0 0 4.348.15 5.492 5.492 0 0 0 2.85.645 5.04 5.04 0 0 0 .645 2.848c-.245.48-.4.972-.495 1.5-.093.52-.122 1.05-.136 1.576a35.2 35.2 0 0 0-.012.724C0 6.935 0 7.221 0 7.508v8.984c0 .287 0 .575.002.862.002.24.005.481.012.722.014.526.043 1.057.136 1.576.095.528.25 1.02.495 1.5a5.03 5.03 0 0 0 2.205 2.203c.48.244.97.4 1.498.495.52.093 1.05.124 1.576.138.241.007.483.009.724.01.287.002.573.002.86.002h8.984c.287 0 .573 0 .86-.002.241-.001.483-.003.724-.01a10.523 10.523 0 0 0 1.578-.138 5.322 5.322 0 0 0 1.498-.495 5.035 5.035 0 0 0 2.203-2.203c.245-.48.4-.972.495-1.5.093-.52.124-1.05.138-1.576.007-.241.009-.481.01-.722.002-.287.002-.575.002-.862V7.508c0-.287 0-.573-.002-.86a33.662 33.662 0 0 0-.01-.724 10.5 10.5 0 0 0-.138-1.576 5.328 5.328 0 0 0-.495-1.5A5.039 5.039 0 0 0 21.152.645 5.32 5.32 0 0 0 19.654.15a10.493 10.493 0 0 0-1.578-.138 34.98 34.98 0 0 0-.722-.01C17.067 0 16.779 0 16.492 0H7.508zm6.035 3.41c4.114 2.47 6.545 7.162 5.549 11.131-.024.093-.05.181-.076.272l.002.001c2.062 2.538 1.5 5.258 1.236 4.745-1.072-2.086-3.066-1.568-4.088-1.043a6.803 6.803 0 0 1-.281.158l-.02.012-.002.002c-2.115 1.123-4.957 1.205-7.812-.022a12.568 12.568 0 0 1-5.64-4.838c.649.48 1.35.902 2.097 1.252 3.019 1.414 6.051 1.311 8.197-.002C9.651 12.73 7.101 9.67 5.146 7.191a10.628 10.628 0 0 1-1.005-1.384c2.34 2.142 6.038 4.83 7.365 5.576C8.69 8.408 6.208 4.743 6.324 4.86c4.436 4.47 8.528 6.996 8.528 6.996.154.085.27.154.36.213.085-.215.16-.437.224-.668.708-2.588-.09-5.548-1.893-7.992z'},
    'Go': {"hex": '#00ADD8', "d": 'M1.811 10.231c-.047 0-.058-.023-.035-.059l.246-.315c.023-.035.081-.058.128-.058h4.172c.046 0 .058.035.035.07l-.199.303c-.023.036-.082.07-.117.07zM.047 11.306c-.047 0-.059-.023-.035-.058l.245-.316c.023-.035.082-.058.129-.058h5.328c.047 0 .07.035.058.07l-.093.28c-.012.047-.058.07-.105.07zm2.828 1.075c-.047 0-.059-.035-.035-.07l.163-.292c.023-.035.07-.07.117-.07h2.337c.047 0 .07.035.07.082l-.023.28c0 .047-.047.082-.082.082zm12.129-2.36c-.736.187-1.239.327-1.963.514-.176.046-.187.058-.34-.117-.174-.199-.303-.327-.548-.444-.737-.362-1.45-.257-2.115.175-.795.514-1.204 1.274-1.192 2.22.011.935.654 1.706 1.577 1.835.795.105 1.46-.175 1.987-.77.105-.13.198-.27.315-.434H10.47c-.245 0-.304-.152-.222-.35.152-.362.432-.97.596-1.274a.315.315 0 01.292-.187h4.253c-.023.316-.023.631-.07.947a4.983 4.983 0 01-.958 2.29c-.841 1.11-1.94 1.8-3.33 1.986-1.145.152-2.209-.07-3.143-.77-.865-.655-1.356-1.52-1.484-2.595-.152-1.274.222-2.419.993-3.424.83-1.086 1.928-1.776 3.272-2.02 1.098-.2 2.15-.07 3.096.571.62.41 1.063.97 1.356 1.648.07.105.023.164-.117.2m3.868 6.461c-1.064-.024-2.034-.328-2.852-1.029a3.665 3.665 0 01-1.262-2.255c-.21-1.32.152-2.489.947-3.529.853-1.122 1.881-1.706 3.272-1.95 1.192-.21 2.314-.095 3.33.595.923.63 1.496 1.484 1.648 2.605.198 1.578-.257 2.863-1.344 3.962-.771.783-1.718 1.273-2.805 1.495-.315.06-.63.07-.934.106zm2.78-4.72c-.011-.153-.011-.27-.034-.387-.21-1.157-1.274-1.81-2.384-1.554-1.087.245-1.788.935-2.045 2.033-.21.912.234 1.835 1.075 2.21.643.28 1.285.244 1.905-.07.923-.48 1.425-1.228 1.484-2.233z'},
    'Rust': {"hex": '#000000', "d": 'M23.8346 11.7033l-1.0073-.6236a13.7268 13.7268 0 00-.0283-.2936l.8656-.8069a.3483.3483 0 00-.1154-.578l-1.1066-.414a8.4958 8.4958 0 00-.087-.2856l.6904-.9587a.3462.3462 0 00-.2257-.5446l-1.1663-.1894a9.3574 9.3574 0 00-.1407-.2622l.49-1.0761a.3437.3437 0 00-.0274-.3361.3486.3486 0 00-.3006-.154l-1.1845.0416a6.7444 6.7444 0 00-.1873-.2268l.2723-1.153a.3472.3472 0 00-.417-.4172l-1.1532.2724a14.0183 14.0183 0 00-.2278-.1873l.0415-1.1845a.3442.3442 0 00-.49-.328l-1.076.491c-.0872-.0476-.1742-.0952-.2623-.1407l-.1903-1.1673A.3483.3483 0 0016.256.955l-.9597.6905a8.4867 8.4867 0 00-.2855-.086l-.414-1.1066a.3483.3483 0 00-.5781-.1154l-.8069.8666a9.2936 9.2936 0 00-.2936-.0284L12.2946.1683a.3462.3462 0 00-.5892 0l-.6236 1.0073a13.7383 13.7383 0 00-.2936.0284L9.9803.3374a.3462.3462 0 00-.578.1154l-.4141 1.1065c-.0962.0274-.1903.0567-.2855.086L7.744.955a.3483.3483 0 00-.5447.2258L7.009 2.348a9.3574 9.3574 0 00-.2622.1407l-1.0762-.491a.3462.3462 0 00-.49.328l.0416 1.1845a7.9826 7.9826 0 00-.2278.1873L3.8413 3.425a.3472.3472 0 00-.4171.4171l.2713 1.1531c-.0628.075-.1255.1509-.1863.2268l-1.1845-.0415a.3462.3462 0 00-.328.49l.491 1.0761a9.167 9.167 0 00-.1407.2622l-1.1662.1894a.3483.3483 0 00-.2258.5446l.6904.9587a13.303 13.303 0 00-.087.2855l-1.1065.414a.3483.3483 0 00-.1155.5781l.8656.807a9.2936 9.2936 0 00-.0283.2935l-1.0073.6236a.3442.3442 0 000 .5892l1.0073.6236c.008.0982.0182.1964.0283.2936l-.8656.8079a.3462.3462 0 00.1155.578l1.1065.4141c.0273.0962.0567.1914.087.2855l-.6904.9587a.3452.3452 0 00.2268.5447l1.1662.1893c.0456.088.0922.1751.1408.2622l-.491 1.0762a.3462.3462 0 00.328.49l1.1834-.0415c.0618.0769.1235.1528.1873.2277l-.2713 1.1541a.3462.3462 0 00.4171.4161l1.153-.2713c.075.0638.151.1255.2279.1863l-.0415 1.1845a.3442.3442 0 00.49.327l1.0761-.49c.087.0486.1741.0951.2622.1407l.1903 1.1662a.3483.3483 0 00.5447.2268l.9587-.6904a9.299 9.299 0 00.2855.087l.414 1.1066a.3452.3452 0 00.5781.1154l.8079-.8656c.0972.0111.1954.0203.2936.0294l.6236 1.0073a.3472.3472 0 00.5892 0l.6236-1.0073c.0982-.0091.1964-.0183.2936-.0294l.8069.8656a.3483.3483 0 00.578-.1154l.4141-1.1066a8.4626 8.4626 0 00.2855-.087l.9587.6904a.3452.3452 0 00.5447-.2268l.1903-1.1662c.088-.0456.1751-.0931.2622-.1407l1.0762.49a.3472.3472 0 00.49-.327l-.0415-1.1845a6.7267 6.7267 0 00.2267-.1863l1.1531.2713a.3472.3472 0 00.4171-.416l-.2713-1.1542c.0628-.0749.1255-.1508.1863-.2278l1.1845.0415a.3442.3442 0 00.328-.49l-.49-1.076c.0475-.0872.0951-.1742.1407-.2623l1.1662-.1893a.3483.3483 0 00.2258-.5447l-.6904-.9587.087-.2855 1.1066-.414a.3462.3462 0 00.1154-.5781l-.8656-.8079c.0101-.0972.0202-.1954.0283-.2936l1.0073-.6236a.3442.3442 0 000-.5892zm-6.7413 8.3551a.7138.7138 0 01.2986-1.396.714.714 0 11-.2997 1.396zm-.3422-2.3142a.649.649 0 00-.7715.5l-.3573 1.6685c-1.1035.501-2.3285.7795-3.6193.7795a8.7368 8.7368 0 01-3.6951-.814l-.3574-1.6684a.648.648 0 00-.7714-.499l-1.473.3158a8.7216 8.7216 0 01-.7613-.898h7.1676c.081 0 .1356-.0141.1356-.088v-2.536c0-.074-.0536-.0881-.1356-.0881h-2.0966v-1.6077h2.2677c.2065 0 1.1065.0587 1.394 1.2088.0901.3533.2875 1.5044.4232 1.8729.1346.413.6833 1.2381 1.2685 1.2381h3.5716a.7492.7492 0 00.1296-.0131 8.7874 8.7874 0 01-.8119.9526zM6.8369 20.024a.714.714 0 11-.2997-1.396.714.714 0 01.2997 1.396zM4.1177 8.9972a.7137.7137 0 11-1.304.5791.7137.7137 0 011.304-.579zm-.8352 1.9813l1.5347-.6824a.65.65 0 00.33-.8585l-.3158-.7147h1.2432v5.6025H3.5669a8.7753 8.7753 0 01-.2834-3.348zm6.7343-.5437V8.7836h2.9601c.153 0 1.0792.1772 1.0792.8697 0 .575-.7107.7815-1.2948.7815zm10.7574 1.4862c0 .2187-.008.4363-.0243.651h-.9c-.09 0-.1265.0586-.1265.1477v.413c0 .973-.5487 1.1846-1.0296 1.2382-.4576.0517-.9648-.1913-1.0275-.4717-.2704-1.5186-.7198-1.8436-1.4305-2.4034.8817-.5599 1.799-1.386 1.799-2.4915 0-1.1936-.819-1.9458-1.3769-2.3153-.7825-.5163-1.6491-.6195-1.883-.6195H5.4682a8.7651 8.7651 0 014.907-2.7699l1.0974 1.151a.648.648 0 00.9182.0213l1.227-1.1743a8.7753 8.7753 0 016.0044 4.2762l-.8403 1.8982a.652.652 0 00.33.8585l1.6178.7188c.0283.2875.0425.577.0425.8717zm-9.3006-9.5993a.7128.7128 0 11.984 1.0316.7137.7137 0 01-.984-1.0316zm8.3389 6.71a.7107.7107 0 01.9395-.3625.7137.7137 0 11-.9405.3635z'},
    'PHP': {"hex": '#777BB4', "d": 'M7.01 10.207h-.944l-.515 2.648h.838c.556 0 .97-.105 1.242-.314.272-.21.455-.559.55-1.049.092-.47.05-.802-.124-.995-.175-.193-.523-.29-1.047-.29zM12 5.688C5.373 5.688 0 8.514 0 12s5.373 6.313 12 6.313S24 15.486 24 12c0-3.486-5.373-6.312-12-6.312zm-3.26 7.451c-.261.25-.575.438-.917.551-.336.108-.765.164-1.285.164H5.357l-.327 1.681H3.652l1.23-6.326h2.65c.797 0 1.378.209 1.744.628.366.418.476 1.002.33 1.752a2.836 2.836 0 0 1-.305.847c-.143.255-.33.49-.561.703zm4.024.715l.543-2.799c.063-.318.039-.536-.068-.651-.107-.116-.336-.174-.687-.174H11.46l-.704 3.625H9.388l1.23-6.327h1.367l-.327 1.682h1.218c.767 0 1.295.134 1.586.401s.378.7.263 1.299l-.572 2.944h-1.389zm7.597-2.265a2.782 2.782 0 0 1-.305.847c-.143.255-.33.49-.561.703a2.44 2.44 0 0 1-.917.551c-.336.108-.765.164-1.286.164h-1.18l-.327 1.682h-1.378l1.23-6.326h2.649c.797 0 1.378.209 1.744.628.366.417.477 1.001.331 1.751zM17.766 10.207h-.943l-.516 2.648h.838c.557 0 .971-.105 1.242-.314.272-.21.455-.559.551-1.049.092-.47.049-.802-.125-.995s-.524-.29-1.047-.29z'},
    'C': {"hex": '#A8B9CC', "d": 'M16.5921 9.1962s-.354-3.298-3.627-3.39c-3.2741-.09-4.9552 2.474-4.9552 6.14 0 3.6651 1.858 6.5972 5.0451 6.5972 3.184 0 3.5381-3.665 3.5381-3.665l6.1041.365s.36 3.31-2.196 5.836c-2.552 2.5241-5.6901 2.9371-7.8762 2.9201-2.19-.017-5.2261.034-8.1602-2.97-2.938-3.0101-3.436-5.9302-3.436-8.8002 0-2.8701.556-6.6702 4.047-9.5502C7.444.72 9.849 0 12.254 0c10.0422 0 10.7172 9.2602 10.7172 9.2602z'},
    'C++': {"hex": '#00599C', "d": 'M22.394 6c-.167-.29-.398-.543-.652-.69L12.926.22c-.509-.294-1.34-.294-1.848 0L2.26 5.31c-.508.293-.923 1.013-.923 1.6v10.18c0 .294.104.62.271.91.167.29.398.543.652.69l8.816 5.09c.508.293 1.34.293 1.848 0l8.816-5.09c.254-.147.485-.4.652-.69.167-.29.27-.616.27-.91V6.91c.003-.294-.1-.62-.268-.91zM12 19.11c-3.92 0-7.109-3.19-7.109-7.11 0-3.92 3.19-7.11 7.11-7.11a7.133 7.133 0 016.156 3.553l-3.076 1.78a3.567 3.567 0 00-3.08-1.78A3.56 3.56 0 008.444 12 3.56 3.56 0 0012 15.555a3.57 3.57 0 003.08-1.778l3.078 1.78A7.135 7.135 0 0112 19.11zm7.11-6.715h-.79v.79h-.79v-.79h-.79v-.79h.79v-.79h.79v.79h.79zm2.962 0h-.79v.79h-.79v-.79h-.79v-.79h.79v-.79h.79v.79h.79z'},
    'Ruby': {"hex": '#CC342D', "d": 'M20.156.083c3.033.525 3.893 2.598 3.829 4.77L24 4.822 22.635 22.71 4.89 23.926h.016C3.433 23.864.15 23.729 0 19.139l1.645-3 2.819 6.586.503 1.172 2.805-9.144-.03.007.016-.03 9.255 2.956-1.396-5.431-.99-3.9 8.82-.569-.615-.51L16.5 2.114 20.159.073l-.003.01zM0 19.089zM5.13 5.073c3.561-3.533 8.157-5.621 9.922-3.84 1.762 1.777-.105 6.105-3.673 9.636-3.563 3.532-8.103 5.734-9.864 3.957-1.766-1.777.045-6.217 3.612-9.75l.003-.003z'},
    'Dockerfile': {"hex": '#6172FF', "d": 'M20.5 5A2.5 2.5 0 0 0 18 7.5 2.5 2.5 0 0 0 15.5 5H12v2a3 3 0 0 0 3 3h1.5v1.5H15A4.5 4.5 0 0 1 10.5 7V5H4a4 4 0 0 0-4 4v6a4 4 0 0 0 4 4h11a4 4 0 0 0 4-4v-5h2a3 3 0 0 0 3-3V5Z'},
}
# Light theme needs darker tones for colours that vanish on white.
LANG_ICON_LIGHT = {"JavaScript": "#A38A00"}

# 5x7 pixel font for the header name.
FONT = {
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
}

CSS = (
    "@keyframes pop{from{opacity:0;transform:translateY(3px)}to{opacity:1;transform:none}}"
    "@keyframes blink{to{visibility:hidden}}"
    "@keyframes glow{0%,100%{transform:scale(1);opacity:.5}50%{transform:scale(2.4);opacity:0}}"
    ".glow{transform-box:fill-box;transform-origin:center;animation:glow 2.4s ease-in-out infinite}"
    "@keyframes pulse{0%{transform:scale(1);opacity:.7}100%{transform:scale(2.6);opacity:0}}"
    ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 1.8s ease-out infinite}"
    "@keyframes sweep{0%{transform:translateX(-700px)}40%{transform:translateX(1200px)}100%{transform:translateX(1200px)}}"
    ".shimmer{animation:sweep 5.5s ease-in-out infinite}"
    ".pop{animation:pop .5s ease-out both}"
    ".cur{animation:blink 1s steps(2,start) infinite}"
    "@media (prefers-reduced-motion:reduce){.pop,.cur,.glow,.pulse,.shimmer{animation:none}}"
)

PROFILE_QUERY = """
query($login: String!) {
  user(login: $login) {
    pinnedItems(first: 6, types: REPOSITORY) {
      nodes { ... on Repository { name description url stargazerCount primaryLanguage { name color } } }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


# ---------------------------------------------------------------- data fetch

def _request(url, payload=None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-svg"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=headers), timeout=30) as r:
        return json.load(r)


def rest(path):
    return _request(f"https://api.github.com{path}")


def graphql(query, variables):
    out = _request("https://api.github.com/graphql", {"query": query, "variables": variables})
    if "errors" in out:
        raise RuntimeError(out["errors"])
    return out["data"]


def fetch():
    user = graphql(PROFILE_QUERY, {"login": USER})["user"]
    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = [w["contributionDays"] for w in cal["weeks"]][-53:]

    profile = rest(f"/users/{USER}")
    repos = rest(f"/users/{USER}/repos?per_page=100&type=owner&sort=pushed")
    own = [r for r in repos if not r["fork"]]

    projects = []
    for name in FEATURED_REPOS + FALLBACK_REPOS:
        if len(projects) == 4:
            break
        try:
            r = rest(f"/repos/{USER}/{name}")
        except Exception:
            continue
        projects.append({
            "name": r["name"],
            "description": r["description"] or "Repository on GitHub",
            "url": r["html_url"],
            "stargazerCount": r["stargazers_count"],
            "primaryLanguage": {"name": r["language"], "color": None} if r["language"] else None,
        })

    langs = {}
    for r in own:
        try:
            for name, size in rest(f"/repos/{USER}/{r['name']}/languages").items():
                langs[name] = langs.get(name, 0) + size
        except Exception:
            pass

    commits = []
    for name in FEATURED_REPOS:
        try:
            for c in rest(f"/repos/{USER}/{name}/commits?per_page=3"):
                if c["commit"]["message"].startswith("chore: daily profile update"):
                    continue
                commits.append({
                    "repo": name, "sha": c["sha"][:7],
                    "msg": c["commit"]["message"].split("\n")[0],
                    "date": c["commit"]["author"]["date"][:10],
                })
                break
        except Exception:
            pass
    commits = sorted(commits, key=lambda c: c["date"], reverse=True)[:4]

    return {
        "total": cal["totalContributions"],
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "stars": sum(r["stargazers_count"] for r in own),
        "repos": profile["public_repos"],
        "weeks": weeks,
        "projects": projects,
        "langs": langs,
        "commits_recent": commits,
    }


def streaks(weeks):
    today = dt.date.today().isoformat()
    days = [d for w in weeks for d in w if d["date"] <= today]
    rev = list(reversed(days))
    i = 1 if rev and rev[0]["contributionCount"] == 0 else 0
    current = 0
    while i < len(rev) and rev[i]["contributionCount"] > 0:
        current += 1
        i += 1
    best = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] > 0 else 0
        best = max(best, run)
    return current, best


# ---------------------------------------------------------------- svg helpers

def esc(s):
    return html.escape(str(s), quote=True)


def pop(delay):
    return f'class="pop" style="animation-delay:{delay:.2f}s"'


def text(x, y, s, size, fill, anchor="start", weight="normal", cls=""):
    c = f' class="{cls}"' if cls else ""
    return (
        f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" fill="{fill}" '
        f'text-anchor="{anchor}" font-weight="{weight}"{c}>{esc(s)}</text>'
    )


def doc(w, h, T, title, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{esc(title)}"><style>{CSS}</style>'
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="{T["bg"]}" '
        f'stroke="{T["border"]}"/>{"".join(body)}</svg>'
    )


def trunc_dots(s, n):
    s = s or ""
    return s if len(s) <= n else s[: n - 3] + "..."


def truncate(s, n):
    s = s or "—"
    return s if len(s) <= n else s[: n - 1] + "…"


# ---------------------------------------------------------------- sections

def build_header(T, D, portrait):
    W, H = 860, 300
    body = []
    c = 5
    gw, gh, grid = portrait["w"], portrait["h"], portrait["grid"]
    px, py = 30, (H - gh * c) // 2
    for y, row in enumerate(grid):
        x = 0
        while x < gw:
            level = row[x]
            j = x
            while j < gw and row[j] == level:
                j += 1
            body.append(
                f'<rect x="{px + x * c}" y="{py + y * c}" width="{(j - x) * c}" height="{c}" '
                f'fill="{T["portrait"][level]}" {pop(0.04 * y)}/>'
            )
            x = j
    P, ox, oy = 16, 300, 60
    for li, ch in enumerate(NAME):
        for r, bits in enumerate(FONT[ch]):
            for col, bit in enumerate(bits):
                if bit == "1":
                    body.append(
                        f'<rect x="{ox + col * P}" y="{oy + r * P}" width="{P - 2}" height="{P - 2}" '
                        f'fill="{T["accent"]}" {pop(0.25 + 0.12 * li + 0.03 * r)}/>'
                    )
        ox += 5 * P + 16
    body.extend(typing_block(T))
    body.append(text(300, 236, f"{LOCATION}  ·  @{USER}", 16, T["muted"]))
    body.extend(shimmer_block(T, W, H))
    return doc(W, H, T, f"{NAME} header", body)


def _track(events, total):
    merged = {}
    for t, v in events:
        merged[round(t, 4)] = v  # kejadian terakhir pada waktu yang sama yang menang
    items = sorted(merged.items())
    key_times = ";".join(f"{t / total:.4f}" for t, _ in items)
    return key_times, [v for _, v in items]


def typing_block(T):
    """Efek mengetik: setiap frasa diungkap per huruf lewat mask, kursor mengikuti ujung teks."""
    X0, Y = 300, 205
    n = len(TYPING_PHRASES)
    total = n * TYPE_WINDOW
    out = []
    for i, phrase in enumerate(TYPING_PHRASES):
        start = i * TYPE_WINDOW
        end_hide = start + TYPE_WINDOW - 0.4
        L = len(phrase)
        width_ev = [(0.0, 0.0)]
        width_ev += [(start + k * TYPE_STEP, k * TYPE_CHAR_W) for k in range(L + 1)]
        width_ev.append((end_hide, 0.0))
        kt, vals = _track(width_ev, total)
        vstr = ";".join(f"{v:.1f}" for v in vals)
        out.append(
            f'<mask id="tm{i}" maskUnits="userSpaceOnUse" x="{X0 - 4}" y="{Y - 32}" width="{L * TYPE_CHAR_W + 12:.0f}" height="46">'
            f'<rect x="{X0}" y="{Y - 30}" width="{(L * TYPE_CHAR_W if i == 0 else 0):.1f}" height="44" fill="#fff">'
            f'<animate attributeName="width" calcMode="discrete" dur="{total}s" repeatCount="indefinite" '
            f'keyTimes="{kt}" values="{vstr}"/></rect></mask>'
        )
        out.append(
            f'<text mask="url(#tm{i})" x="{X0}" y="{Y}" font-family="{MONO}" font-size="22" '
            f'font-weight="bold" fill="{T["text"]}">{esc(phrase)}</text>'
        )
        op_ev = [(0.0, 0.0), (start, 1.0), (end_hide, 0.0)]
        okt, ovals = _track(op_ev, total)
        # kursor memakai jadwal yang sama dengan ujung teks
        cstr = ";".join(f"{v:.1f} 0" for v in vals)
        out.append(
            f'<g opacity="0"><animate attributeName="opacity" calcMode="discrete" dur="{total}s" repeatCount="indefinite" '
            f'keyTimes="{okt}" values="{";".join(str(int(v)) for v in ovals)}"/>'
            f'<g><animateTransform attributeName="transform" type="translate" calcMode="discrete" '
            f'dur="{total}s" repeatCount="indefinite" keyTimes="{kt}" values="{cstr}"/>'
            f'<rect class="cur" x="{X0}" y="{Y - 22}" width="11" height="24" fill="{T["accent"]}"/></g></g>'
        )
    return out


def shimmer_block(T, W, H):
    dark = T["name"] == "dark"
    col, alpha = ("#60a5fa", 0.16) if dark else ("#2563eb", 0.10)
    return [
        f'<defs><clipPath id="card-clip"><rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12"/></clipPath>'
        f'<linearGradient id="shine" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{col}" stop-opacity="0"/>'
        f'<stop offset="0.5" stop-color="{col}" stop-opacity="{alpha}"/>'
        f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></linearGradient></defs>'
        f'<g clip-path="url(#card-clip)"><g transform="rotate(-18 {W / 2} {H / 2})">'
        f'<rect class="shimmer" x="-260" y="-200" width="260" height="{H + 400}" fill="url(#shine)"/>'
        f'</g></g>'
    ]


def build_about(T, D):
    W = 860
    commits = D["commits_recent"] or [
        {"repo": "", "sha": "0000000", "msg": "init: full stack developer, Indonesia", "date": ""}
    ]
    H = 90 + 56 * len(commits) + 20
    body = [text(30, 40, "about $ git log --oneline --graph", 15, T["muted"])]
    gx, top = 40, 78
    last_y = top + 56 * (len(commits) - 1)
    body.append(
        f'<line x1="{gx}" y1="{top}" x2="{gx}" y2="{last_y}" stroke="{T["accent"]}" stroke-width="2" '
        f'{pop(0.2)}/>'
    )
    for i, cm in enumerate(commits):
        y = top + 56 * i
        d = 0.2 + 0.15 * i
        if i == 0:
            body.append(f'<circle class="glow" cx="{gx}" cy="{y}" r="6" fill="{T["accent"]}"/>')
        body.append(f'<circle cx="{gx}" cy="{y}" r="6" fill="{T["accent"]}" {pop(d)}/>')
        head = cm["sha"] + (" (HEAD -> main)" if i == 0 else "")
        right = f'{trunc_dots(cm["repo"], 14)}  {cm["date"]}' if cm["repo"] else ""
        msg_x = 66 + len(head) * CHAR_W + 12
        right_x = W - 30 - len(right) * RIGHT_CW
        room = (right_x - 36 - msg_x) if right else (W - 30 - msg_x)
        msg = trunc_dots(cm["msg"], max(20, min(48, int(room // CHAR_W))))
        tag = (
            f'<tspan fill="{T["accent"]}" font-weight="bold" dx="8">(HEAD -&gt; main)</tspan>'
            if i == 0 else ""
        )
        body.append(
            f'<text x="66" y="{y + 5}" font-family="{MONO}" font-size="15" {pop(d)}>'
            f'<tspan fill="{T["accent"]}">{esc(cm["sha"])}</tspan>{tag}'
            f'<tspan dx="12" fill="{T["text"]}">{esc(msg)}</tspan></text>'
        )
        if right:
            body.append(text(W - 30, y + 5, right, 13, T["muted"], anchor="end"))
    body.append(f'<rect x="66" y="{H - 40}" width="9" height="16" fill="{T["accent"]}" class="cur"/>')
    return doc(W, H, T, "About", body)


STACK = [
    ("Next.js", "nextdotjs"), ("Nuxt.js", None), ("React", "react"), ("Tailwind CSS", "tailwindcss"),
    ("CSS", "css"), ("Flutter", "flutter"), ("React Native", "react"), ("Node.js", "nodedotjs"),
    ("NestJS", "nestjs"), ("Laravel", "laravel"), ("FastAPI", "fastapi"),
    ("JavaScript", "javascript"), ("TypeScript", "typescript"), ("MySQL", "mysql"),
    ("PostgreSQL", "postgresql"), ("Redis", "redis"), ("Git", "git"), ("GitHub", "github"),
    ("Vercel", "vercel"), ("Figma", "figma"), ("Postman", "postman"),
]


def build_stack(T, D, icons):
    W, H = 860, 250
    body = [text(30, 40, "stack $ ls ~/stack", 15, T["muted"])]
    body.append(f'<rect x="{30 + len("stack $ ls ~/stack") * CHAR_W + 4:.0f}" y="26" width="9" height="16" fill="{T["accent"]}" class="cur"/>')
    by_label = {i["label"]: i for i in icons["icons"]}
    labels = [label for label, _ in STACK]
    assert len(labels) == len(set(labels)), "label stack ganda"
    rows = [STACK[:11], STACK[11:]]
    col_w = (W - 60) / 11
    size = 34
    for r, row in enumerate(rows):
        for c, (label, _slug) in enumerate(row):
            cx = 30 + col_w * c + col_w / 2
            y = 70 + r * 100
            d = 0.1 * (r * 11 + c)
            icon = by_label.get(label, {})
            if icon.get("d"):
                s = size / 24
                fill = ICON_COLORS.get(label, {}).get(T["name"], T["accent"])
                body.append(
                    f'<g transform="translate({cx - size / 2:.1f},{y}) scale({s:.4f})"><g {pop(d)}>'
                    f'<path d="{icon["d"]}" fill="{fill}"/></g></g>'
                )
            else:
                body.append(
                    f'<rect x="{cx - size / 2:.1f}" y="{y}" width="{size}" height="{size}" rx="8" '
                    f'fill="{T["accent"]}" {pop(d)}/>'
                )
                body.append(text(f"{cx:.1f}", y + 22, "NX", 11, T["bg"], anchor="middle", weight="bold"))
            body.append(text(f"{cx:.1f}", y + 56, label, 12, T["muted"], anchor="middle"))
    return doc(W, H, T, "Stack", body)


MAX_BLOCKS = 12  # bar maksimal 12 kotak (12 * 15px = 180px), jauh dari kolom angka


def build_status(T):
    W, H = 860, 44
    body = [
        f'<circle class="pulse" cx="26" cy="22" r="5" fill="{T["accent"]}"/>',
        f'<circle cx="26" cy="22" r="5" fill="{T["accent"]}"/>',
        text(44, 27, "Currently building: ", 15, T["muted"]),
        text(44 + len("Currently building: ") * CHAR_W, 27, CURRENT_PROJECT, 15, T["accent"], weight="bold"),
    ]
    return doc(W, H, T, "Currently building", body)


def build_stats(T, D):
    W, H = 430, 230
    body = [text(24, 36, "stats $ gh api users/byluckyy17", 14, T["muted"])]
    rows = [
        ("commits", D["commits"]), ("PRs", D["prs"]), ("issues", D["issues"]),
        ("stars", D["stars"]), ("repos", D["repos"]),
    ]
    peak = max((v for _, v in rows), default=1) or 1
    for i, (label, value) in enumerate(rows):
        y = 70 + i * 30
        body.append(text(24, y + 12, label, 14, T["text"]))
        n = 0 if value == 0 else max(1, round(value / peak * MAX_BLOCKS))
        for k in range(n):
            body.append(
                f'<rect x="{120 + k * 15}" y="{y}" width="12" height="12" rx="2" fill="{T["accent"]}" '
                f'{pop(0.05 * i + 0.03 * k)}/>'
            )
        body.append(text(406, y + 12, f"{value:,}", 14, T["text"], anchor="end", weight="bold"))
    return doc(W, H, T, "Stats", body)


# Bahasa yang tidak dihitung sebagai bahasa pemrograman utama.
EXCLUDED_LANGUAGES = ["HTML", "CSS", "SCSS"]
# Gradasi biru dari cyan es sampai navy; urutan = bahasa terbesar ke terkecil.
LANG_COLORS = {
    "dark": ["#67e8f9", "#38bdf8", "#2563eb", "#1e3a8a"],
    "light": ["#0891b2", "#0284c7", "#1d4ed8", "#1e3a8a"],
}
OTHER_COLOR = {"dark": "#94a3b8", "light": "#64748b"}


def build_languages(T, D):
    W, H = 430, 230
    body = [text(24, 36, "languages $ gh api repos/*/languages", 14, T["muted"])]
    langs = sorted(
        ((n, v) for n, v in D["langs"].items() if n not in EXCLUDED_LANGUAGES),
        key=lambda kv: kv[1], reverse=True,
    )
    total = sum(v for _, v in langs) or 1
    top = langs[:4]
    other = sum(v for _, v in langs[4:])
    entries = [(n, v / total) for n, v in top]
    if other:
        entries.append(("Other", other / total))
    palette = LANG_COLORS[T["name"]]

    def color_for(i, name):
        return OTHER_COLOR[T["name"]] if name == "Other" else palette[i]

    colors = [color_for(i, n) for i, (n, _) in enumerate(entries)]
    cells = 100
    slots = []
    for color, (_, share) in zip(colors, entries):
        slots += [color] * round(share * cells)
    slots = (slots + [T["empty"]] * cells)[:cells]
    for k, color in enumerate(slots):
        r, c = divmod(k, 10)
        body.append(
            f'<rect x="{24 + c * 17}" y="{60 + r * 17}" width="14" height="14" rx="2" fill="{color}" '
            f'{pop(0.02 * k)}/>'
        )
    for idx, ((name, share), color) in enumerate(zip(entries, colors)):
        y = 90 + idx * 30
        body.append(f'<circle cx="240" cy="{y}" r="6" fill="{color}"/>')
        body.append(text(256, y + 5, name, 14, T["text"]))
        body.append(text(406, y + 5, f"{share * 100:.1f}%", 14, T["text"], anchor="end", weight="bold"))
    return doc(W, H, T, "Languages", body)


def day_word(n):
    return "day" if n == 1 else "days"


def build_streak(T, D):
    W, H = 860, 190
    cur, best = streaks(D["weeks"])
    body = [text(24, 36, "streak $ git log --since=\"1 year ago\" --stat", 14, T["muted"])]
    weeks = D["weeks"]
    peak = max((d["contributionCount"] for w in weeks for d in w), default=1) or 1
    for x, week in enumerate(weeks):
        for y, day in enumerate(week):
            count = day["contributionCount"]
            if count == 0:
                color = T["empty"]
            else:
                idx = min(4, max(0, int((count / peak) * 4)))
                color = T["ramp"][idx]
            body.append(
                f'<rect x="{24 + x * 13}" y="{60 + y * 13}" width="10" height="10" rx="2" fill="{color}" '
                f'{pop(0.01 * x)}/>'
            )
    x0 = 730
    body.append(text(x0, 72, "Total", 13, T["muted"]))
    body.append(text(x0, 96, f"{D['total']:,}", 26, T["accent"], weight="bold"))
    body.append(text(x0, 124, f"Current  {cur} {day_word(cur)}", 14, T["text"]))
    body.append(text(x0, 146, f"Longest  {best} {day_word(best)}", 14, T["text"]))
    return doc(W, H, T, "Streak", body)


PREVIEW_DIR = ASSETS / "projects"
IMG_MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}


def find_preview(name):
    for ext, mime in IMG_MIME.items():
        f = PREVIEW_DIR / f"{name}{ext}"
        if f.exists():
            return f"data:{mime};base64," + base64.b64encode(f.read_bytes()).decode("ascii")
    return None


def build_projects(T, D):
    W, CARD_H, THUMB_H = 860, 260, 150
    cards = D["projects"]
    rows = (len(cards) + 1) // 2
    H = 60 + rows * (CARD_H + 16)
    body = [text(30, 40, "projects $ gh repo list --pinned", 15, T["muted"])]
    for i, repo in enumerate(cards):
        x = 30 + (i % 2) * 410
        y = 60 + (i // 2) * (CARD_H + 16)
        d = 0.15 * i
        body.append(
            f'<rect x="{x}" y="{y}" width="400" height="{CARD_H}" rx="10" fill="{T["bg"]}" '
            f'stroke="{T["border"]}" {pop(d)}/>'
        )
        uri = find_preview(repo["name"])
        if uri:
            body.append(
                f'<clipPath id="thumb{i}"><rect x="{x}" y="{y}" width="400" height="{THUMB_H}" rx="10"/></clipPath>'
                f'<image x="{x}" y="{y}" width="400" height="{THUMB_H}" preserveAspectRatio="xMidYMid slice" '
                f'href="{uri}" clip-path="url(#thumb{i})"/>'
            )
        else:
            body.append(
                f'<rect x="{x}" y="{y}" width="400" height="{THUMB_H}" rx="10" fill="{T["empty"]}"/>'
                f'<rect x="{x}" y="{y + THUMB_H - 10}" width="400" height="10" fill="{T["empty"]}"/>'
            )
            body.append(text(x + 200, y + 72, repo["name"], 16, T["accent"], anchor="middle", weight="bold"))
            body.append(text(x + 200, y + 96, "Add preview image", 12, T["muted"], anchor="middle"))
        ty = y + THUMB_H
        body.append(text(x + 18, ty + 32, repo["name"], 17, T["accent"], weight="bold"))
        body.append(
            f'<rect x="{x + 400 - 78}" y="{ty + 14}" width="60" height="20" rx="10" fill="none" '
            f'stroke="{T["accent"]}"/>'
        )
        body.append(text(x + 400 - 48, ty + 28, "Public", 11, T["accent"], anchor="middle"))
        body.append(text(x + 18, ty + 60, truncate(repo.get("description"), 52), 13, T["text"]))
        lang = repo.get("primaryLanguage") or {}
        lang_name = lang.get("name") or "—"
        icon = LANG_ICONS.get(lang_name)
        if icon:
            # 14px logo; top = centre (ty+93.5) - 7 so it sits level with the 13px text
            fill = LANG_ICON_LIGHT.get(lang_name, icon["hex"]) if T["name"] == "light" else icon["hex"]
            body.append(
                f'<g transform="translate({x + 18},{ty + 86.5}) scale({14 / 24:.4f})">'
                f'<path d="{icon["d"]}" fill="{fill}"/></g>'
            )
            text_x = x + 40          # 8px gap after the 14px icon
        else:
            body.append(f'<circle cx="{x + 24}" cy="{ty + 94}" r="5" fill="{T["accent"]}"/>')
            text_x = x + 36
        body.append(text(text_x, ty + 98, lang_name, 13, T["muted"]))
        body.append(text(x + 382, ty + 98, f"★ {repo.get('stargazerCount', 0)}", 13, T["muted"], anchor="end"))
    return doc(W, H, T, "Projects", body)


def active_social():
    return [(k, label, icon, SOCIAL_LINKS[k]) for k, label, icon in SOCIAL_META if SOCIAL_LINKS.get(k)]


def build_social_item(T, label, icon_key, icons):
    W, H = 172, 60
    icon, gap, char_w = 26, 10, 9.0          # ukuran ikon, jarak, lebar karakter 15px
    x0 = (W - (icon + gap + len(label) * char_w)) / 2   # konten ditengah secara horizontal
    y0 = (H - icon) / 2                                  # ikon ditengah secara vertikal
    body = []
    if icon_key == "globe":
        k = icon / 24
        body.append(
            f'<g transform="translate({x0:.1f},{y0:.1f}) scale({k:.4f})" fill="none" '
            f'stroke="{T["accent"]}" stroke-width="2" stroke-linecap="round">'
            f'<circle cx="12" cy="12" r="10"/><ellipse cx="12" cy="12" rx="4.5" ry="10"/>'
            f'<line x1="2" y1="12" x2="22" y2="12"/><path d="M4 7h16M4 17h16"/></g>'
        )
    elif icon_key == "linkedin":
        lk = icons["linkedin"]
        body.append(f'<svg x="{x0:.1f}" y="{y0:.1f}" width="{icon}" height="{icon}" viewBox="{lk["viewBox"]}">{lk["inner"]}</svg>')
    else:
        path = icons["social"].get(icon_key, "")
        body.append(
            f'<g transform="translate({x0:.1f},{y0:.1f}) scale({icon / 24:.4f})">'
            f'<path d="{path}" fill="{T["accent"]}"/></g>'
        )
    body.append(
        f'<text x="{x0 + icon + gap:.1f}" y="{H / 2:.1f}" dominant-baseline="central" '
        f'font-family="{MONO}" font-size="15" fill="{T["text"]}">{esc(label)}</text>'
    )
    return doc(W, H, T, label, body)


def social_html(items):
    if not items:
        return ""
    cells = []
    for key, label, _icon, url in items:
        picture = (
            f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/social-{key}-dark.svg">'
            f'<source media="(prefers-color-scheme: light)" srcset="assets/social-{key}-light.svg">'
            f'<img src="assets/social-{key}-light.svg" alt="{label}" width="172"></picture>'
        )
        cells.append(f'<td align="center"><a href="{url}">{picture}</a></td>')
    return '<table align="center"><tr>' + "".join(cells) + "</tr></table>"


def build_footer(T, D):
    W, H = 860, 56
    line = f"$ git push origin main  ·  updated {dt.datetime.now(dt.timezone.utc):%Y-%m-%d}"
    body = [
        f'<circle cx="28" cy="28" r="6" fill="{T["accent"]}"/>',
        f'<circle cx="48" cy="28" r="6" fill="{T["accent"]}" opacity="0.6"/>',
        f'<circle cx="68" cy="28" r="6" fill="{T["accent"]}" opacity="0.3"/>',
        text(100, 34, line, 14, T["muted"]),
        f'<rect x="{100 + len(line) * 8.4 + 6:.0f}" y="18" width="9" height="18" fill="{T["accent"]}" class="cur"/>',
    ]
    return doc(W, H, T, "Footer", body)


# ---------------------------------------------------------------- main

def build_all(D):
    icons = json.loads((DATA / "icons.json").read_text(encoding="utf-8"))
    portrait = json.loads((DATA / "portrait.json").read_text(encoding="utf-8"))
    ASSETS.mkdir(parents=True, exist_ok=True)
    sections = {
        "header": lambda T: build_header(T, D, portrait),
        "status": lambda T: build_status(T),
        "about": lambda T: build_about(T, D),
        "stack": lambda T: build_stack(T, D, icons),
        "stats": lambda T: build_stats(T, D),
        "languages": lambda T: build_languages(T, D),
        "streak": lambda T: build_streak(T, D),
        "projects": lambda T: build_projects(T, D),
        "footer": lambda T: build_footer(T, D),
    }
    active = active_social()
    active_keys = {k for k, *_ in active}
    written = []
    for theme, T in THEMES.items():
        for name, make in sections.items():
            path = ASSETS / f"{name}-{theme}.svg"
            path.write_text(make(T), encoding="utf-8")
            written.append(path.name)
        for key, label, icon_key, _url in active:
            path = ASSETS / f"social-{key}-{theme}.svg"
            path.write_text(build_social_item(T, label, icon_key, icons), encoding="utf-8")
            written.append(path.name)
        for key, *_ in SOCIAL_META:
            if key not in active_keys:
                stale = ASSETS / f"social-{key}-{theme}.svg"
                if stale.exists():
                    stale.unlink()
    return written


def replace_block(text_, name, content):
    pattern = re.compile(rf"(<!-- {name}:START -->).*?(<!-- {name}:END -->)", re.S)
    return pattern.sub(lambda m: f"{m.group(1)}\n{content}\n{m.group(2)}", text_)


def update_readme():
    readme = ROOT / "README.md"
    content = readme.read_text(encoding="utf-8")
    content = replace_block(content, "SOCIAL", social_html(active_social()))
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M")
    content = re.sub(r"(assets/[\w.-]+\.svg)(\?v=\d+)?", lambda m: f"{m.group(1)}?v={stamp}", content)
    readme.write_text(content, encoding="utf-8")


def main():
    written = build_all(fetch())
    update_readme()
    print(f"wrote {len(written)} files: {', '.join(written)}")


if __name__ == "__main__":
    main()
