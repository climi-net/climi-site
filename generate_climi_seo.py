"""
generate_climi_seo.py
Complete static-site generator for climi.net.

Generates:
  - dist/index.html (Live auto-location + global search + 31-city directory hub)
  - dist/{country}/{state}/{city}/index.html (31 pre-rendered SEO city pages)
  - dist/about/index.html
  - dist/privacy-policy/index.html
  - dist/contact/index.html
  - dist/sitemap.xml
  - dist/robots.txt
"""

import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
SITE_URL = "https://climi.net"
OUT_DIR = "dist"
GTM_ID = "GTM-57VLHPRJ"

# 31 Tier-1 & Global Cities
CITIES: List[Dict[str, Any]] = [
    # United States
    {"name": "Austin", "state": "Texas", "country": "United States", "cc": "us", "lat": 30.2672, "lon": -97.7431},
    {"name": "Dallas", "state": "Texas", "country": "United States", "cc": "us", "lat": 32.7767, "lon": -96.7970},
    {"name": "Houston", "state": "Texas", "country": "United States", "cc": "us", "lat": 29.7604, "lon": -95.3698},
    {"name": "Miami", "state": "Florida", "country": "United States", "cc": "us", "lat": 25.7617, "lon": -80.1918},
    {"name": "Orlando", "state": "Florida", "country": "United States", "cc": "us", "lat": 28.5383, "lon": -81.3792},
    {"name": "New York", "state": "New York", "country": "United States", "cc": "us", "lat": 40.7128, "lon": -74.0060},
    {"name": "Los Angeles", "state": "California", "country": "United States", "cc": "us", "lat": 34.0522, "lon": -118.2437},
    {"name": "San Francisco", "state": "California", "country": "United States", "cc": "us", "lat": 37.7749, "lon": -122.4194},
    {"name": "San Diego", "state": "California", "country": "United States", "cc": "us", "lat": 32.7157, "lon": -117.1611},
    {"name": "Chicago", "state": "Illinois", "country": "United States", "cc": "us", "lat": 41.8781, "lon": -87.6298},
    {"name": "Phoenix", "state": "Arizona", "country": "United States", "cc": "us", "lat": 33.4484, "lon": -112.0740},
    {"name": "Seattle", "state": "Washington", "country": "United States", "cc": "us", "lat": 47.6062, "lon": -122.3321},
    {"name": "Denver", "state": "Colorado", "country": "United States", "cc": "us", "lat": 39.7392, "lon": -104.9903},
    {"name": "Atlanta", "state": "Georgia", "country": "United States", "cc": "us", "lat": 33.7490, "lon": -84.3880},
    {"name": "Boston", "state": "Massachusetts", "country": "United States", "cc": "us", "lat": 42.3601, "lon": -71.0589},
    {"name": "Las Vegas", "state": "Nevada", "country": "United States", "cc": "us", "lat": 36.1699, "lon": -115.1398},
    # United Kingdom
    {"name": "London", "state": "England", "country": "United Kingdom", "cc": "uk", "lat": 51.5074, "lon": -0.1278},
    {"name": "Manchester", "state": "England", "country": "United Kingdom", "cc": "uk", "lat": 53.4808, "lon": -2.2426},
    {"name": "Edinburgh", "state": "Scotland", "country": "United Kingdom", "cc": "uk", "lat": 55.9533, "lon": -3.1883},
    # Canada
    {"name": "Toronto", "state": "Ontario", "country": "Canada", "cc": "ca", "lat": 43.6532, "lon": -79.3832},
    {"name": "Vancouver", "state": "British Columbia", "country": "Canada", "cc": "ca", "lat": 49.2827, "lon": -123.1207},
    {"name": "Montreal", "state": "Quebec", "country": "Canada", "cc": "ca", "lat": 45.5017, "lon": -73.5673},
    # Australia
    {"name": "Sydney", "state": "New South Wales", "country": "Australia", "cc": "au", "lat": -33.8688, "lon": 151.2093},
    {"name": "Melbourne", "state": "Victoria", "country": "Australia", "cc": "au", "lat": -37.8136, "lon": 144.9631},
    {"name": "Brisbane", "state": "Queensland", "country": "Australia", "cc": "au", "lat": -27.4698, "lon": 153.0251},
    # Europe, Asia & Middle East
    {"name": "Dubai", "state": "Dubai", "country": "United Arab Emirates", "cc": "ae", "lat": 25.2048, "lon": 55.2708},
    {"name": "Singapore", "state": "Central", "country": "Singapore", "cc": "sg", "lat": 1.3521, "lon": 103.8198},
    {"name": "Tokyo", "state": "Tokyo", "country": "Japan", "cc": "jp", "lat": 35.6762, "lon": 139.6503},
    {"name": "Paris", "state": "Ile-de-France", "country": "France", "cc": "fr", "lat": 48.8566, "lon": 2.3522},
    {"name": "Berlin", "state": "Berlin", "country": "Germany", "cc": "de", "lat": 52.5200, "lon": 13.4050},
    {"name": "Mumbai", "state": "Maharashtra", "country": "India", "cc": "in", "lat": 19.0760, "lon": 72.8777},
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def slugify(value: str) -> str:
    """Convert text into a clean URL slug."""
    return re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-") or "location"


def city_path(city: Dict[str, Any]) -> str:
    """Return the relative URL path for a city page."""
    return f"/{city['cc']}/{slugify(city['state'])}/{slugify(city['name'])}/"


def decode_wmo(code: int) -> str:
    """Map an Open-Meteo WMO weather code to a human-readable condition."""
    if code == 0:
        return "Clear Sky"
    if code <= 3:
        return "Partly Cloudy"
    if code <= 48:
        return "Fog / Haze"
    if code <= 57:
        return "Drizzle"
    if code <= 67:
        return "Rain"
    if code <= 77:
        return "Snow"
    if code <= 82:
        return "Rain Showers"
    if code <= 86:
        return "Snow Showers"
    return "Thunderstorm"


def get_gtm_head_snippet() -> str:
    """Google Tag Manager <head> snippet."""
    return f"""  <!-- Google Tag Manager -->
  <script>(function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':
  new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],
  j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=
  'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);
  }})(window,document,'script','dataLayer','{GTM_ID}');</script>
  <!-- End Google Tag Manager -->"""


def get_gtm_body_snippet() -> str:
    """Google Tag Manager <body> <noscript> iframe snippet."""
    return f"""  <!-- Google Tag Manager (noscript) -->
  <noscript><iframe src="https://www.googletagmanager.com/ns.html?id={GTM_ID}"
  height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>
  <!-- End Google Tag Manager (noscript) -->"""


def get_header_html(active_page: str = "") -> str:
    """Return a consistent, responsive sticky top navigation header with mobile menu."""
    def nav_cls(name: str) -> str:
        if active_page == name:
            return "text-sky-600 font-semibold"
        return "text-slate-600 hover:text-slate-900 font-medium transition"

    return f"""  <header class="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-slate-200">
    <div class="max-w-5xl mx-auto px-4 h-16 flex items-center justify-between gap-4">
      <a href="/" class="flex items-center gap-2 shrink-0">
        <span class="w-8 h-8 rounded-lg bg-gradient-to-br from-sky-500 to-indigo-600 flex items-center justify-center text-white font-extrabold text-sm shadow-sm">C</span>
        <span class="font-extrabold text-xl tracking-tight text-slate-900">climi<span class="text-sky-600">.net</span></span>
      </a>
      <nav aria-label="Main navigation" class="hidden sm:flex items-center gap-6 text-sm">
        <a href="/" class="{nav_cls('home')}">Home</a>
        <a href="/#cities" class="{nav_cls('cities')}">Cities</a>
        <a href="/about/" class="{nav_cls('about')}">About</a>
        <a href="/contact/" class="{nav_cls('contact')}">Contact</a>
      </nav>
      <button type="button" aria-label="Toggle menu" aria-expanded="false" onclick="const m=document.getElementById('mobileMenu');const open=m.classList.toggle('hidden');this.setAttribute('aria-expanded',String(!open));" class="sm:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100 hover:text-slate-900 transition">
        <svg class="w-6 h-6" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M4 6h16M4 12h16M4 18h16"/></svg>
      </button>
    </div>
    <nav id="mobileMenu" aria-label="Mobile navigation" class="hidden sm:hidden border-t border-slate-100 bg-white px-4 py-3 space-y-2 text-sm shadow-sm">
      <a href="/" class="block py-1.5 {nav_cls('home')}">Home</a>
      <a href="/#cities" class="block py-1.5 {nav_cls('cities')}">Cities</a>
      <a href="/about/" class="block py-1.5 {nav_cls('about')}">About</a>
      <a href="/contact/" class="block py-1.5 {nav_cls('contact')}">Contact</a>
    </nav>
  </header>"""


def get_footer_html() -> str:
    """Return a clean, responsive 3-column footer shared across all pages."""
    year = datetime.now(timezone.utc).year
    return f"""  <footer class="border-t border-slate-200 bg-white mt-14">
    <div class="max-w-5xl mx-auto px-4 py-10 grid grid-cols-1 sm:grid-cols-3 gap-8 text-sm">
      <div>
        <a href="/" class="font-extrabold text-lg text-slate-900">climi<span class="text-sky-600">.net</span></a>
        <p class="text-xs text-slate-500 mt-2 leading-relaxed">Live local weather, 7-day forecasts, UV index, and US air quality (AQI) updated hourly for cities worldwide.</p>
      </div>
      <div>
        <h3 class="font-bold text-slate-900 mb-3 text-xs uppercase tracking-wider">Popular Cities</h3>
        <ul class="space-y-1.5 text-xs text-slate-600">
          <li><a href="/us/texas/austin/" class="hover:text-sky-600">Austin, TX</a></li>
          <li><a href="/us/new-york/new-york/" class="hover:text-sky-600">New York, NY</a></li>
          <li><a href="/uk/england/london/" class="hover:text-sky-600">London, UK</a></li>
          <li><a href="/ca/ontario/toronto/" class="hover:text-sky-600">Toronto, CA</a></li>
          <li><a href="/au/new-south-wales/sydney/" class="hover:text-sky-600">Sydney, AU</a></li>
        </ul>
      </div>
      <div>
        <h3 class="font-bold text-slate-900 mb-3 text-xs uppercase tracking-wider">Company &amp; Legal</h3>
        <ul class="space-y-1.5 text-xs text-slate-600">
          <li><a href="/about/" class="hover:text-sky-600">About Us</a></li>
          <li><a href="/contact/" class="hover:text-sky-600">Contact</a></li>
          <li><a href="/privacy-policy/" class="hover:text-sky-600">Privacy Policy</a></li>
          <li><a href="/sitemap.xml" class="hover:text-sky-600">Sitemap</a></li>
        </ul>
      </div>
    </div>
    <div class="border-t border-slate-100 py-4 text-center text-xs text-slate-400">
      &copy; {year} climi.net &mdash; Powered by Open-Meteo API
    </div>
  </footer>"""


def fetch_json(url: str) -> Any:
    """Fetch and parse JSON from a URL with a sensible User-Agent and timeout."""
    req = urllib.request.Request(url, headers={"User-Agent": "ClimiBot/1.0 (+https://climi.net)"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


# ---------------------------------------------------------------------------
# Data Fetching (Batched Open-Meteo Calls)
# ---------------------------------------------------------------------------
def fetch_all_city_data(cities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Fetch weather and US AQI for all cities in batched requests."""
    lats = ",".join(str(c["lat"]) for c in cities)
    lons = ",".join(str(c["lon"]) for c in cities)

    weather_url = (
        f"https://api.open-meteo.com/v1/forecast?latitude={lats}&longitude={lons}"
        "&current=temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m"
        "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,uv_index_max"
        "&timezone=auto"
    )
    aqi_url = (
        f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={lats}&longitude={lons}"
        "&current=us_aqi"
    )

    try:
        weather_batch = fetch_json(weather_url)
        if isinstance(weather_batch, dict):
            weather_batch = [weather_batch]
    except Exception as exc:
        print(f"[WARN] Weather batch failed: {exc}")
        weather_batch = [{}] * len(cities)

    try:
        aqi_batch = fetch_json(aqi_url)
        if isinstance(aqi_batch, dict):
            aqi_batch = [aqi_batch]
    except Exception as exc:
        print(f"[WARN] AQI batch failed: {exc}")
        aqi_batch = [{}] * len(cities)

    enriched: List[Dict[str, Any]] = []
    for idx, city in enumerate(cities):
        w = weather_batch[idx] if idx < len(weather_batch) else {}
        a = aqi_batch[idx] if idx < len(aqi_batch) else {}
        enriched.append({"city": city, "weather": w, "aqi": a})
    return enriched


# ---------------------------------------------------------------------------
# Renderers
# ---------------------------------------------------------------------------
def render_city_html(city: Dict[str, Any], weather: Dict[str, Any], aqi_data: Dict[str, Any]) -> str:
    """Render a single pre-rendered, responsive, schema-enabled city page."""
    rel_url = city_path(city)
    canonical = f"{SITE_URL}{rel_url}"
    cur = weather.get("current", {}) or {}
    daily = weather.get("daily", {}) or {}
    aqi_val = (aqi_data.get("current", {}) or {}).get("us_aqi", "N/A")

    temp_c = cur.get("temperature_2m")
    feels_c = cur.get("apparent_temperature")
    humidity = cur.get("relative_humidity_2m", "N/A")
    wind_kmh = cur.get("wind_speed_10m")
    wmo_code = cur.get("weather_code", 0)
    condition = decode_wmo(wmo_code) if wmo_code is not None else "Clear"
    uv_max = (daily.get("uv_index_max") or [0])[0] or 0
    rain_today = (daily.get("precipitation_probability_max") or [0])[0] or 0

    temp_str = f"{round(temp_c)}°C" if isinstance(temp_c, (int, float)) else "--"
    feels_str = f"{round(feels_c)}°C" if isinstance(feels_c, (int, float)) else "--"
    wind_str = f"{round(wind_kmh)} km/h" if isinstance(wind_kmh, (int, float)) else "--"

    # Build 7-day forecast rows
    times = daily.get("time") or []
    hi_list = daily.get("temperature_2m_max") or []
    lo_list = daily.get("temperature_2m_min") or []
    rain_list = daily.get("precipitation_probability_max") or []
    rows_html = ""
    for i, day_str in enumerate(times[:7]):
        hi = f"{round(hi_list[i])}°C" if i < len(hi_list) and hi_list[i] is not None else "--"
        lo = f"{round(lo_list[i])}°C" if i < len(lo_list) and lo_list[i] is not None else "--"
        rp = f"{rain_list[i]}%" if i < len(rain_list) and rain_list[i] is not None else "0%"
        rows_html += (
            f'<tr class="hover:bg-slate-50">'
            f'<td class="py-2.5 px-4 font-medium text-slate-900 whitespace-nowrap">{day_str}</td>'
            f'<td class="py-2.5 px-4 text-sky-700 whitespace-nowrap">{rp}</td>'
            f'<td class="py-2.5 px-4 font-semibold whitespace-nowrap">{hi} <span class="text-slate-400 font-normal">/ {lo}</span></td>'
            f'</tr>'
        )

    updated_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    meta_desc = (
        f"Live weather in {city['name']}, {city['state']}: {temp_str} ({condition}), "
        f"UV index {uv_max}, rain chance {rain_today}%, US AQI {aqi_val}, and 7-day forecast."
    )

    schema_obj = [
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE_URL}/"},
                {"@type": "ListItem", "position": 2, "name": f"{city['name']}, {city['state']}", "item": canonical},
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": f"What is the weather in {city['name']} right now?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": f"It is currently {temp_str} ({condition}) in {city['name']}, {city['state']} with humidity at {humidity}% and wind speed of {wind_str}.",
                    },
                },
                {
                    "@type": "Question",
                    "name": f"What is the air quality index (AQI) in {city['name']} today?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": f"The current US Air Quality Index (AQI) in {city['name']} is {aqi_val}.",
                    },
                },
            ],
        },
    ]
    schema_json = json.dumps(schema_obj, indent=2)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{city['name']}, {city['state']} Weather, UV Index &amp; Air Quality | climi.net</title>
  <meta name="description" content="{meta_desc}" />
  <link rel="canonical" href="{canonical}" />
  <script type="application/ld+json">{schema_json}</script>
{get_gtm_head_snippet()}
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50 text-slate-900 font-sans antialiased overflow-x-hidden">
{get_gtm_body_snippet()}
{get_header_html('cities')}
  <main class="max-w-5xl mx-auto px-4 py-6 sm:py-10 space-y-6">
    <nav aria-label="Breadcrumb" class="text-xs text-slate-500 flex items-center gap-1.5 flex-wrap">
      <a href="/" class="hover:text-sky-600">Home</a>
      <span>/</span>
      <span class="text-slate-800 font-medium">{city['name']}, {city['state']}</span>
    </nav>

    <section class="bg-gradient-to-br from-slate-900 to-sky-950 text-white rounded-2xl p-5 sm:p-8 shadow-md">
      <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
        <span class="text-xs font-semibold text-sky-300">Updated {updated_iso}</span>
        <span class="text-xs bg-white/10 px-2.5 py-0.5 rounded-full">{city['country']}</span>
      </div>
      <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 class="text-2xl sm:text-4xl font-extrabold">{city['name']}, {city['state']} Weather</h1>
          <p class="text-sm text-slate-300 mt-1">{condition} &bull; Feels like {feels_str}</p>
        </div>
        <div class="text-4xl sm:text-5xl font-extrabold tracking-tight">{temp_str}</div>
      </div>
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-6 text-xs">
        <div class="bg-white/10 rounded-xl p-3"><div class="text-slate-300">Humidity</div><div class="font-bold text-base mt-0.5">{humidity}%</div></div>
        <div class="bg-white/10 rounded-xl p-3"><div class="text-slate-300">Wind</div><div class="font-bold text-base mt-0.5">{wind_str}</div></div>
        <div class="bg-white/10 rounded-xl p-3"><div class="text-slate-300">UV Index</div><div class="font-bold text-base mt-0.5">{uv_max}</div></div>
        <div class="bg-white/10 rounded-xl p-3"><div class="text-slate-300">US AQI</div><div class="font-bold text-base mt-0.5">{aqi_val}</div></div>
      </div>
    </section>

    <section class="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm">
      <div class="p-4 border-b border-slate-100"><h2 class="font-bold text-lg">7-Day Forecast in {city['name']}</h2></div>
      <div class="overflow-x-auto">
        <table class="w-full min-w-[320px] text-sm text-left">
          <thead class="bg-slate-50 text-xs uppercase text-slate-500">
            <tr><th class="py-2.5 px-4">Date</th><th class="py-2.5 px-4">Rain Chance</th><th class="py-2.5 px-4">High / Low</th></tr>
          </thead>
          <tbody class="divide-y divide-slate-100">{rows_html}</tbody>
        </table>
      </div>
    </section>

    <section class="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-3">
      <h2 class="font-bold text-lg">Frequently Asked Questions</h2>
      <div>
        <h3 class="text-sm font-semibold text-slate-900">What is the weather in {city['name']} right now?</h3>
        <p class="text-xs text-slate-600 mt-1">It is currently {temp_str} ({condition}) in {city['name']}, {city['state']} with humidity at {humidity}% and wind speed of {wind_str}.</p>
      </div>
      <div>
        <h3 class="text-sm font-semibold text-slate-900">What is the air quality index (AQI) in {city['name']} today?</h3>
        <p class="text-xs text-slate-600 mt-1">The current US Air Quality Index (AQI) in {city['name']} is {aqi_val}.</p>
      </div>
    </section>
  </main>
{get_footer_html()}
</body>
</html>
"""


def render_static_page(slug: str, title: str, description: str, body_html: str) -> str:
    """Render an AdSense-ready trust page (/about/, /privacy-policy/, /contact/)."""
    canonical = f"{SITE_URL}/{slug}/"
    active_key = "about" if slug == "about" else "contact" if slug == "contact" else ""
    schema_obj = [
        {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": title,
            "url": canonical,
            "description": description,
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE_URL}/"},
                {"@type": "ListItem", "position": 2, "name": title, "item": canonical},
            ],
        },
    ]
    schema_json = json.dumps(schema_obj, indent=2)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} | climi.net</title>
  <meta name="description" content="{description}" />
  <link rel="canonical" href="{canonical}" />
  <script type="application/ld+json">{schema_json}</script>
{get_gtm_head_snippet()}
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50 text-slate-900 font-sans antialiased overflow-x-hidden">
{get_gtm_body_snippet()}
{get_header_html(active_key)}
  <main class="max-w-3xl mx-auto px-4 py-8 sm:py-12">
    <div class="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-sm space-y-4">
      <h1 class="text-2xl sm:text-3xl font-extrabold text-slate-900">{title}</h1>
      <div class="text-sm text-slate-600 leading-relaxed space-y-4">
        {body_html}
      </div>
    </div>
  </main>
{get_footer_html()}
</body>
</html>
"""


def render_homepage(enriched_cities: List[Dict[str, Any]]) -> str:
    """Render the responsive homepage with live auto-location, global search, and 31-city directory."""
    cards_html = ""
    for item in enriched_cities:
        c = item["city"]
        cur = item["weather"].get("current", {}) or {}
        aqi = (item["aqi"].get("current", {}) or {}).get("us_aqi", "N/A")
        temp = cur.get("temperature_2m")
        temp_str = f"{round(temp)}°C" if isinstance(temp, (int, float)) else "--"
        cards_html += (
            f'<a href="{city_path(c)}" class="block bg-white rounded-xl border border-slate-200 p-4 '
            f'hover:border-sky-400 hover:shadow-sm transition">'
            f'<div class="flex items-center justify-between gap-2">'
            f'<div class="min-w-0">'
            f'<div class="font-bold text-slate-900 truncate">{c["name"]}, {c["state"]}</div>'
            f'<div class="text-xs text-slate-500">{c["country"]} &bull; AQI {aqi}</div>'
            f'</div>'
            f'<div class="text-xl font-extrabold text-sky-700 shrink-0">{temp_str}</div>'
            f'</div>'
            f'</a>'
        )

    schema_obj = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": "climi.net",
            "url": f"{SITE_URL}/",
            "description": "Instant live weather, 7-day forecasts, UV index, rain chance, and US air quality (AQI) for your location and major cities worldwide.",
        },
        {
            "@context": "https://schema.org",
            "@type": "Organization",
            "name": "climi.net",
            "url": f"{SITE_URL}/",
        },
    ]
    schema_json = json.dumps(schema_obj, indent=2)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Live Weather, 7-Day Forecast, UV Index &amp; Air Quality | climi.net</title>
  <meta name="description" content="Get instant local weather, 7-day forecasts, UV index, rain chance, and US air quality (AQI) for your current location or any city worldwide." />
  <link rel="canonical" href="{SITE_URL}/" />
  <script type="application/ld+json">{schema_json}</script>
{get_gtm_head_snippet()}
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50 text-slate-900 font-sans antialiased overflow-x-hidden">
{get_gtm_body_snippet()}
{get_header_html('home')}
  <div class="max-w-5xl mx-auto px-4 py-6 sm:py-10">
    <!-- Hero & Global Search Bar -->
    <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
      <div>
        <h1 class="text-2xl sm:text-3xl font-extrabold">Live Weather &amp; Air Quality</h1>
        <p class="text-sm text-slate-600 mt-1 max-w-2xl">Instant local weather, UV index, rain chance, and US AQI for your location or any city worldwide.</p>
      </div>
      <div class="relative w-full md:w-80 shrink-0">
        <form id="searchForm" class="flex gap-2">
          <input id="citySearch" type="text" autocomplete="off" placeholder="Search any city worldwide..." class="w-full text-sm bg-white border border-slate-300 rounded-xl px-3.5 py-2.5 focus:outline-none focus:ring-2 focus:ring-sky-500" />
          <button type="submit" class="bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold px-4 py-2.5 rounded-xl transition cursor-pointer shrink-0">Go</button>
        </form>
        <div id="searchDropdown" class="hidden absolute left-0 right-0 mt-1.5 bg-white border border-slate-200 rounded-xl shadow-lg overflow-hidden z-30 max-h-72 overflow-y-auto"></div>
      </div>
    </div>

    <!-- Live Detected / Searched Location Card -->
    <section id="liveCard" class="mt-6 bg-gradient-to-br from-slate-900 to-sky-950 text-white rounded-2xl p-5 sm:p-6 shadow-md">
      <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
        <span id="liveBadge" class="text-xs font-semibold text-sky-300">Detecting your location...</span>
        <button id="useGpsBtn" type="button" class="text-xs font-semibold bg-white/10 hover:bg-white/20 px-3 py-1 rounded-full transition cursor-pointer">Use My Location</button>
      </div>
      <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-3 sm:gap-4">
        <div class="min-w-0">
          <h2 id="liveCityName" class="text-xl sm:text-3xl font-extrabold break-words">Loading weather...</h2>
          <p id="liveSubtitle" class="text-xs text-slate-300 mt-1">Fetching live temperature, wind, UV index &amp; air quality.</p>
        </div>
        <div id="liveTemp" class="text-4xl sm:text-5xl font-extrabold tracking-tight shrink-0">--</div>
      </div>
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-5 text-xs">
        <div class="bg-white/10 rounded-xl p-3"><div class="text-slate-300">Humidity</div><div id="liveHumidity" class="font-bold text-base mt-0.5">--</div></div>
        <div class="bg-white/10 rounded-xl p-3"><div class="text-slate-300">Wind</div><div id="liveWind" class="font-bold text-base mt-0.5">--</div></div>
        <div class="bg-white/10 rounded-xl p-3"><div class="text-slate-300">UV Index</div><div id="liveUV" class="font-bold text-base mt-0.5">--</div></div>
        <div class="bg-white/10 rounded-xl p-3"><div class="text-slate-300">US AQI</div><div id="liveAQI" class="font-bold text-base mt-0.5">--</div></div>
      </div>
    </section>

    <!-- Pre-rendered City Directory for SEO -->
    <section id="cities" class="mt-10 scroll-mt-20">
      <div class="flex items-center justify-between gap-2 mb-4">
        <h2 class="text-xl font-extrabold text-slate-900">Global City Forecasts</h2>
        <span class="text-xs text-slate-500">{len(enriched_cities)} cities updated hourly</span>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {cards_html}
      </div>
    </section>
  </div>
{get_footer_html()}
  <script>
    const liveBadge = document.getElementById('liveBadge');
    const liveCityName = document.getElementById('liveCityName');
    const liveSubtitle = document.getElementById('liveSubtitle');
    const liveTemp = document.getElementById('liveTemp');
    const liveHumidity = document.getElementById('liveHumidity');
    const liveWind = document.getElementById('liveWind');
    const liveUV = document.getElementById('liveUV');
    const liveAQI = document.getElementById('liveAQI');
    const searchForm = document.getElementById('searchForm');
    const searchInput = document.getElementById('citySearch');
    const searchDropdown = document.getElementById('searchDropdown');
    const useGpsBtn = document.getElementById('useGpsBtn');

    function wmoText(code) {{
      if (code === 0) return 'Clear Sky';
      if (code <= 3) return 'Partly Cloudy';
      if (code <= 48) return 'Fog / Haze';
      if (code <= 57) return 'Drizzle';
      if (code <= 67) return 'Rain';
      if (code <= 77) return 'Snow';
      if (code <= 82) return 'Rain Showers';
      return 'Thunderstorm';
    }}

    async function loadLiveWeather(lat, lon, label, badgeText) {{
      liveBadge.textContent = badgeText || 'Live weather';
      liveCityName.textContent = label;
      try {{
        const [wRes, aRes] = await Promise.all([
          fetch(`https://api.open-meteo.com/v1/forecast?latitude=${{lat}}&longitude=${{lon}}&current=temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m&daily=uv_index_max&timezone=auto`),
          fetch(`https://air-quality-api.open-meteo.com/v1/air-quality?latitude=${{lat}}&longitude=${{lon}}&current=us_aqi`)
        ]);
        const w = await wRes.json();
        const a = aRes.ok ? await aRes.json() : null;
        const c = w.current || {{}};
        const uv = (w.daily && w.daily.uv_index_max && w.daily.uv_index_max[0]) || 0;
        const aqi = (a && a.current && a.current.us_aqi != null) ? a.current.us_aqi : 'N/A';

        liveTemp.textContent = c.temperature_2m != null ? `${{Math.round(c.temperature_2m)}}°C` : '--';
        liveSubtitle.textContent = `${{wmoText(c.weather_code)}} • Feels like ${{c.apparent_temperature != null ? Math.round(c.apparent_temperature) + '°C' : '--'}}`;
        liveHumidity.textContent = c.relative_humidity_2m != null ? `${{c.relative_humidity_2m}}%` : '--';
        liveWind.textContent = c.wind_speed_10m != null ? `${{Math.round(c.wind_speed_10m)}} km/h` : '--';
        liveUV.textContent = Math.round(uv);
        liveAQI.textContent = aqi;
      }} catch (err) {{
        liveSubtitle.textContent = 'Could not load live weather right now. Please try again.';
      }}
    }}

    async function detectByIP() {{
      try {{
        const res = await fetch('https://ipapi.co/json/');
        const data = await res.json();
        if (data && data.latitude && data.longitude) {{
          const label = [data.city, data.country_name].filter(Boolean).join(', ') || 'Your Location';
          loadLiveWeather(data.latitude, data.longitude, label, 'Detected near you');
          return;
        }}
      }} catch (e) {{}}
      loadLiveWeather(40.7128, -74.0060, 'New York, United States', 'Default city');
    }}

    useGpsBtn.addEventListener('click', () => {{
      if (!navigator.geolocation) return detectByIP();
      liveBadge.textContent = 'Requesting GPS...';
      navigator.geolocation.getCurrentPosition(
        (pos) => loadLiveWeather(pos.coords.latitude, pos.coords.longitude, 'Your Exact Location', 'GPS detected'),
        () => detectByIP()
      );
    }});

    let timer = null;
    async function runSearch(query, autoSelectFirst) {{
      if (query.length < 2) {{
        searchDropdown.classList.add('hidden');
        return;
      }}
      searchDropdown.innerHTML = '<div class="px-4 py-3 text-xs text-slate-500">Searching...</div>';
      searchDropdown.classList.remove('hidden');
      try {{
        const res = await fetch(`https://geocoding-api.open-meteo.com/v1/search?name=${{encodeURIComponent(query)}}&count=6&language=en&format=json`);
        const data = await res.json();
        if (!data.results || !data.results.length) {{
          searchDropdown.innerHTML = `<div class="px-4 py-3 text-xs text-slate-500">No cities found for "${{query}}".</div>`;
          return;
        }}
        if (autoSelectFirst) {{
          const first = data.results[0];
          searchDropdown.classList.add('hidden');
          const lbl = [first.name, first.admin1, first.country].filter(Boolean).join(', ');
          loadLiveWeather(first.latitude, first.longitude, lbl, 'Search result');
          return;
        }}
        searchDropdown.innerHTML = data.results.map(item => `
          <button type="button" data-lat="${{item.latitude}}" data-lon="${{item.longitude}}" data-label="${{[item.name, item.admin1, item.country].filter(Boolean).join(', ')}}" class="w-full text-left px-4 py-2.5 hover:bg-sky-50 border-b border-slate-100 last:border-b-0 cursor-pointer">
            <div class="text-sm font-semibold text-slate-900">${{item.name}}</div>
            <div class="text-xs text-slate-500">${{[item.admin1, item.country].filter(Boolean).join(', ')}}</div>
          </button>
        `).join('');
      }} catch (err) {{
        searchDropdown.innerHTML = '<div class="px-4 py-3 text-xs text-rose-600">Search temporarily unavailable.</div>';
      }}
    }}

    searchInput.addEventListener('input', () => {{
      clearTimeout(timer);
      timer = setTimeout(() => runSearch(searchInput.value.trim(), false), 300);
    }});

    searchForm.addEventListener('submit', (e) => {{
      e.preventDefault();
      clearTimeout(timer);
      runSearch(searchInput.value.trim(), true);
    }});

    searchDropdown.addEventListener('click', (e) => {{
      const btn = e.target.closest('button[data-lat]');
      if (!btn) return;
      searchDropdown.classList.add('hidden');
      searchInput.value = '';
      loadLiveWeather(parseFloat(btn.dataset.lat), parseFloat(btn.dataset.lon), btn.dataset.label, 'Search result');
    }});

    document.addEventListener('click', (e) => {{
      if (!searchForm.contains(e.target) && !searchDropdown.contains(e.target)) {{
        searchDropdown.classList.add('hidden');
      }}
    }});

    detectByIP();
  </script>
</body>
</html>
"""


def write_file(path: str, content: str) -> None:
    """Create parent directories if needed and write UTF-8 content to path."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)


def main() -> None:
    """Generate the entire climi.net static site inside dist/."""
    print(f"Building climi.net for {len(CITIES)} cities...")
    enriched = fetch_all_city_data(CITIES)

    sitemap_urls: List[str] = [f"{SITE_URL}/"]

    # 1. Homepage
    write_file(os.path.join(OUT_DIR, "index.html"), render_homepage(enriched))

    # 2. City pages
    for item in enriched:
        city = item["city"]
        rel = city_path(city).strip("/")
        out_path = os.path.join(OUT_DIR, rel, "index.html")
        write_file(out_path, render_city_html(city, item["weather"], item["aqi"]))
        sitemap_urls.append(f"{SITE_URL}/{rel}/")

    # 3. Trust / AdSense-ready pages
    trust_pages = [
        (
            "about",
            "About Us",
            "Learn about climi.net, our hourly weather data sources, and our mission to provide fast, accurate global forecasts.",
            "<p><strong>climi.net</strong> is a fast, lightweight global weather and air quality platform providing hourly updated forecasts, UV index, rain probability, and US AQI ratings for cities worldwide.</p><p>Our weather and air quality data is powered by the Open-Meteo API, delivering clean, reliable forecasts optimized for both desktop and mobile devices.</p>",
        ),
        (
            "privacy-policy",
            "Privacy Policy",
            "Read the climi.net privacy policy covering analytics, cookies, and third-party advertising.",
            "<p>Your privacy matters to us. <strong>climi.net</strong> uses Google Tag Manager and analytics tools to understand aggregate site traffic and improve user experience.</p><p>When you click <em>Use My Location</em>, your browser shares coordinates directly with the Open-Meteo API to display local weather; we do not store your precise location on any server.</p><p>Third-party ad partners (such as Google AdSense) may use cookies to serve relevant advertisements. You can manage cookie preferences anytime in your browser settings.</p>",
        ),
        (
            "contact",
            "Contact Us",
            "Get in touch with the climi.net team for feedback, partnerships, or city requests.",
            "<p>Have a question, feedback, or want to request a new city on <strong>climi.net</strong>? Reach out to our team anytime:</p><p class=\"font-semibold text-slate-900\">Email: <a href=\"mailto:hello@climi.net\" class=\"text-sky-600 hover:underline\">hello@climi.net</a></p>",
        ),
    ]
    for slug, title, desc, body_html in trust_pages:
        write_file(os.path.join(OUT_DIR, slug, "index.html"), render_static_page(slug, title, desc, body_html))
        sitemap_urls.append(f"{SITE_URL}/{slug}/")

    # 4. Sitemap.xml
    lastmod = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    url_entries = "\n".join(
        f"  <url><loc>{u}</loc><lastmod>{lastmod}</lastmod><changefreq>hourly</changefreq></url>"
        for u in sitemap_urls
    )
    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{url_entries}\n"
        "</urlset>\n"
    )
    write_file(os.path.join(OUT_DIR, "sitemap.xml"), sitemap_xml)

    # 5. robots.txt
    robots_txt = f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n"
    write_file(os.path.join(OUT_DIR, "robots.txt"), robots_txt)

    print(f"Done! Generated {len(sitemap_urls)} pages + sitemap.xml + robots.txt in '{OUT_DIR}/'.")


if __name__ == "__main__":
    main()
