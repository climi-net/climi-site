#!/usr/bin/env python3
"""
Climi — Programmatic SEO Static Site Generator
--------------------------------------------------
Fetches live weather & AQI from Open-Meteo (no API key required)
and generates pre-rendered, Google-indexable HTML pages + sitemap.xml.

Usage:
    python3 generate_climi_seo.py

Output:
    ./dist/{cc}/{state}/{city}/index.html
    ./dist/sitemap.xml
    ./dist/index.html  (Directory hub linking all city pages)
"""

import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

DOMAIN = "https://climi.net"
OUTPUT_DIR = Path("dist")
GTM_CONTAINER_ID = "GTM-57VLHPRJ"

# Expanded Tier 1 & Global city hubs (easily scale to 500+ via cities.json)
CITIES = [
    # United States (Tier 1 Primary)
    {"name": "Austin", "state": "Texas", "cc": "us", "country": "United States", "lat": 30.2672, "lon": -97.7431},
    {"name": "Dallas", "state": "Texas", "cc": "us", "country": "United States", "lat": 32.7767, "lon": -96.7970},
    {"name": "Houston", "state": "Texas", "cc": "us", "country": "United States", "lat": 29.7604, "lon": -95.3698},
    {"name": "Miami", "state": "Florida", "cc": "us", "country": "United States", "lat": 25.7617, "lon": -80.1918},
    {"name": "Orlando", "state": "Florida", "cc": "us", "country": "United States", "lat": 28.5383, "lon": -81.3792},
    {"name": "New York", "state": "New York", "cc": "us", "country": "United States", "lat": 40.7128, "lon": -74.0060},
    {"name": "Los Angeles", "state": "California", "cc": "us", "country": "United States", "lat": 34.0522, "lon": -118.2437},
    {"name": "San Francisco", "state": "California", "cc": "us", "country": "United States", "lat": 37.7749, "lon": -122.4194},
    {"name": "Chicago", "state": "Illinois", "cc": "us", "country": "United States", "lat": 41.8781, "lon": -87.6298},
    {"name": "Denver", "state": "Colorado", "cc": "us", "country": "United States", "lat": 39.7392, "lon": -104.9903},
    {"name": "Phoenix", "state": "Arizona", "cc": "us", "country": "United States", "lat": 33.4484, "lon": -112.0740},
    {"name": "Seattle", "state": "Washington", "cc": "us", "country": "United States", "lat": 47.6062, "lon": -122.3321},
    {"name": "Atlanta", "state": "Georgia", "cc": "us", "country": "United States", "lat": 33.7490, "lon": -84.3880},
    # United Kingdom
    {"name": "London", "state": "England", "cc": "uk", "country": "United Kingdom", "lat": 51.5074, "lon": -0.1278},
    {"name": "Manchester", "state": "England", "cc": "uk", "country": "United Kingdom", "lat": 53.4808, "lon": -2.2426},
    {"name": "Birmingham", "state": "England", "cc": "uk", "country": "United Kingdom", "lat": 52.4862, "lon": -1.8904},
    {"name": "Edinburgh", "state": "Scotland", "cc": "uk", "country": "United Kingdom", "lat": 55.9533, "lon": -3.1883},
    # Canada
    {"name": "Toronto", "state": "Ontario", "cc": "ca", "country": "Canada", "lat": 43.6532, "lon": -79.3832},
    {"name": "Vancouver", "state": "British Columbia", "cc": "ca", "country": "Canada", "lat": 49.2827, "lon": -123.1207},
    {"name": "Montreal", "state": "Quebec", "cc": "ca", "country": "Canada", "lat": 45.5017, "lon": -73.5673},
    {"name": "Calgary", "state": "Alberta", "cc": "ca", "country": "Canada", "lat": 51.0447, "lon": -114.0719},
    # Australia
    {"name": "Sydney", "state": "New South Wales", "cc": "au", "country": "Australia", "lat": -33.8688, "lon": 151.2093},
    {"name": "Melbourne", "state": "Victoria", "cc": "au", "country": "Australia", "lat": -37.8136, "lon": 144.9631},
    {"name": "Brisbane", "state": "Queensland", "cc": "au", "country": "Australia", "lat": -27.4698, "lon": 153.0251},
    {"name": "Perth", "state": "Western Australia", "cc": "au", "country": "Australia", "lat": -31.9505, "lon": 115.8605},
    # Global Hubs (Europe, Asia, Middle East)
    {"name": "Dublin", "state": "Leinster", "cc": "ie", "country": "Ireland", "lat": 53.3498, "lon": -6.2603},
    {"name": "Auckland", "state": "Auckland", "cc": "nz", "country": "New Zealand", "lat": -36.8485, "lon": 174.7633},
    {"name": "Dubai", "state": "Dubai", "cc": "ae", "country": "United Arab Emirates", "lat": 25.2048, "lon": 55.2708},
    {"name": "Singapore", "state": "Central", "cc": "sg", "country": "Singapore", "lat": 1.3521, "lon": 103.8198},
    {"name": "Mumbai", "state": "Maharashtra", "cc": "in", "country": "India", "lat": 19.0760, "lon": 72.8777},
    {"name": "Tokyo", "state": "Tokyo", "cc": "jp", "country": "Japan", "lat": 35.6762, "lon": 139.6503},
]


def slugify(text: str) -> str:
    """Convert a string into a clean URL slug."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower().strip()).strip("-")


def fetch_json(url: str) -> dict | list:
    """Fetch JSON data using only the Python standard library."""
    req = urllib.request.Request(url, headers={"User-Agent": "ClimiBot/1.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_batch_weather_and_aqi(cities: list[dict]) -> list[tuple[dict, int]]:
    """Fetch weather and US AQI for all cities in batched Open-Meteo API calls."""
    lats = ",".join(str(c["lat"]) for c in cities)
    lons = ",".join(str(c["lon"]) for c in cities)

    w_url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={lats}&longitude={lons}"
        f"&current=temperature_2m,relative_humidity_2m,apparent_temperature,wind_speed_10m"
        f"&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max,uv_index_max"
        f"&timezone=auto"
    )
    a_url = f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={lats}&longitude={lons}&current=us_aqi"

    w_raw = fetch_json(w_url)
    weather_list = w_raw if isinstance(w_raw, list) else [w_raw]

    aqi_list = [35] * len(cities)
    try:
        a_raw = fetch_json(a_url)
        a_items = a_raw if isinstance(a_raw, list) else [a_raw]
        aqi_list = [int(item.get("current", {}).get("us_aqi") or 35) for item in a_items]
    except Exception:
        pass

    return list(zip(weather_list, aqi_list))


def c_to_f(c: float) -> int:
    return round((c * 9) / 5 + 32)


def get_gtm_head_snippet() -> str:
    """Return the Google Tag Manager <head> snippet."""
    if not GTM_CONTAINER_ID:
        return ""
    return f"""  <!-- Google Tag Manager -->
  <script>(function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':
  new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],
  j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=
  'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);
  }})(window,document,'script','dataLayer','{GTM_CONTAINER_ID}');</script>
  <!-- End Google Tag Manager -->"""


def get_gtm_body_snippet() -> str:
    """Return the Google Tag Manager <body> <noscript> fallback snippet."""
    if not GTM_CONTAINER_ID:
        return ""
    return f"""  <!-- Google Tag Manager (noscript) -->
  <noscript><iframe src="https://www.googletagmanager.com/ns.html?id={GTM_CONTAINER_ID}"
  height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>
  <!-- End Google Tag Manager (noscript) -->"""


def get_header_html(active_page: str = "") -> str:
    """Return a consistent, responsive sticky top navigation header."""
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
      <nav aria-label="Main navigation" class="flex items-center gap-4 sm:gap-6 text-xs sm:text-sm">
        <a href="/" class="{nav_cls('home')}">Home</a>
        <a href="/#cities" class="{nav_cls('cities')}">Cities</a>
        <a href="/about/" class="{nav_cls('about')}">About</a>
        <a href="/contact/" class="{nav_cls('contact')}">Contact</a>
      </nav>
    </div>
  </header>"""


def get_footer_html() -> str:
    """Return a clean, SEO- and user-friendly multi-column site footer."""
    year = datetime.now(timezone.utc).year
    return f"""  <footer class="border-t border-slate-200 bg-white mt-14">
    <div class="max-w-5xl mx-auto px-4 py-10">
      <div class="grid grid-cols-1 sm:grid-cols-3 gap-8 text-sm">
        <div>
          <a href="/" class="inline-flex items-center gap-2">
            <span class="w-7 h-7 rounded-lg bg-gradient-to-br from-sky-500 to-indigo-600 flex items-center justify-center text-white font-extrabold text-xs">C</span>
            <span class="font-extrabold text-lg tracking-tight text-slate-900">climi<span class="text-sky-600">.net</span></span>
          </a>
          <p class="text-xs text-slate-500 mt-2.5 leading-relaxed max-w-xs">
            Fast, live local weather forecasts, 7-day outlooks, UV index ratings, and US Air Quality (AQI) updated hourly.
          </p>
        </div>
        <div>
          <h3 class="text-xs font-bold uppercase tracking-wider text-slate-900 mb-3">Popular Cities</h3>
          <ul class="space-y-2 text-xs text-slate-600">
            <li><a href="/us/new-york/new-york/" class="hover:text-sky-600 transition">New York Weather</a></li>
            <li><a href="/us/texas/austin/" class="hover:text-sky-600 transition">Austin Weather</a></li>
            <li><a href="/uk/england/london/" class="hover:text-sky-600 transition">London Weather</a></li>
            <li><a href="/in/maharashtra/mumbai/" class="hover:text-sky-600 transition">Mumbai Weather</a></li>
            <li><a href="/au/new-south-wales/sydney/" class="hover:text-sky-600 transition">Sydney Weather</a></li>
          </ul>
        </div>
        <div>
          <h3 class="text-xs font-bold uppercase tracking-wider text-slate-900 mb-3">Company &amp; Legal</h3>
          <ul class="space-y-2 text-xs text-slate-600">
            <li><a href="/about/" class="hover:text-sky-600 transition">About Us</a></li>
            <li><a href="/contact/" class="hover:text-sky-600 transition">Contact</a></li>
            <li><a href="/privacy-policy/" class="hover:text-sky-600 transition">Privacy Policy</a></li>
            <li><a href="/sitemap.xml" class="hover:text-sky-600 transition">Sitemap</a></li>
          </ul>
        </div>
      </div>
      <div class="border-t border-slate-100 mt-8 pt-6 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-500">
        <div>&copy; {year} <span class="font-semibold text-slate-800">climi.net</span>. All rights reserved.</div>
        <div>Live weather &amp; air quality data powered by Open-Meteo.</div>
      </div>
    </div>
  </footer>"""


def render_static_page(title: str, desc: str, slug: str, heading: str, body_html: str) -> str:
    """Render a clean, AdSense-ready trust page (About, Privacy Policy, Contact)."""
    canonical = f"{DOMAIN}/{slug}/"
    schema_data = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "name": title,
                "url": canonical,
                "description": desc,
                "isPartOf": {"@type": "WebSite", "name": "Climi.net", "url": f"{DOMAIN}/"},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{DOMAIN}/"},
                    {"@type": "ListItem", "position": 2, "name": heading, "item": canonical},
                ],
            },
        ],
    }
    schema_json = json.dumps(schema_data, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title} | Climi.net</title>
  <meta name="description" content="{desc}">
  <link rel="canonical" href="{canonical}">
  <script type="application/ld+json">{schema_json}</script>
{get_gtm_head_snippet()}
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50 text-slate-900 font-sans antialiased">
{get_gtm_body_snippet()}
{get_header_html(slug)}

  <main class="max-w-3xl mx-auto px-4 py-10">
    <nav class="text-xs text-slate-500 mb-4">
      <a href="/" class="hover:text-sky-600">Home</a> / <strong class="text-slate-800">{heading}</strong>
    </nav>
    <article class="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-sm space-y-4 text-sm text-slate-700 leading-relaxed">
      <h1 class="text-2xl sm:text-3xl font-extrabold text-slate-900">{heading}</h1>
      {body_html}
    </article>
  </main>

{get_footer_html()}
</body>
</html>
"""


def render_city_html(city: dict, weather: dict, aqi: int, canonical: str) -> str:
    """Render a single pre-rendered city SEO page with BreadcrumbList & FAQPage JSON-LD."""
    cur = weather.get("current", {})
    daily = weather.get("daily", {})

    temp_c = float(cur.get("temperature_2m", 20))
    humidity = int(cur.get("relative_humidity_2m", 50))
    wind_kmh = float(cur.get("wind_speed_10m", 10))
    uv_max = round(float((daily.get("uv_index_max") or [0])[0] or 0))
    updated_str = datetime.now(timezone.utc).strftime("%b %d, %Y %H:%M UTC")

    if city["cc"] == "us":
        temp_display = f"{c_to_f(temp_c)}°F"
        wind_display = f"{round(wind_kmh * 0.621371)} mph"
    else:
        temp_display = f"{round(temp_c)}°C"
        wind_display = f"{round(wind_kmh)} km/h"

    dates = daily.get("time") or []
    highs = daily.get("temperature_2m_max") or []
    lows = daily.get("temperature_2m_min") or []
    rains = daily.get("precipitation_probability_max") or []
    rain_today = int(rains[0] or 0) if rains else 0

    rows_html = ""
    for i, d_str in enumerate(dates[:7]):
        hi = float(highs[i]) if i < len(highs) else temp_c
        lo = float(lows[i]) if i < len(lows) else temp_c - 5
        rp = int(rains[i] or 0) if i < len(rains) else 0
        hi_lo = f"{c_to_f(hi)}°F / {c_to_f(lo)}°F" if city["cc"] == "us" else f"{round(hi)}°C / {round(lo)}°C"
        rows_html += (
            f"<tr>"
            f"<td class='py-2.5 px-4 font-medium text-slate-900'>{d_str}</td>"
            f"<td class='py-2.5 px-4 text-sky-700 font-medium'>{rp}%</td>"
            f"<td class='py-2.5 px-4 font-semibold'>{hi_lo}</td>"
            f"</tr>"
        )

    if aqi > 100:
        lead_title = f"Air Purifier & HVAC Pros in {city['name']}"
        lead_service = "Whole-Home Air Purification"
    elif temp_c <= 5:
        lead_title = f"Heating & Insulation Pros in {city['name']}"
        lead_service = "Heating & Pipe Insulation"
    elif rain_today >= 50:
        lead_title = f"Roofing & Leak Repair in {city['name']}"
        lead_service = "Roof Inspection & Leak Repair"
    else:
        lead_title = f"HVAC & AC Repair in {city['name']}"
        lead_service = "HVAC & AC Repair"

    schema_data = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{DOMAIN}/"},
                    {"@type": "ListItem", "position": 2, "name": city["name"], "item": canonical},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": f"What is the weather in {city['name']}, {city['state']} right now?",
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": f"Currently {temp_display} in {city['name']} with {humidity}% humidity, wind at {wind_display}, and a peak UV index of {uv_max}.",
                        },
                    },
                    {
                        "@type": "Question",
                        "name": f"How is the air quality in {city['name']} today?",
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": f"The current US Air Quality Index (AQI) in {city['name']} is {aqi}.",
                        },
                    },
                ],
            },
        ],
    }
    schema_json = json.dumps(schema_data, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{city['name']}, {city['state']} Weather, 7-Day Forecast &amp; AQI | Climi.net</title>
  <meta name="description" content="Live weather in {city['name']}, {city['state']} ({temp_display}). Check the 7-day forecast, rain chance ({rain_today}%), UV index ({uv_max}), and US AQI ({aqi}).">
  <link rel="canonical" href="{canonical}">
  <script type="application/ld+json">{schema_json}</script>
{get_gtm_head_snippet()}
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50 text-slate-900 font-sans antialiased">
{get_gtm_body_snippet()}
{get_header_html('cities')}

  <main class="max-w-5xl mx-auto px-4 py-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
    <div class="lg:col-span-8 space-y-6">
      <nav class="text-xs text-slate-500">
        <a href="/" class="hover:text-sky-600">Home</a> / {city['cc'].upper()} / {city['state']} / <strong class="text-slate-800">{city['name']}</strong>
      </nav>

      <section class="bg-gradient-to-br from-slate-900 to-sky-950 text-white rounded-2xl p-6 shadow-md">
        <p class="text-xs text-sky-300 font-semibold mb-2">Updated: {updated_str}</p>
        <h1 class="text-2xl sm:text-3xl font-extrabold">{city['name']}, {city['state']} Weather &amp; Activity Forecast</h1>
        <p class="text-slate-300 text-sm mt-2">Pre-rendered live forecast for {city['name']}, {city['country']}.</p>
        <div class="grid grid-cols-2 sm:grid-cols-5 gap-3 mt-5">
          <div class="bg-white/10 rounded-xl p-3"><div class="text-[11px] text-slate-300">Temp</div><div class="text-xl font-bold">{temp_display}</div></div>
          <div class="bg-white/10 rounded-xl p-3"><div class="text-[11px] text-slate-300">Wind</div><div class="text-xl font-bold">{wind_display}</div></div>
          <div class="bg-white/10 rounded-xl p-3"><div class="text-[11px] text-slate-300">Humidity</div><div class="text-xl font-bold">{humidity}%</div></div>
          <div class="bg-white/10 rounded-xl p-3"><div class="text-[11px] text-slate-300">UV Index</div><div class="text-xl font-bold text-amber-300">{uv_max}</div></div>
          <div class="bg-white/10 rounded-xl p-3"><div class="text-[11px] text-slate-300">US AQI</div><div class="text-xl font-bold text-emerald-300">{aqi}</div></div>
        </div>
      </section>

      <section class="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm">
        <div class="p-4 border-b border-slate-100"><h2 class="font-bold text-lg">7-Day Forecast in {city['name']}</h2></div>
        <table class="w-full text-sm text-left">
          <thead class="bg-slate-50 text-xs uppercase text-slate-500">
            <tr><th class="py-2.5 px-4">Date</th><th class="py-2.5 px-4">Rain Chance</th><th class="py-2.5 px-4">High / Low</th></tr>
          </thead>
          <tbody class="divide-y divide-slate-100">{rows_html}</tbody>
        </table>
      </section>
    </div>

    <aside class="lg:col-span-4 space-y-6">
      <div class="bg-indigo-50 border-2 border-indigo-200 rounded-2xl p-5 shadow-sm">
        <span class="text-[10px] font-bold uppercase text-indigo-700 bg-indigo-100 px-2 py-0.5 rounded-full">Free Local Quote</span>
        <h2 class="font-extrabold text-base mt-2">{lead_title}</h2>
        <p class="text-xs text-slate-600 mt-1">Need <strong>{lead_service}</strong> in {city['name']}? Connect with vetted local pros.</p>
        <a href="#quote" class="mt-4 block w-full text-center py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-sm">Get Free Estimate →</a>
      </div>
    </aside>
  </main>
{get_footer_html()}
</body>
</html>
"""


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    sitemap_urls = [f"{DOMAIN}/"]
    hub_links = []

    print(f"Fetching live weather & AQI in batch for {len(CITIES)} global cities...")
    batch_results = get_batch_weather_and_aqi(CITIES)

    for city, (weather, aqi) in zip(CITIES, batch_results):
        state_slug = slugify(city["state"])
        city_slug = slugify(city["name"])
        rel_path = Path(city["cc"]) / state_slug / city_slug
        out_dir = OUTPUT_DIR / rel_path
        out_dir.mkdir(parents=True, exist_ok=True)

        canonical = f"{DOMAIN}/{rel_path.as_posix()}/"
        try:
            html = render_city_html(city, weather, aqi, canonical)
            (out_dir / "index.html").write_text(html, encoding="utf-8")
            sitemap_urls.append(canonical)
            hub_links.append(
                f'<a href="/{rel_path.as_posix()}/" class="block p-4 bg-white rounded-xl border border-slate-200 hover:border-sky-400 shadow-sm">'
                f'<div class="font-bold text-slate-900">{city["name"]}, {city["state"]}</div>'
                f'<div class="text-xs text-slate-500 mt-0.5">{city["country"]}</div></a>'
            )
            print(f"  Built {canonical}")
        except Exception as exc:
            print(f"  Skipped {city['name']}: {exc}")

    # Generate AdSense-ready Trust Pages (/about/, /privacy-policy/, /contact/)
    lastmod = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    trust_pages = [
        (
            "about",
            "About Us",
            "Learn how Climi.net delivers fast, hourly-updated weather forecasts, UV index ratings, and air quality data.",
            "About Climi.net",
            "<p><strong>Climi.net</strong> is a fast, lightweight global weather and air quality directory built for quick daily planning.</p>"
            "<p>Our forecasts are powered by live meteorological and environmental data from Open-Meteo and updated automatically every hour across major cities in the United States, United Kingdom, Canada, Australia, Europe, and Asia.</p>"
            "<p>Whether you are checking rain risk before a commute, monitoring the UV index, or tracking local US Air Quality Index (AQI) levels, Climi.net gives you clear answers with zero clutter.</p>",
        ),
        (
            "privacy-policy",
            "Privacy Policy",
            "Privacy Policy for Climi.net covering analytics, cookies, and third-party advertising.",
            "Privacy Policy",
            f"<p><em>Last updated: {lastmod}</em></p>"
            "<p>At Climi.net, we respect your privacy. We do not require account registration or collect sensitive personal information to view weather forecasts.</p>"
            "<h2 class='text-base font-bold text-slate-900 pt-2'>Analytics &amp; Cookies</h2>"
            "<p>We use Google Tag Manager and Google Analytics to understand overall site traffic and improve page speed and forecast coverage. These tools may use cookies or anonymous identifiers.</p>"
            "<h2 class='text-base font-bold text-slate-900 pt-2'>Advertising</h2>"
            "<p>Third-party ad partners (such as Google AdSense) may serve ads based on your prior visits to this or other websites. You can opt out of personalized advertising by visiting Google's Ads Settings.</p>",
        ),
        (
            "contact",
            "Contact Us",
            "Contact the Climi.net team for feedback, city requests, or partnerships.",
            "Contact Climi.net",
            "<p>Have a suggestion, spotted a data issue, or want your city added to the Climi.net directory? We would love to hear from you.</p>"
            "<p class='p-4 rounded-xl bg-slate-50 border border-slate-200'><strong>Email:</strong> <a href='mailto:hello@climi.net' class='text-sky-700 font-semibold hover:underline'>hello@climi.net</a></p>"
            "<p class='text-xs text-slate-500'>We typically respond within 1–2 business days.</p>",
        ),
    ]
    for slug, title, desc, heading, body_html in trust_pages:
        p_dir = OUTPUT_DIR / slug
        p_dir.mkdir(parents=True, exist_ok=True)
        (p_dir / "index.html").write_text(render_static_page(title, desc, slug, heading, body_html), encoding="utf-8")
        sitemap_urls.append(f"{DOMAIN}/{slug}/")

    # Generate sitemap.xml
    sitemap_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for u in sitemap_urls:
        sitemap_xml += f"  <url><loc>{u}</loc><lastmod>{lastmod}</lastmod><changefreq>hourly</changefreq></url>\n"
    sitemap_xml += "</urlset>\n"
    (OUTPUT_DIR / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")

    # Generate SEO-friendly robots.txt
    robots_txt = (
        "User-agent: *\n"
        "Allow: /\n"
        f"Sitemap: {DOMAIN}/sitemap.xml\n"
    )
    (OUTPUT_DIR / "robots.txt").write_text(robots_txt, encoding="utf-8")

    # Generate Directory Hub (dist/index.html)
    hub_schema = json.dumps(
        {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "WebSite",
                    "name": "Climi.net",
                    "url": f"{DOMAIN}/",
                    "description": "Live local weather, 7-day forecasts, rain chances, UV index, and US air quality (AQI) for major cities worldwide.",
                },
                {
                    "@type": "Organization",
                    "name": "Climi.net",
                    "url": f"{DOMAIN}/",
                    "email": "hello@climi.net",
                },
            ],
        },
        ensure_ascii=False,
    )
    hub_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Climi.net — Live Weather Forecasts, Air Quality (AQI) &amp; UV Index</title>
  <meta name="description" content="Check live local weather, 7-day forecasts, rain chances, UV index, and US air quality (AQI) for major cities across the US, UK, Canada, Australia, and worldwide.">
  <link rel="canonical" href="{DOMAIN}/">
  <script type="application/ld+json">{hub_schema}</script>
{get_gtm_head_snippet()}
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50 text-slate-900 font-sans antialiased">
{get_gtm_body_snippet()}
{get_header_html('home')}
  <div class="max-w-5xl mx-auto px-4 py-8 sm:py-10">
    <!-- Hero & Global Search Bar -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div>
        <h1 class="text-3xl font-extrabold">Live Weather &amp; Air Quality</h1>
        <p class="text-sm text-slate-600 mt-1 max-w-2xl">Instant local weather, UV index, rain chance, and US AQI for your location or any city worldwide.</p>
      </div>
      <div class="relative w-full sm:w-80 shrink-0">
        <div class="flex gap-1.5">
          <input id="citySearch" type="text" autocomplete="off" placeholder="Search any city worldwide..." class="w-full text-sm bg-white border border-slate-300 rounded-xl px-4 py-2.5 shadow-sm focus:outline-none focus:ring-2 focus:ring-sky-500">
          <button id="searchBtn" type="button" class="px-4 py-2.5 bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold rounded-xl shadow-sm transition cursor-pointer shrink-0">Go</button>
        </div>
        <div id="searchDropdown" class="hidden absolute left-0 right-0 mt-1.5 bg-white border border-slate-200 rounded-xl shadow-xl z-50 max-h-72 overflow-y-auto"></div>
      </div>
    </div>

    <!-- Live Detected / Searched Location Card -->
    <section id="liveCard" class="mt-6 bg-gradient-to-br from-slate-900 to-sky-950 text-white rounded-2xl p-6 shadow-md">
      <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
        <span id="liveBadge" class="text-xs font-semibold text-sky-300">Detecting your location...</span>
        <button id="useGpsBtn" type="button" class="text-xs font-semibold bg-white/10 hover:bg-white/20 px-3 py-1 rounded-full transition cursor-pointer">Use My Location</button>
      </div>
      <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h2 id="liveCityName" class="text-2xl sm:text-3xl font-extrabold">Loading weather...</h2>
          <p id="liveSubtitle" class="text-xs text-slate-300 mt-1">Fetching live temperature, wind, UV index &amp; air quality.</p>
        </div>
        <div id="liveTemp" class="text-4xl sm:text-5xl font-extrabold tracking-tight">--</div>
      </div>
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-5">
        <div class="bg-white/10 rounded-xl p-3"><div class="text-[11px] text-slate-300">Wind</div><div id="liveWind" class="text-lg font-bold">--</div></div>
        <div class="bg-white/10 rounded-xl p-3"><div class="text-[11px] text-slate-300">Humidity</div><div id="liveHumidity" class="text-lg font-bold">--</div></div>
        <div class="bg-white/10 rounded-xl p-3"><div class="text-[11px] text-slate-300">Peak UV</div><div id="liveUV" class="text-lg font-bold text-amber-300">--</div></div>
        <div class="bg-white/10 rounded-xl p-3"><div class="text-[11px] text-slate-300">US AQI</div><div id="liveAQI" class="text-lg font-bold text-emerald-300">--</div></div>
      </div>
    </section>

    <!-- SEO Directory Grid -->
    <h2 id="cities" class="text-lg font-bold text-slate-900 mt-10 scroll-mt-20">Popular Global Cities</h2>
    <p class="text-xs text-slate-500 mt-0.5">Pre-rendered 7-day forecasts updated every hour.</p>
    <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4 mt-4">
      {''.join(hub_links)}
    </div>
  </div>
{get_footer_html()}

  <script>
    async function loadWeather(lat, lon, label, cc) {{
      const badge = document.getElementById('liveBadge');
      const cityEl = document.getElementById('liveCityName');
      const subEl = document.getElementById('liveSubtitle');
      try {{
        const wUrl = `https://api.open-meteo.com/v1/forecast?latitude=${{lat}}&longitude=${{lon}}&current=temperature_2m,relative_humidity_2m,wind_speed_10m&daily=uv_index_max,precipitation_probability_max&timezone=auto`;
        const aUrl = `https://air-quality-api.open-meteo.com/v1/air-quality?latitude=${{lat}}&longitude=${{lon}}&current=us_aqi`;
        const [wRes, aRes] = await Promise.all([fetch(wUrl), fetch(aUrl)]);
        const wData = await wRes.json();
        const aData = aRes.ok ? await aRes.json() : null;

        const cur = wData.current || {{}};
        const daily = wData.daily || {{}};
        const tempC = cur.temperature_2m ?? 20;
        const isUS = String(cc || '').toUpperCase() === 'US';
        const tempStr = isUS ? `${{Math.round(tempC * 9 / 5 + 32)}}°F` : `${{Math.round(tempC)}}°C`;
        const windKmh = cur.wind_speed_10m ?? 0;
        const windStr = isUS ? `${{Math.round(windKmh * 0.621371)}} mph` : `${{Math.round(windKmh)}} km/h`;
        const uv = Math.round((daily.uv_index_max && daily.uv_index_max[0]) || 0);
        const rain = Math.round((daily.precipitation_probability_max && daily.precipitation_probability_max[0]) || 0);
        const aqi = (aData && aData.current && aData.current.us_aqi) ? Math.round(aData.current.us_aqi) : 'N/A';

        cityEl.textContent = label;
        badge.textContent = 'Live Weather Report';
        subEl.textContent = `Rain chance today: ${{rain}}% • Updated just now`;
        document.getElementById('liveTemp').textContent = tempStr;
        document.getElementById('liveWind').textContent = windStr;
        document.getElementById('liveHumidity').textContent = `${{cur.relative_humidity_2m ?? '--'}}%`;
        document.getElementById('liveUV').textContent = uv;
        document.getElementById('liveAQI').textContent = aqi;
      }} catch (err) {{
        badge.textContent = 'Live feed unavailable';
        subEl.textContent = 'Please search a city above or pick one from the directory below.';
      }}
    }}

    async function detectLocationByIP() {{
      try {{
        const res = await fetch('https://ipapi.co/json/');
        const d = await res.json();
        if (d && d.latitude && d.longitude) {{
          loadWeather(d.latitude, d.longitude, `${{d.city || 'Your Location'}}, ${{d.country_name || ''}}`.replace(/, $/, ''), d.country_code);
          return;
        }}
      }} catch (e) {{}}
      loadWeather(40.7128, -74.0060, 'New York, United States', 'US');
    }}

    function requestGPSLocation() {{
      const badge = document.getElementById('liveBadge');
      if (!navigator.geolocation) {{ detectLocationByIP(); return; }}
      badge.textContent = 'Finding your exact location...';
      navigator.geolocation.getCurrentPosition(
        async (pos) => {{
          const lat = pos.coords.latitude;
          const lon = pos.coords.longitude;
          let label = 'Your Current Location';
          let cc = '';
          try {{
            const r = await fetch(`https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=${{lat}}&longitude=${{lon}}&localityLanguage=en`);
            const geo = await r.json();
            if (geo && (geo.city || geo.locality)) {{
              label = `${{geo.city || geo.locality}}, ${{geo.countryName || ''}}`.replace(/, $/, '');
              cc = geo.countryCode || '';
            }}
          }} catch (e) {{}}
          loadWeather(lat, lon, label, cc);
        }},
        () => detectLocationByIP(),
        {{ timeout: 6000 }}
      );
    }}

    document.getElementById('useGpsBtn').addEventListener('click', requestGPSLocation);

    // Global City Search
    const searchInput = document.getElementById('citySearch');
    const searchBtn = document.getElementById('searchBtn');
    const dropdown = document.getElementById('searchDropdown');
    let timer = null;
    let lastResults = [];

    async function runSearch(q, autoSelectFirst) {{
      if (q.length < 2) {{ dropdown.classList.add('hidden'); return; }}
      dropdown.innerHTML = '<div class="px-4 py-3 text-xs text-slate-500">Searching...</div>';
      dropdown.classList.remove('hidden');
      try {{
        const res = await fetch(`https://geocoding-api.open-meteo.com/v1/search?name=${{encodeURIComponent(q)}}&count=6&language=en&format=json`);
        const data = await res.json();
        lastResults = data.results || [];
        if (!lastResults.length) {{
          dropdown.innerHTML = '<div class="px-4 py-3 text-xs text-slate-500">No cities found.</div>';
          return;
        }}
        if (autoSelectFirst) {{
          const item = lastResults[0];
          dropdown.classList.add('hidden');
          searchInput.value = '';
          loadWeather(item.latitude, item.longitude, `${{item.name}}${{item.admin1 ? ', ' + item.admin1 : ''}}`, item.country_code || '');
          return;
        }}
        dropdown.innerHTML = lastResults.map((item, idx) =>
          `<button type="button" data-idx="${{idx}}" class="w-full text-left px-4 py-2.5 hover:bg-sky-50 border-b border-slate-100 last:border-b-0 flex items-center justify-between cursor-pointer">
            <span class="text-sm font-medium text-slate-900">${{item.name}} <span class="text-xs text-slate-500">${{[item.admin1, item.country].filter(Boolean).join(', ')}}</span></span>
            <span class="text-[10px] font-bold bg-slate-100 px-1.5 py-0.5 rounded">${{item.country_code || ''}}</span>
          </button>`
        ).join('');
      }} catch (err) {{
        dropdown.innerHTML = '<div class="px-4 py-3 text-xs text-rose-600">Search unavailable. Please try again.</div>';
      }}
    }}

    searchInput.addEventListener('input', (e) => {{
      const q = e.target.value.trim();
      clearTimeout(timer);
      timer = setTimeout(() => runSearch(q, false), 250);
    }});

    searchInput.addEventListener('keydown', (e) => {{
      if (e.key === 'Enter') {{
        e.preventDefault();
        clearTimeout(timer);
        runSearch(searchInput.value.trim(), true);
      }}
    }});

    searchBtn.addEventListener('click', () => {{
      clearTimeout(timer);
      runSearch(searchInput.value.trim(), true);
    }});

    dropdown.addEventListener('click', (e) => {{
      const btn = e.target.closest('button[data-idx]');
      if (!btn) return;
      const item = lastResults[parseInt(btn.dataset.idx, 10)];
      if (!item) return;
      dropdown.classList.add('hidden');
      searchInput.value = '';
      loadWeather(item.latitude, item.longitude, `${{item.name}}${{item.admin1 ? ', ' + item.admin1 : ''}}`, item.country_code || '');
    }});

    document.addEventListener('click', (e) => {{
      if (!searchInput.contains(e.target) && !searchBtn.contains(e.target) && !dropdown.contains(e.target)) dropdown.classList.add('hidden');
    }});

    // Auto-detect on page load (IP first for zero popup friction, GPS button for exact pin)
    detectLocationByIP();
  </script>
</body>
</html>
"""
    (OUTPUT_DIR / "index.html").write_text(hub_html, encoding="utf-8")
    print(f"\nDone! Built {len(hub_links)} city pages + 3 trust pages + sitemap.xml in ./{OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
