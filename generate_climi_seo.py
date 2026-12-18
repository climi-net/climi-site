# ... existing code ...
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
# ... existing code ...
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
# ... existing code ...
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
# ... existing code ...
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
# ... existing code ...
