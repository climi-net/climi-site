"""
generate_climi_seo.py
Complete static-site generator for climi.net.

Generates:
  - dist/index.html (Live auto-location + global search + priority links + 65+ city directory hub)
  - dist/weather-widget/index.html (Indexable Zero-JS HTML Weather & AQI Widget landing page)
  - dist/{country}/{state}/{city}/index.html (Pre-rendered SEO city pages with Activity Scorecard & °C/°F toggle)
  - dist/widget/{country}/{state}/{city}/index.html (Embeddable weather widgets)
  - dist/about/index.html
  - dist/privacy-policy/index.html
  - dist/contact/index.html
  - dist/_redirects
  - dist/sitemap.xml
  - dist/robots.txt
"""

import html
import json
import os
import re
import shutil
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
SITE_URL = "https://climi.net"
OUT_DIR = "dist"
GTM_ID = "GTM-57VLHPRJ"

# 65+ Tier-1 & Global High-Opportunity Cities
CITIES: List[Dict[str, Any]] = [
    # United States (30 cities)
    {"name": "Austin", "state": "Texas", "country": "United States", "cc": "us", "lat": 30.2672, "lon": -97.7431},
    {"name": "Dallas", "state": "Texas", "country": "United States", "cc": "us", "lat": 32.7767, "lon": -96.7970},
    {"name": "Houston", "state": "Texas", "country": "United States", "cc": "us", "lat": 29.7604, "lon": -95.3698},
    {"name": "San Antonio", "state": "Texas", "country": "United States", "cc": "us", "lat": 29.4241, "lon": -98.4936},
    {"name": "Miami", "state": "Florida", "country": "United States", "cc": "us", "lat": 25.7617, "lon": -80.1918},
    {"name": "Orlando", "state": "Florida", "country": "United States", "cc": "us", "lat": 28.5383, "lon": -81.3792},
    {"name": "Tampa", "state": "Florida", "country": "United States", "cc": "us", "lat": 27.9506, "lon": -82.4572},
    {"name": "Jacksonville", "state": "Florida", "country": "United States", "cc": "us", "lat": 30.3322, "lon": -81.6557},
    {"name": "New York", "state": "New York", "country": "United States", "cc": "us", "lat": 40.7128, "lon": -74.0060},
    {"name": "Buffalo", "state": "New York", "country": "United States", "cc": "us", "lat": 42.8864, "lon": -78.8784},
    {"name": "Los Angeles", "state": "California", "country": "United States", "cc": "us", "lat": 34.0522, "lon": -118.2437},
    {"name": "San Francisco", "state": "California", "country": "United States", "cc": "us", "lat": 37.7749, "lon": -122.4194},
    {"name": "San Diego", "state": "California", "country": "United States", "cc": "us", "lat": 32.7157, "lon": -117.1611},
    {"name": "Sacramento", "state": "California", "country": "United States", "cc": "us", "lat": 38.5816, "lon": -121.4944},
    {"name": "Chicago", "state": "Illinois", "country": "United States", "cc": "us", "lat": 41.8781, "lon": -87.6298},
    {"name": "Phoenix", "state": "Arizona", "country": "United States", "cc": "us", "lat": 33.4484, "lon": -112.0740},
    {"name": "Tucson", "state": "Arizona", "country": "United States", "cc": "us", "lat": 32.2226, "lon": -110.9747},
    {"name": "Seattle", "state": "Washington", "country": "United States", "cc": "us", "lat": 47.6062, "lon": -122.3321},
    {"name": "Denver", "state": "Colorado", "country": "United States", "cc": "us", "lat": 39.7392, "lon": -104.9903},
    {"name": "Atlanta", "state": "Georgia", "country": "United States", "cc": "us", "lat": 33.7490, "lon": -84.3880},
    {"name": "Boston", "state": "Massachusetts", "country": "United States", "cc": "us", "lat": 42.3601, "lon": -71.0589},
    {"name": "Las Vegas", "state": "Nevada", "country": "United States", "cc": "us", "lat": 36.1699, "lon": -115.1398},
    {"name": "Charlotte", "state": "North Carolina", "country": "United States", "cc": "us", "lat": 35.2271, "lon": -80.8431},
    {"name": "Raleigh", "state": "North Carolina", "country": "United States", "cc": "us", "lat": 35.7796, "lon": -78.6382},
    {"name": "Nashville", "state": "Tennessee", "country": "United States", "cc": "us", "lat": 36.1627, "lon": -86.7816},
    {"name": "Philadelphia", "state": "Pennsylvania", "country": "United States", "cc": "us", "lat": 39.9526, "lon": -75.1652},
    {"name": "Portland", "state": "Oregon", "country": "United States", "cc": "us", "lat": 45.5152, "lon": -122.6784},
    {"name": "Minneapolis", "state": "Minnesota", "country": "United States", "cc": "us", "lat": 44.9778, "lon": -93.2650},
    {"name": "New Orleans", "state": "Louisiana", "country": "United States", "cc": "us", "lat": 29.9511, "lon": -90.0715},
    {"name": "Honolulu", "state": "Hawaii", "country": "United States", "cc": "us", "lat": 21.3069, "lon": -157.8583},
    # United Kingdom (6 cities)
    {"name": "London", "state": "England", "country": "United Kingdom", "cc": "uk", "lat": 51.5074, "lon": -0.1278},
    {"name": "Manchester", "state": "England", "country": "United Kingdom", "cc": "uk", "lat": 53.4808, "lon": -2.2426},
    {"name": "Birmingham", "state": "England", "country": "United Kingdom", "cc": "uk", "lat": 52.4862, "lon": -1.8904},
    {"name": "Bristol", "state": "England", "country": "United Kingdom", "cc": "uk", "lat": 51.4545, "lon": -2.5879},
    {"name": "Edinburgh", "state": "Scotland", "country": "United Kingdom", "cc": "uk", "lat": 55.9533, "lon": -3.1883},
    {"name": "Glasgow", "state": "Scotland", "country": "United Kingdom", "cc": "uk", "lat": 55.8642, "lon": -4.2518},
    # Canada (5 cities)
    {"name": "Toronto", "state": "Ontario", "country": "Canada", "cc": "ca", "lat": 43.6532, "lon": -79.3832},
    {"name": "Ottawa", "state": "Ontario", "country": "Canada", "cc": "ca", "lat": 45.4215, "lon": -75.6972},
    {"name": "Vancouver", "state": "British Columbia", "country": "Canada", "cc": "ca", "lat": 49.2827, "lon": -123.1207},
    {"name": "Montreal", "state": "Quebec", "country": "Canada", "cc": "ca", "lat": 45.5017, "lon": -73.5673},
    {"name": "Calgary", "state": "Alberta", "country": "Canada", "cc": "ca", "lat": 51.0447, "lon": -114.0719},
    # Australia (5 cities)
    {"name": "Sydney", "state": "New South Wales", "country": "Australia", "cc": "au", "lat": -33.8688, "lon": 151.2093},
    {"name": "Melbourne", "state": "Victoria", "country": "Australia", "cc": "au", "lat": -37.8136, "lon": 144.9631},
    {"name": "Brisbane", "state": "Queensland", "country": "Australia", "cc": "au", "lat": -27.4698, "lon": 153.0251},
    {"name": "Perth", "state": "Western Australia", "country": "Australia", "cc": "au", "lat": -31.9505, "lon": 115.8605},
    {"name": "Adelaide", "state": "South Australia", "country": "Australia", "cc": "au", "lat": -34.9285, "lon": 138.6007},
    # India (8 cities)
    {"name": "Mumbai", "state": "Maharashtra", "country": "India", "cc": "in", "lat": 19.0760, "lon": 72.8777},
    {"name": "Pune", "state": "Maharashtra", "country": "India", "cc": "in", "lat": 18.5204, "lon": 73.8567},
    {"name": "Delhi", "state": "Delhi", "country": "India", "cc": "in", "lat": 28.6139, "lon": 77.2090},
    {"name": "Bengaluru", "state": "Karnataka", "country": "India", "cc": "in", "lat": 12.9716, "lon": 77.5946},
    {"name": "Hyderabad", "state": "Telangana", "country": "India", "cc": "in", "lat": 17.3850, "lon": 78.4867},
    {"name": "Chennai", "state": "Tamil Nadu", "country": "India", "cc": "in", "lat": 13.0827, "lon": 80.2707},
    {"name": "Kolkata", "state": "West Bengal", "country": "India", "cc": "in", "lat": 22.5726, "lon": 88.3639},
    {"name": "Ahmedabad", "state": "Gujarat", "country": "India", "cc": "in", "lat": 23.0225, "lon": 72.5714},
    # Europe, Asia & Middle East (11 cities)
    {"name": "Dubai", "state": "Dubai", "country": "United Arab Emirates", "cc": "ae", "lat": 25.2048, "lon": 55.2708},
    {"name": "Abu Dhabi", "state": "Abu Dhabi", "country": "United Arab Emirates", "cc": "ae", "lat": 24.4539, "lon": 54.3773},
    {"name": "Singapore", "state": "Central", "country": "Singapore", "cc": "sg", "lat": 1.3521, "lon": 103.8198},
    {"name": "Tokyo", "state": "Tokyo", "country": "Japan", "cc": "jp", "lat": 35.6762, "lon": 139.6503},
    {"name": "Osaka", "state": "Osaka", "country": "Japan", "cc": "jp", "lat": 34.6937, "lon": 135.5023},
    {"name": "Paris", "state": "Ile-de-France", "country": "France", "cc": "fr", "lat": 48.8566, "lon": 2.3522},
    {"name": "Berlin", "state": "Berlin", "country": "Germany", "cc": "de", "lat": 52.5200, "lon": 13.4050},
    {"name": "Munich", "state": "Bavaria", "country": "Germany", "cc": "de", "lat": 48.1351, "lon": 11.5820},
    {"name": "Amsterdam", "state": "North Holland", "country": "Netherlands", "cc": "nl", "lat": 52.3676, "lon": 4.9041},
    {"name": "Madrid", "state": "Madrid", "country": "Spain", "cc": "es", "lat": 40.4168, "lon": -3.7038},
    {"name": "Rome", "state": "Lazio", "country": "Italy", "cc": "it", "lat": 41.9028, "lon": 12.4964},
]

PRIORITY_CITIES = [
    ("Brisbane", "Queensland", "au"),
    ("Chennai", "Tamil Nadu", "in"),
    ("Orlando", "Florida", "us"),
    ("Tucson", "Arizona", "us"),
    ("Charlotte", "North Carolina", "us"),
    ("Nashville", "Tennessee", "us"),
    ("Munich", "Bavaria", "de"),
    ("Tampa", "Florida", "us"),
    ("Adelaide", "South Australia", "au"),
    ("Jacksonville", "Florida", "us"),
]

PRIORITY_CITY_CARDS = [
    ("Tampa, FL", "/us/florida/tampa/", "Live UV Index & AQI"),
    ("Chicago, IL", "/us/illinois/chicago/", "Air Quality & Weather"),
    ("Montreal, QC", "/ca/quebec/montreal/", "Live AQI & Forecast"),
    ("Austin, TX", "/us/texas/austin/", "Weather & UV Index"),
    ("Miami, FL", "/us/florida/miami/", "Live UV Index & AQI"),
    ("Dallas, TX", "/us/texas/dallas/", "Live Forecast & AQI"),
    ("Houston, TX", "/us/texas/houston/", "Weather & Air Quality"),
    ("Phoenix, AZ", "/us/arizona/phoenix/", "Live UV Index & AQI"),
]

PRIORITY_CITY_SLUGS = {href.strip("/") for _, href, _ in PRIORITY_CITY_CARDS}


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


def build_city_seo_tags(city: Dict[str, Any], weather_summary: Dict[str, Any] | None = None) -> Dict[str, str]:
    """Standardize city title, H1, and meta description with UV/AQI front-loaded."""
    name = str(city["name"]).strip()
    state = str(city.get("state") or "").strip()
    slug = city_path(city).strip("/")
    is_priority = slug in PRIORITY_CITY_SLUGS or (
        name.lower(),
        state.lower(),
        str(city.get("cc", "")).lower(),
    ) in {(n.lower(), s.lower(), c.lower()) for n, s, c in PRIORITY_CITIES}

    if is_priority:
        title = f"{name} Weather, Live UV Index & AQI Today | climi.net"
        if len(title) > 66:
            title = f"{name} UV Index, AQI & Weather | climi.net"
        h1 = f"{name} Weather, UV Index & Air Quality (AQI)"
    else:
        title = f"{name} Weather, AQI & UV Forecast | climi.net"
        h1 = f"{name}, {state} Weather, UV Index & AQI" if state else f"{name} Weather, UV Index & AQI"

    bits: List[str] = []
    if weather_summary:
        temp_str = weather_summary.get("temp_str")
        cond = weather_summary.get("condition")
        uv_max = weather_summary.get("uv_max")
        rain_today = weather_summary.get("rain_today")
        aqi_val = weather_summary.get("aqi_val")
        if temp_str and cond:
            bits.append(f"{temp_str} ({cond})")
        if uv_max is not None:
            bits.append(f"UV {uv_max}")
        if rain_today is not None:
            bits.append(f"rain {rain_today}%")
        if aqi_val is not None and aqi_val != "N/A":
            bits.append(f"AQI {aqi_val}")

    if bits:
        description = f"Live {name}, {state} weather: {', '.join(bits)}, plus 7-day forecast on climi.net."
    else:
        description = (
            f"Live {name}, {state} weather, hourly & 7-day forecast, UV index, "
            f"air quality (AQI), and outdoor activity scores on climi.net."
        )

    return {
        "title": title[:66],
        "h1": h1,
        "description": description[:160],
    }


def build_priority_cities_section() -> str:
    """Zero-JS internal-link strip for high-traction US/North America cities."""
    cards = "".join(
        f'<a href="{href}" class="block bg-slate-50 rounded-xl border border-slate-200 px-3.5 py-2.5 '
        f'hover:border-sky-400 hover:bg-sky-50 transition">'
        f'<span class="block text-xs font-bold text-slate-900">{html.escape(label)}</span>'
        f'<span class="block text-[11px] text-slate-500 mt-0.5">{html.escape(sub)}</span></a>'
        for label, href, sub in PRIORITY_CITY_CARDS
    )
    return (
        '<section id="priority-cities" aria-label="Priority US & North America Cities" '
        'class="mt-6 bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-3">'
        '<div class="flex items-center justify-between gap-2">'
        '<h2 class="text-lg font-extrabold text-slate-900">Priority UV Index &amp; AQI Cities</h2>'
        '<span class="text-xs text-slate-500">High-traction hubs</span>'
        '</div>'
        f'<div class="grid grid-cols-2 sm:grid-cols-4 gap-3">{cards}</div>'
        '</section>'
    )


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


def get_inline_css() -> str:
    """Lightweight, zero-request inline CSS tuned for 100/100 Core Web Vitals & WCAG AA contrast."""
    return """  <style>
    *,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
    html{font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;line-height:1.5;-webkit-font-smoothing:antialiased}
    body{background:#f8fafc;color:#0f172a;overflow-x:hidden}
    a{color:inherit;text-decoration:none}
    button,input,select{font:inherit}
    .sticky{position:sticky}.top-0{top:0}.z-40{z-index:40}.z-30{z-index:30}
    .relative{position:relative}.absolute{position:absolute}.left-0{left:0}.right-0{right:0}
    .block{display:block}.flex{display:flex}.grid{display:grid}.hidden{display:none}
    .inline-block{display:inline-block}.inline-flex{display:inline-flex}
    .flex-col{flex-direction:column}.flex-wrap{flex-wrap:wrap}
    .items-center{align-items:center}.justify-between{justify-content:space-between}
    .shrink-0{flex-shrink:0}.min-w-0{min-width:0}
    .w-full{width:100%}.w-8{width:2rem}.h-8{height:2rem}.w-6{width:1.5rem}.h-6{height:1.5rem}.h-16{height:4rem}
    .max-w-5xl{max-width:64rem}.max-w-3xl{max-width:48rem}.max-w-2xl{max-width:42rem}.max-w-xl{max-width:36rem}.max-h-72{max-height:18rem}
    .mx-auto{margin-left:auto;margin-right:auto}
    .mt-0\\.5{margin-top:.125rem}.mt-1{margin-top:.25rem}.mt-1\\.5{margin-top:.375rem}.mt-2{margin-top:.5rem}.mt-5{margin-top:1.25rem}.mt-6{margin-top:1.5rem}.mt-10{margin-top:2.5rem}.mt-14{margin-top:3.5rem}
    .mb-2{margin-bottom:.5rem}.mb-3{margin-bottom:.75rem}.mb-4{margin-bottom:1rem}
    .p-2{padding:.5rem}.p-3{padding:.75rem}.p-4{padding:1rem}.p-5{padding:1.25rem}.p-6{padding:1.5rem}
    .px-2{padding-left:.5rem;padding-right:.5rem}.px-2\\.5{padding-left:.625rem;padding-right:.625rem}.px-3{padding-left:.75rem;padding-right:.75rem}.px-3\\.5{padding-left:.875rem;padding-right:.875rem}.px-4{padding-left:1rem;padding-right:1rem}
    .py-0\\.5{padding-top:.125rem;padding-bottom:.125rem}.py-1{padding-top:.25rem;padding-bottom:.25rem}.py-1\\.5{padding-top:.375rem;padding-bottom:.375rem}.py-2{padding-top:.5rem;padding-bottom:.5rem}.py-2\\.5{padding-top:.625rem;padding-bottom:.625rem}.py-3{padding-top:.75rem;padding-bottom:.75rem}.py-4{padding-top:1rem;padding-bottom:1rem}.py-6{padding-top:1.5rem;padding-bottom:1.5rem}.py-8{padding-top:2rem;padding-bottom:2rem}.py-10{padding-top:2.5rem;padding-bottom:2.5rem}
    .gap-1\\.5{gap:.375rem}.gap-2{gap:.5rem}.gap-3{gap:.75rem}.gap-4{gap:1rem}.gap-6{gap:1.5rem}.gap-8{gap:2rem}
    .space-y-1\\.5>*+*{margin-top:.375rem}.space-y-2>*+*{margin-top:.5rem}.space-y-3>*+*{margin-top:.75rem}.space-y-4>*+*{margin-top:1rem}.space-y-6>*+*{margin-top:1.5rem}
    .grid-cols-1{grid-template-columns:repeat(1,minmax(0,1fr))}.grid-cols-2{grid-template-columns:repeat(2,minmax(0,1fr))}
    .rounded-lg{border-radius:.5rem}.rounded-xl{border-radius:.75rem}.rounded-2xl{border-radius:1rem}.rounded-full{border-radius:9999px}
    .border{border:1px solid #e2e8f0}.border-b{border-bottom:1px solid #e2e8f0}.border-t{border-top:1px solid #e2e8f0}
    .border-slate-100{border-color:#f1f5f9}.border-slate-200{border-color:#e2e8f0}.border-slate-300{border-color:#cbd5e1}
    .last\\:border-b-0:last-child{border-bottom:0}
    .bg-white{background:#fff}.bg-white\\/95{background:rgba(255,255,255,.95)}.bg-white\\/10{background:rgba(255,255,255,.1)}
    .bg-slate-50{background:#f8fafc}.bg-sky-600{background:#0369a1}
    .bg-emerald-50{background:#ecfdf5}.bg-amber-50{background:#fffbeb}.bg-rose-50{background:#fff1f2}.bg-sky-50{background:#f0f9ff}
    .bg-gradient-to-br{background-image:linear-gradient(to bottom right,var(--tw-from),var(--tw-to))}
    .from-sky-500{--tw-from:#0ea5e9}.to-indigo-600{--tw-to:#4f46e5}
    .from-slate-900{--tw-from:#0f172a}.to-sky-950{--tw-to:#082f49}
    .backdrop-blur{backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px)}
    .text-white{color:#fff}.text-slate-900{color:#0f172a}.text-slate-800{color:#1e293b}.text-slate-600{color:#475569}.text-slate-500{color:#64748b}.text-slate-400{color:#64748b}.text-slate-300{color:#cbd5e1}
    .text-sky-300{color:#7dd3fc}.text-sky-600{color:#0369a1}.text-sky-700{color:#0369a1}.text-rose-700{color:#be123c}.text-emerald-700{color:#047857}.text-amber-700{color:#b45309}
    .text-xs{font-size:.75rem;line-height:1rem}.text-sm{font-size:.875rem;line-height:1.25rem}.text-base{font-size:1rem;line-height:1.5rem}
    .text-lg{font-size:1.125rem;line-height:1.75rem}.text-xl{font-size:1.25rem;line-height:1.75rem}.text-2xl{font-size:1.5rem;line-height:2rem}.text-4xl{font-size:2.25rem;line-height:2.5rem}
    .font-normal{font-weight:400}.font-medium{font-weight:500}.font-semibold{font-weight:600}.font-bold{font-weight:700}.font-extrabold{font-weight:800}
    .tracking-tight{letter-spacing:-.025em}.tracking-wider{letter-spacing:.05em}.uppercase{text-transform:uppercase}.leading-relaxed{line-height:1.625}
    .text-left{text-align:left}.text-center{text-align:center}.whitespace-nowrap{white-space:nowrap}.truncate{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.break-words{overflow-wrap:break-word}
    .overflow-hidden{overflow:hidden}.overflow-x-auto{overflow-x:auto}.overflow-x-hidden{overflow-x:hidden}.overflow-y-auto{overflow-y:auto}
    .shadow-sm{box-shadow:0 1px 2px 0 rgba(0,0,0,.05)}.shadow-md{box-shadow:0 4px 6px -1px rgba(0,0,0,.1),0 2px 4px -2px rgba(0,0,0,.1)}.shadow-lg{box-shadow:0 10px 15px -3px rgba(0,0,0,.1),0 4px 6px -4px rgba(0,0,0,.1)}
    .transition{transition:all .15s ease}.cursor-pointer{cursor:pointer}.scroll-mt-20{scroll-margin-top:5rem}
    .divide-y>*+*{border-top:1px solid #f1f5f9}.min-w-\\[320px\\]{min-width:320px}
    .hover\\:text-sky-600:hover{color:#0369a1}.hover\\:text-slate-900:hover{color:#0f172a}.hover\\:underline:hover{text-decoration:underline}
    .hover\\:bg-slate-50:hover{background:#f8fafc}.hover\\:bg-slate-100:hover{background:#f1f5f9}.hover\\:bg-sky-50:hover{background:#f0f9ff}.hover\\:bg-sky-700:hover{background:#075985}.hover\\:bg-white\\/20:hover{background:rgba(255,255,255,.2)}
    .hover\\:border-sky-400:hover{border-color:#38bdf8}.hover\\:shadow-sm:hover{box-shadow:0 1px 3px 0 rgba(0,0,0,.08)}
    .focus\\:outline-none:focus{outline:none}.focus\\:ring-2:focus{box-shadow:0 0 0 2px #0ea5e9}
    .badge-go{background:#d1fae5;color:#065f46}.badge-warn{background:#fef3c7;color:#92400e}.badge-bad{background:#ffe4e6;color:#9f1239}
    table{border-collapse:collapse;width:100%}
    @media(min-width:640px){
      .sm\\:flex{display:flex}.sm\\:hidden{display:none}.sm\\:flex-row{flex-direction:row}.sm\\:items-end{align-items:flex-end}.sm\\:items-center{align-items:center}
      .sm\\:grid-cols-2{grid-template-columns:repeat(2,minmax(0,1fr))}.sm\\:grid-cols-3{grid-template-columns:repeat(3,minmax(0,1fr))}.sm\\:grid-cols-4{grid-template-columns:repeat(4,minmax(0,1fr))}
      .sm\\:p-6{padding:1.5rem}.sm\\:p-8{padding:2rem}.sm\\:py-10{padding-top:2.5rem;padding-bottom:2.5rem}.sm\\:py-12{padding-top:3rem;padding-bottom:3rem}
      .sm\\:gap-4{gap:1rem}.sm\\:text-3xl{font-size:1.875rem;line-height:2.25rem}.sm\\:text-4xl{font-size:2.25rem;line-height:2.5rem}.sm\\:text-5xl{font-size:3rem;line-height:1}
    }
    @media(min-width:768px){
      .md\\:flex-row{flex-direction:row}.md\\:items-center{align-items:center}.md\\:w-80{width:20rem}
    }
    @media(min-width:1024px){
      .lg\\:grid-cols-3{grid-template-columns:repeat(3,minmax(0,1fr))}.lg\\:grid-cols-5{grid-template-columns:repeat(5,minmax(0,1fr))}
    }
  </style>"""


def get_header_html(active_page: str = "") -> str:
    """Return a consistent, responsive sticky top navigation header with mobile menu."""
    def nav_cls(name: str) -> str:
        if active_page == name:
            return "text-sky-600 font-semibold"
        return "text-slate-600 hover:text-slate-900 font-medium transition"

    return f"""  <header class="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-slate-200">
    <div class="max-w-5xl mx-auto px-4 h-16 flex items-center justify-between gap-4">
      <a href="/" class="flex items-center gap-2 shrink-0" style="padding-left:2px;">
        <span class="w-8 h-8 rounded-lg bg-gradient-to-br from-sky-500 to-indigo-600 flex items-center text-white font-extrabold text-sm shadow-sm shrink-0" style="justify-content:center;">C</span>
        <span class="font-extrabold text-xl tracking-tight text-slate-900">climi<span class="text-sky-600">.net</span></span>
      </a>
      <nav aria-label="Main navigation" class="hidden sm:flex items-center gap-6 text-sm">
        <a href="/" class="{nav_cls('home')}">Home</a>
        <a href="/#cities" class="{nav_cls('cities')}">Cities</a>
        <a href="/weather-widget/" class="{nav_cls('widget')}">Free Widget</a>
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
      <a href="/weather-widget/" class="block py-1.5 {nav_cls('widget')}">Free Widget</a>
      <a href="/about/" class="block py-1.5 {nav_cls('about')}">About</a>
      <a href="/contact/" class="block py-1.5 {nav_cls('contact')}">Contact</a>
    </nav>
  </header>"""


def get_footer_html() -> str:
    """Return a clean, responsive 3-column footer with accessible touch targets."""
    year = datetime.now(timezone.utc).year
    return f"""  <footer class="border-t border-slate-200 bg-white mt-14">
    <div class="max-w-5xl mx-auto px-4 py-10 grid grid-cols-1 sm:grid-cols-3 gap-8 text-sm">
      <div>
        <a href="/" class="font-extrabold text-lg text-slate-900">climi<span class="text-sky-600">.net</span></a>
        <p class="text-xs text-slate-500 mt-2 leading-relaxed">Live local weather, 7-day forecasts, UV index, and US air quality (AQI) updated hourly for {len(CITIES)} cities worldwide.</p>
      </div>
      <div>
        <h3 class="font-bold text-slate-900 mb-3 text-xs uppercase tracking-wider">Popular Cities</h3>
        <ul class="space-y-1.5 text-xs text-slate-600">
          <li><a href="/us/texas/austin/" class="inline-block py-1 hover:text-sky-600">Austin, TX</a></li>
          <li><a href="/us/florida/miami/" class="inline-block py-1 hover:text-sky-600">Miami, FL</a></li>
          <li><a href="/us/new-york/new-york/" class="inline-block py-1 hover:text-sky-600">New York, NY</a></li>
          <li><a href="/uk/england/london/" class="inline-block py-1 hover:text-sky-600">London, UK</a></li>
          <li><a href="/in/maharashtra/mumbai/" class="inline-block py-1 hover:text-sky-600">Mumbai, IN</a></li>
        </ul>
      </div>
      <div>
        <h3 class="font-bold text-slate-900 mb-3 text-xs uppercase tracking-wider">Company &amp; Legal</h3>
        <ul class="space-y-1.5 text-xs text-slate-600">
          <li><a href="/weather-widget/" class="inline-block py-1 hover:text-sky-600">Free Weather Widget</a></li>
          <li><a href="/about/" class="inline-block py-1 hover:text-sky-600">About Us</a></li>
          <li><a href="/contact/" class="inline-block py-1 hover:text-sky-600">Contact</a></li>
          <li><a href="/privacy-policy/" class="inline-block py-1 hover:text-sky-600">Privacy Policy</a></li>
          <li><a href="/sitemap.xml" class="inline-block py-1 hover:text-sky-600">Sitemap</a></li>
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
def build_activity_cards(temp_c: Any, rain_today: int, uv_max: float, aqi_val: Any) -> str:
    """Generate actionable Go / No-Go cards to increase engagement and time on page."""
    t = temp_c if isinstance(temp_c, (int, float)) else 22
    a = aqi_val if isinstance(aqi_val, (int, float)) else 35

    if a > 100 or rain_today >= 70:
        run_status, run_cls, run_note = "No-Go", "badge-bad", "Move heavy cardio indoors today due to air quality or rain."
    elif t >= 33 or t <= 1 or rain_today >= 45:
        run_status, run_cls, run_note = "Caution", "badge-warn", "Hydrate well or aim for early morning / evening windows."
    else:
        run_status, run_cls, run_note = "Go", "badge-go", "Comfortable conditions for outdoor running or cycling."

    if uv_max >= 8:
        uv_status, uv_cls, uv_note = "Very High", "badge-bad", "Use SPF 50+, sunglasses, and seek shade between 11 AM–3 PM."
    elif uv_max >= 6:
        uv_status, uv_cls, uv_note = "High", "badge-warn", "Apply broad-spectrum sunscreen before heading outside."
    else:
        uv_status, uv_cls, uv_note = "Low / Mod", "badge-go", "Minimal UV risk today for normal outdoor plans."

    if a > 100:
        aq_status, aq_cls, aq_note = "Unhealthy", "badge-bad", f"US AQI is {int(a)}. Sensitive groups should limit outdoor time."
    elif a > 50:
        aq_status, aq_cls, aq_note = "Moderate", "badge-warn", f"US AQI is {int(a)}. Acceptable for most outdoor activities."
    else:
        aq_status, aq_cls, aq_note = "Good", "badge-go", f"US AQI is {int(a)}. Clean, breathable air right now."

    if rain_today >= 50 or t <= 0:
        ch_status, ch_cls, ch_note = "Skip Today", "badge-bad", f"{rain_today}% rain risk or freezing temps—better to wait."
    else:
        ch_status, ch_cls, ch_note = "Go", "badge-go", "Great drying window with low chance of rain today."

    cards = [
        ("Running & Cycling", run_status, run_cls, run_note),
        ("Sun & UV Safety", uv_status, uv_cls, uv_note),
        ("Air Quality", aq_status, aq_cls, aq_note),
        ("Car Wash & Chores", ch_status, ch_cls, ch_note),
    ]
    return "".join(
        f'<div class="p-4 rounded-xl border border-slate-200 bg-slate-50">'
        f'<div class="flex items-center justify-between gap-2 mb-2">'
        f'<span class="font-bold text-sm text-slate-900">{title}</span>'
        f'<span class="text-xs font-bold px-2.5 py-0.5 rounded-full {cls}">{status}</span>'
        f'</div>'
        f'<p class="text-xs text-slate-600 leading-relaxed">{note}</p>'
        f'</div>'
        for title, status, cls, note in cards
    )


def render_city_html(
    city: Dict[str, Any],
    weather: Dict[str, Any],
    aqi_data: Dict[str, Any],
    all_cities: List[Dict[str, Any]],
) -> str:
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
    temp_attr = f"{temp_c}" if isinstance(temp_c, (int, float)) else ""
    feels_attr = f"{feels_c}" if isinstance(feels_c, (int, float)) else ""

    seo = build_city_seo_tags(
        city,
        {
            "temp_str": temp_str,
            "condition": condition,
            "uv_max": uv_max,
            "rain_today": rain_today,
            "aqi_val": aqi_val,
        },
    )

    times = daily.get("time") or []
    hi_list = daily.get("temperature_2m_max") or []
    lo_list = daily.get("temperature_2m_min") or []
    rain_list = daily.get("precipitation_probability_max") or []
    rows_html = ""
    for i, day_str in enumerate(times[:7]):
        hi_val = hi_list[i] if i < len(hi_list) and isinstance(hi_list[i], (int, float)) else None
        lo_val = lo_list[i] if i < len(lo_list) and isinstance(lo_list[i], (int, float)) else None
        hi = f"{round(hi_val)}°C" if hi_val is not None else "--"
        lo = f"{round(lo_val)}°C" if lo_val is not None else "--"
        hi_attr = f' data-c="{hi_val}"' if hi_val is not None else ""
        lo_attr = f' data-c="{lo_val}"' if lo_val is not None else ""
        rp = f"{rain_list[i]}%" if i < len(rain_list) and rain_list[i] is not None else "0%"
        rows_html += (
            f'<tr class="hover:bg-slate-50">'
            f'<td class="py-2.5 px-4 font-medium text-slate-900 whitespace-nowrap">{day_str}</td>'
            f'<td class="py-2.5 px-4 text-sky-700 font-medium whitespace-nowrap">{rp}</td>'
            f'<td class="py-2.5 px-4 font-semibold whitespace-nowrap"><span class="tval"{hi_attr}>{hi}</span> <span class="text-slate-400 font-normal">/ <span class="tval"{lo_attr}>{lo}</span></span></td>'
            f'</tr>'
        )

    related = [c for c in all_cities if c["cc"] == city["cc"] and c["name"] != city["name"]][:6]
    if len(related) < 6:
        extras = [c for c in all_cities if c["cc"] != city["cc"] and c["name"] != city["name"]][: 6 - len(related)]
        related.extend(extras)
    related_html = "".join(
        f'<a href="{city_path(rc)}" class="block bg-slate-50 rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs font-semibold text-slate-800 hover:border-sky-400 hover:bg-sky-50 transition">'
        f'{rc["name"]}, {rc["state"]} &rarr;</a>'
        for rc in related
    )

    activity_html = build_activity_cards(temp_c, rain_today, uv_max, aqi_val)
    updated_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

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
    widget_url = f"{SITE_URL}/widget{rel_url}"
    embed_snippet = (
        f'&lt;iframe src="{widget_url}" width="300" height="140" frameborder="0" '
        f'title="{city["name"]}, {city["state"]} Weather by climi.net"&gt;&lt;/iframe&gt;\n'
        f'&lt;p style="font-size:11px;margin:4px 0 0;"&gt;&lt;a href="{canonical}"&gt;{city["name"]} Weather by climi.net&lt;/a&gt;&lt;/p&gt;'
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(seo['title'])}</title>
  <meta name="description" content="{html.escape(seo['description'])}" />
  <link rel="canonical" href="{canonical}" />
  <script type="application/ld+json">{schema_json}</script>
{get_gtm_head_snippet()}
{get_inline_css()}
</head>
<body class="bg-slate-50 text-slate-900 font-sans antialiased overflow-x-hidden">
{get_gtm_body_snippet()}
{get_header_html('cities')}
  <main class="max-w-5xl mx-auto px-4 py-6 sm:py-10 space-y-6">
    <div class="flex items-center justify-between gap-2 flex-wrap">
      <nav aria-label="Breadcrumb" class="text-xs text-slate-500 flex items-center gap-1.5 flex-wrap">
        <a href="/" class="hover:text-sky-600">Home</a>
        <span>/</span>
        <span class="text-slate-800 font-medium">{city['name']}, {city['state']}</span>
      </nav>
      <button id="unitToggle" type="button" class="text-xs font-bold bg-white border border-slate-300 hover:border-sky-400 px-3 py-1 rounded-full cursor-pointer transition">Show °F</button>
    </div>

    <section class="bg-gradient-to-br from-slate-900 to-sky-950 text-white rounded-2xl p-5 sm:p-8 shadow-md">
      <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
        <span class="text-xs font-semibold text-sky-300">Updated {updated_iso}</span>
        <span class="text-xs bg-white/10 px-2.5 py-0.5 rounded-full">{city['country']}</span>
      </div>
      <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 class="text-2xl sm:text-4xl font-extrabold">{html.escape(seo['h1'])}</h1>
          <p class="text-sm text-slate-300 mt-1">{condition} &bull; Feels like <span class="tval" data-c="{feels_attr}">{feels_str}</span></p>
        </div>
        <div class="text-4xl sm:text-5xl font-extrabold tracking-tight"><span class="tval" data-c="{temp_attr}">{temp_str}</span></div>
      </div>
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-6 text-xs">
        <div class="bg-white/10 rounded-xl p-3"><div class="text-slate-300">Humidity</div><div class="font-bold text-base mt-0.5">{humidity}%</div></div>
        <div class="bg-white/10 rounded-xl p-3"><div class="text-slate-300">Wind</div><div class="font-bold text-base mt-0.5">{wind_str}</div></div>
        <div class="bg-white/10 rounded-xl p-3"><div class="text-slate-300">UV Index</div><div class="font-bold text-base mt-0.5">{uv_max}</div></div>
        <div class="bg-white/10 rounded-xl p-3"><div class="text-slate-300">US AQI</div><div class="font-bold text-base mt-0.5">{aqi_val}</div></div>
      </div>
    </section>

    <section class="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm">
      <p class="text-sm text-slate-700 leading-relaxed">
        Right now in <strong>{city['name']}, {city['state']}</strong>, it is <strong>{temp_str}</strong> with <strong>{condition}</strong> skies, {humidity}% humidity, and winds at {wind_str}. Today's UV index peaks at {uv_max} with a {rain_today}% chance of rain and a current US AQI of {aqi_val}.
      </p>
    </section>

    <section class="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm">
      <h2 class="font-bold text-lg text-slate-900 mb-3">Today's &ldquo;Go / No-Go&rdquo; Activity Scorecard</h2>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {activity_html}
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
      <h2 class="font-bold text-lg">Explore More Cities</h2>
      <div class="grid grid-cols-2 sm:grid-cols-3 gap-3">
        {related_html}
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

    <section data-nosnippet class="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-3">
      <h2 class="font-bold text-lg">Free Embeddable Weather Widget</h2>
      <p class="text-xs text-slate-600">Add live {city['name']} weather to your blog, hotel site, or local directory. Updates automatically every hour.</p>
      <div class="overflow-x-auto">
        <iframe src="/widget{rel_url}" width="300" height="140" frameborder="0" title="{city['name']} Weather Widget" style="border:1px solid #e2e8f0;border-radius:12px;"></iframe>
      </div>
      <textarea id="embedCode" readonly rows="3" style="width:100%;font-family:monospace;font-size:11px;background:#0f172a;color:#7dd3fc;padding:10px;border-radius:10px;border:1px solid #334155;resize:none;">{embed_snippet}</textarea>
      <div class="flex items-center gap-3 flex-wrap">
        <button type="button" onclick="const ta=document.getElementById('embedCode');ta.select();navigator.clipboard&&navigator.clipboard.writeText(ta.value);document.getElementById('copyMsg').style.display='inline';" class="bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold px-4 py-2 rounded-xl cursor-pointer transition">Copy Embed Code</button>
        <a href="/weather-widget/" class="text-xs font-semibold text-sky-700 hover:underline">All Widget Options</a>
        <span id="copyMsg" style="display:none;font-size:12px;color:#059669;font-weight:600;">Copied!</span>
      </div>
    </section>
  </main>
{get_footer_html()}
  <script>
    let isF = false;
    const btn = document.getElementById('unitToggle');
    if (btn) {{
      btn.addEventListener('click', () => {{
        isF = !isF;
        btn.textContent = isF ? 'Show °C' : 'Show °F';
        document.querySelectorAll('.tval[data-c]').forEach(el => {{
          const c = parseFloat(el.getAttribute('data-c'));
          if (!isNaN(c)) {{
            el.textContent = isF ? `${{Math.round(c * 9 / 5 + 32)}}°F` : `${{Math.round(c)}}°C`;
          }}
        }});
      }});
    }}
  </script>
</body>
</html>
"""


def render_widget_html(city: Dict[str, Any], weather: Dict[str, Any], aqi_data: Dict[str, Any]) -> str:
    """Render a compact, zero-JS embeddable weather widget for a city."""
    canonical = f"{SITE_URL}{city_path(city)}"
    cur = weather.get("current", {}) or {}
    daily = weather.get("daily", {}) or {}
    aqi_val = (aqi_data.get("current", {}) or {}).get("us_aqi", "N/A")
    temp_c = cur.get("temperature_2m")
    wmo_code = cur.get("weather_code", 0)
    condition = decode_wmo(wmo_code) if wmo_code is not None else "Clear"
    uv_max = (daily.get("uv_index_max") or [0])[0] or 0
    temp_str = f"{round(temp_c)}°C" if isinstance(temp_c, (int, float)) else "--"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="robots" content="noindex" />
  <title>{city['name']} Weather Widget | climi.net</title>
  <style>
    *{{box-sizing:border-box;margin:0;padding:0}}
    body{{font-family:ui-sans-serif,system-ui,-apple-system,sans-serif;background:linear-gradient(135deg,#0f172a,#082f49);color:#fff;padding:14px;height:100vh;display:flex;flex-direction:column;justify-content:space-between}}
    a{{color:#7dd3fc;text-decoration:none;font-weight:600}}
    a:hover{{text-decoration:underline}}
    .top{{display:flex;justify-content:space-between;align-items:flex-start;gap:8px}}
    .city{{font-size:15px;font-weight:800;line-height:1.2}}
    .cond{{font-size:11px;color:#cbd5e1;margin-top:3px}}
    .temp{{font-size:32px;font-weight:800;line-height:1}}
    .meta{{display:flex;justify-content:space-between;font-size:11px;color:#cbd5e1;border-top:1px solid rgba(255,255,255,.12);padding-top:8px}}
  </style>
</head>
<body>
  <div class="top">
    <div>
      <div class="city">{city['name']}, {city['state']}</div>
      <div class="cond">{condition}</div>
    </div>
    <div class="temp">{temp_str}</div>
  </div>
  <div class="meta">
    <span>UV {uv_max} &bull; AQI {aqi_val}</span>
    <a href="{canonical}" target="_blank" rel="noopener">climi.net</a>
  </div>
</body>
</html>
"""


def render_widget_landing_page(enriched_cities: List[Dict[str, Any]]) -> str:
    """Render an indexable /weather-widget/ hub for free zero-JS weather & AQI embeds."""
    canonical = f"{SITE_URL}/weather-widget/"
    options_html = ""
    for item in enriched_cities:
        c = item["city"]
        rel = city_path(c)
        label = f"{c['name']}, {c['state']} ({c['country']})"
        selected = " selected" if rel == "/us/florida/tampa/" else ""
        options_html += f'<option value="{rel}" data-label="{html.escape(c["name"])} Weather by climi.net"{selected}>{html.escape(label)}</option>'

    schema_json = json.dumps(
        [
            {
                "@context": "https://schema.org",
                "@type": "WebPage",
                "name": "Free Weather & AQI Widget for Websites",
                "url": canonical,
                "description": "Free zero-JS HTML weather, UV index, and US AQI embed widget for websites, blogs, and Notion.",
            },
            {
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE_URL}/"},
                    {"@type": "ListItem", "position": 2, "name": "Free Weather Widget", "item": canonical},
                ],
            },
        ],
        indent=2,
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Free Weather &amp; AQI Widget (Zero-JS HTML) | climi.net</title>
  <meta name="description" content="Embed a free, zero-JS weather, UV index, and US AQI widget on any website. No API key or signup required." />
  <link rel="canonical" href="{canonical}" />
  <script type="application/ld+json">{schema_json}</script>
{get_gtm_head_snippet()}
{get_inline_css()}
</head>
<body class="bg-slate-50 text-slate-900 font-sans antialiased overflow-x-hidden">
{get_gtm_body_snippet()}
{get_header_html('widget')}
  <main class="max-w-5xl mx-auto px-4 py-6 sm:py-10 space-y-6">
    <section class="bg-gradient-to-br from-slate-900 to-sky-950 text-white rounded-2xl p-5 sm:p-8 shadow-md space-y-3">
      <span class="text-xs font-semibold text-sky-300 uppercase tracking-wider">Free Forever &bull; Zero-JS Embed</span>
      <h1 class="text-2xl sm:text-4xl font-extrabold">Free Embeddable Weather, UV &amp; AQI Widget</h1>
      <p class="text-sm text-slate-300 max-w-2xl">Add hourly updated weather, UV index, and US AQI to any blog, hotel site, WordPress page, or Notion doc with a lightweight HTML snippet. No API key or account needed.</p>
    </section>

    <section class="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4 items-end">
        <div>
          <label for="widgetCitySelect" class="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-2">Choose City</label>
          <select id="widgetCitySelect" class="w-full text-sm bg-white border border-slate-300 rounded-xl px-3.5 py-2.5 focus:outline-none focus:ring-2 focus:ring-sky-500">
            {options_html}
          </select>
        </div>
        <div class="text-xs text-slate-500">
          Attribution link stays in the free snippet so the widget stays free.
        </div>
      </div>

      <div class="overflow-x-auto">
        <iframe id="widgetPreviewFrame" src="/widget/us/florida/tampa/" style="width:100%;max-width:340px;height:145px;border:1px solid #e2e8f0;border-radius:12px;" frameborder="0" title="Tampa Weather Widget Preview"></iframe>
      </div>

      <textarea id="widgetSnippetBox" readonly rows="4" style="width:100%;font-family:monospace;font-size:11px;background:#0f172a;color:#7dd3fc;padding:12px;border-radius:12px;border:1px solid #334155;"></textarea>

      <div class="flex items-center gap-3 flex-wrap">
        <button id="copyWidgetBtn" type="button" class="bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold px-4 py-2.5 rounded-xl cursor-pointer transition">Copy HTML Snippet</button>
        <span id="widgetCopyMsg" class="hidden text-xs font-semibold text-emerald-700">Copied to clipboard!</span>
      </div>
    </section>

    <section class="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs text-slate-600">
      <div><strong class="block text-slate-900 text-sm mb-1">1. Zero-JS Core</strong>No heavy client scripts or third-party trackers slowing down your page.</div>
      <div><strong class="block text-slate-900 text-sm mb-1">2. UV &amp; AQI Ready</strong>Displays live temperature, condition, peak UV index, and US AQI.</div>
      <div><strong class="block text-slate-900 text-sm mb-1">3. Works Everywhere</strong>Paste into WordPress Custom HTML, Blogger, static HTML, or embeds.</div>
    </section>
  </main>
{get_footer_html()}
  <script>
    const sel = document.getElementById('widgetCitySelect');
    const frame = document.getElementById('widgetPreviewFrame');
    const box = document.getElementById('widgetSnippetBox');
    const copyBtn = document.getElementById('copyWidgetBtn');
    const copyMsg = document.getElementById('widgetCopyMsg');

    function updateWidgetSnippet() {{
      const rel = sel.value;
      const opt = sel.options[sel.selectedIndex];
      const lbl = opt ? opt.getAttribute('data-label') : 'Weather by climi.net';
      frame.src = `/widget${{rel}}`;
      box.value =
        `<iframe src="${{location.origin}}/widget${{rel}}" width="100%" height="145" style="max-width:320px;border:1px solid #e2e8f0;border-radius:12px;" frameborder="0" title="${{lbl}}"></iframe>\\n` +
        `<p style="font-size:11px;margin:4px 0 0;"><a href="${{location.origin}}${{rel}}">${{lbl}}</a></p>`;
    }}

    sel.addEventListener('change', updateWidgetSnippet);
    copyBtn.addEventListener('click', () => {{
      box.select();
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(box.value);
      }}
      copyMsg.classList.remove('hidden');
    }});

    updateWidgetSnippet();
  </script>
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
{get_inline_css()}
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


def build_priority_links_html() -> str:
    """Internal-link hub pointing directly to priority city pages awaiting indexation."""
    items = "".join(
        f'<a href="/{cc}/{slugify(state)}/{slugify(name)}/" '
        f'class="block bg-slate-50 rounded-xl border border-slate-200 px-3.5 py-2.5 '
        f'text-xs font-semibold text-slate-800 hover:border-sky-400 hover:bg-sky-50 transition">'
        f'{name} Weather &amp; AQI &rarr;</a>'
        for name, state, cc in PRIORITY_CITIES
    )
    return (
        '<section aria-label="Featured Global Cities" class="mt-10 bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-3">'
        '<div class="flex items-center justify-between gap-2">'
        '<h2 class="text-lg font-extrabold text-slate-900">Featured Global Cities</h2>'
        '<span class="text-xs text-slate-500">Direct forecast links</span>'
        '</div>'
        f'<div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">{items}</div>'
        '</section>'
    )


def render_homepage(enriched_cities: List[Dict[str, Any]]) -> str:
    """Render the responsive homepage with live auto-location, global search, and 65+ city directory."""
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

    priority_strip_html = build_priority_cities_section()
    priority_links_html = build_priority_links_html()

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
{get_inline_css()}
</head>
<body class="bg-slate-50 text-slate-900 font-sans antialiased overflow-x-hidden">
{get_gtm_body_snippet()}
{get_header_html('home')}
  <main class="max-w-5xl mx-auto px-4 py-6 sm:py-10">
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

    <!-- Priority US & North America Strip -->
    {priority_strip_html}

    <!-- Priority Internal Links for Crawl Depth -->
    {priority_links_html}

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

    <!-- Free Embeddable Widget Promo -->
    <section class="mt-10 bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div>
        <h2 class="font-bold text-lg text-slate-900">Free Embeddable Weather Widget</h2>
        <p class="text-xs text-slate-600 mt-1 max-w-xl">Own a blog, hotel, or local site? Pick any city or copy our zero-JS HTML widget for free.</p>
      </div>
      <a href="/weather-widget/" class="bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold px-4 py-2.5 rounded-xl transition shrink-0 text-center">Get Free Widget</a>
    </section>
  </main>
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
      const providers = [
        {{
          url: 'https://ipwho.is/',
          parse: (d) => (d && d.success !== false && d.latitude && d.longitude)
            ? {{ lat: d.latitude, lon: d.longitude, label: [d.city, d.country].filter(Boolean).join(', ') }}
            : null
        }},
        {{
          url: 'https://ipapi.co/json/',
          parse: (d) => (d && d.latitude && d.longitude)
            ? {{ lat: d.latitude, lon: d.longitude, label: [d.city, d.country_name].filter(Boolean).join(', ') }}
            : null
        }}
      ];
      for (const p of providers) {{
        try {{
          const controller = new AbortController();
          const t = setTimeout(() => controller.abort(), 3500);
          const res = await fetch(p.url, {{ signal: controller.signal }});
          clearTimeout(t);
          if (!res.ok) continue;
          const data = await res.json();
          const parsed = p.parse(data);
          if (parsed) {{
            loadLiveWeather(parsed.lat, parsed.lon, parsed.label || 'Your Location', 'Detected near you');
            return;
          }}
        }} catch (e) {{}}
      }}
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


def retire_legacy_ie_dir(out_dir: str) -> None:
    """Remove stale dist/ie output during rebuilds."""
    legacy_dir = os.path.join(out_dir, "ie")
    if os.path.isdir(legacy_dir):
        shutil.rmtree(legacy_dir)


def main() -> None:
    """Generate the entire climi.net static site inside dist/."""
    print(f"Building climi.net for {len(CITIES)} cities...")
    retire_legacy_ie_dir(OUT_DIR)
    enriched = fetch_all_city_data(CITIES)

    sitemap_urls: List[str] = [f"{SITE_URL}/", f"{SITE_URL}/weather-widget/"]

    # 1. Homepage
    write_file(os.path.join(OUT_DIR, "index.html"), render_homepage(enriched))

    # 2. Indexable Widget Landing Page
    write_file(os.path.join(OUT_DIR, "weather-widget", "index.html"), render_widget_landing_page(enriched))

    # 3. City pages + Embeddable widgets
    for item in enriched:
        city = item["city"]
        rel = city_path(city).strip("/")
        out_path = os.path.join(OUT_DIR, rel, "index.html")
        write_file(out_path, render_city_html(city, item["weather"], item["aqi"], CITIES))
        widget_path = os.path.join(OUT_DIR, "widget", rel, "index.html")
        write_file(widget_path, render_widget_html(city, item["weather"], item["aqi"]))
        sitemap_urls.append(f"{SITE_URL}/{rel}/")

    # 4. Trust / AdSense-ready pages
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

    # 5. Cloudflare Pages _redirects (keeps /lander and retires /ie/* after hourly builds)
    write_file(
        os.path.join(OUT_DIR, "_redirects"),
        "/lander   /   301\n/lander/  /   301\n/ie/*     /   301\n",
    )

    # 6. Sitemap.xml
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

    # 7. robots.txt
    robots_txt = f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n"
    write_file(os.path.join(OUT_DIR, "robots.txt"), robots_txt)

    print(f"Done! Generated {len(sitemap_urls)} pages + _redirects + sitemap.xml + robots.txt in '{OUT_DIR}/'.")


if __name__ == "__main__":
    main()
