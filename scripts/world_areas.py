"""The cities beyond Türkiye, collected ahead of time (user's decision, 24 Oct 2026): harvested and built like the
Turkish ones, but not listed in public/data/t/index.json until the user decides they go live (SHOW_WORLD).

Each city is its historic centre: (lat, lon, size), size "L" for a large centre, "M" for a medium one, "S" for a small
one; the area is a box around it. Slugs start with "w-". Names in Turkish (the site's English names come later).
"""

SHOW_WORLD = True   # user: "Önce kontrol et, aç" (3 Nov 2026), after a sample check

HALF = {"L": (0.03, 0.045), "M": (0.02, 0.03), "S": (0.012, 0.018)}

CITIES = {
    # the Balkans, Greece and the eastern Mediterranean: the Ottoman studios photographed these too
    "w-atina": ("Atina", 37.975, 23.728, "M"),
    "w-selanik": ("Selanik", 40.635, 22.945, "M"),
    "w-sarajevo": ("Saraybosna", 43.858, 18.428, "S"),
    "w-mostar": ("Mostar", 43.337, 17.815, "S"),
    "w-uskup": ("Üsküp", 41.997, 21.433, "S"),
    "w-sofya": ("Sofya", 42.696, 23.325, "M"),
    "w-belgrad": ("Belgrad", 44.817, 20.457, "M"),
    "w-bukres": ("Bükreş", 44.432, 26.100, "M"),
    "w-rodos": ("Rodos", 36.445, 28.226, "S"),
    "w-lefkosa": ("Lefkoşa", 35.175, 33.362, "S"),
    "w-kudus": ("Kudüs", 31.777, 35.232, "S"),
    "w-sam": ("Şam", 33.511, 36.306, "S"),
    "w-beyrut": ("Beyrut", 33.896, 35.503, "M"),
    "w-halep": ("Halep", 36.200, 37.158, "S"),
    "w-kahire": ("Kahire", 30.045, 31.250, "L"),
    "w-iskenderiye": ("İskenderiye", 31.200, 29.905, "M"),
    "w-tunus": ("Tunus", 36.799, 10.170, "S"),
    "w-cezayir": ("Cezayir", 36.785, 3.060, "S"),
    "w-fas": ("Fas", 34.064, -4.975, "S"),
    "w-marakes": ("Marakeş", 31.628, -7.988, "S"),
    "w-tiflis": ("Tiflis", 41.693, 44.805, "S"),
    "w-baku": ("Bakü", 40.366, 49.835, "S"),
    "w-tahran": ("Tahran", 35.684, 51.418, "M"),
    "w-isfahan": ("İsfahan", 32.657, 51.677, "S"),
    "w-semerkant": ("Semerkant", 39.655, 66.975, "S"),
    "w-buhara": ("Buhara", 39.775, 64.415, "S"),
    # western and central Europe
    "w-roma": ("Roma", 41.897, 12.480, "L"),
    "w-venedik": ("Venedik", 45.437, 12.333, "M"),
    "w-floransa": ("Floransa", 43.771, 11.255, "S"),
    "w-napoli": ("Napoli", 40.845, 14.255, "M"),
    "w-paris": ("Paris", 48.858, 2.335, "L"),
    "w-londra": ("Londra", 51.508, -0.110, "L"),
    "w-edinburgh": ("Edinburgh", 55.951, -3.192, "S"),
    "w-dublin": ("Dublin", 53.346, -6.262, "S"),
    "w-amsterdam": ("Amsterdam", 52.372, 4.895, "M"),
    "w-bruksel": ("Brüksel", 50.847, 4.355, "S"),
    "w-berlin": ("Berlin", 52.517, 13.395, "L"),
    "w-munih": ("Münih", 48.138, 11.575, "M"),
    "w-viyana": ("Viyana", 48.208, 16.370, "M"),
    "w-prag": ("Prag", 50.087, 14.418, "M"),
    "w-budapeste": ("Budapeşte", 47.500, 19.050, "M"),
    "w-krakov": ("Krakov", 50.061, 19.937, "S"),
    "w-varsova": ("Varşova", 52.243, 21.012, "M"),
    "w-kopenhag": ("Kopenhag", 55.678, 12.575, "M"),
    "w-stockholm": ("Stockholm", 59.327, 18.068, "M"),
    "w-barselona": ("Barselona", 41.385, 2.172, "M"),
    "w-madrid": ("Madrid", 40.417, -3.705, "M"),
    "w-lizbon": ("Lizbon", 38.712, -9.138, "M"),
    "w-sevilla": ("Sevilla", 37.389, -5.990, "S"),
    "w-granada": ("Granada", 37.176, -3.592, "S"),
    "w-st-petersburg": ("St. Petersburg", 59.937, 30.315, "L"),
    "w-moskova": ("Moskova", 55.752, 37.617, "M"),
    # the rest of the world
    "w-new-york": ("New York", 40.725, -73.995, "L"),
    "w-washington": ("Washington", 38.893, -77.025, "M"),
    "w-san-francisco": ("San Francisco", 37.790, -122.410, "M"),
    "w-montreal": ("Montreal", 45.505, -73.560, "S"),
    "w-havana": ("Havana", 23.137, -82.358, "S"),
    "w-meksiko": ("Meksiko", 19.433, -99.135, "M"),
    "w-buenos-aires": ("Buenos Aires", -34.607, -58.375, "M"),
    "w-rio": ("Rio de Janeiro", -22.905, -43.180, "M"),
    "w-tokyo": ("Tokyo", 35.680, 139.765, "L"),
    "w-kyoto": ("Kyoto", 35.003, 135.770, "M"),
    "w-pekin": ("Pekin", 39.910, 116.395, "L"),
    "w-sanghay": ("Şanghay", 31.235, 121.485, "M"),
    "w-hong-kong": ("Hong Kong", 22.283, 114.160, "M"),
    "w-singapur": ("Singapur", 1.288, 103.850, "S"),
    "w-mumbai": ("Mumbai", 18.935, 72.835, "M"),
    "w-kalkuta": ("Kalküta", 22.570, 88.355, "M"),
    "w-delhi": ("Delhi", 28.640, 77.230, "M"),
    "w-agra": ("Agra", 27.180, 78.025, "S"),
    "w-sidney": ("Sidney", -33.862, 151.210, "M"),
}

AREAS = {slug: (lat - HALF[sz][0], lon - HALF[sz][1], lat + HALF[sz][0], lon + HALF[sz][1]) for slug, (_, lat, lon, sz) in CITIES.items()}
NAMES = {slug: name for slug, (name, *_) in CITIES.items()}
# the site's English names, where they differ from the Turkish ones
EN = {
    "w-atina": "Athens", "w-selanik": "Thessaloniki", "w-sarajevo": "Sarajevo", "w-uskup": "Skopje", "w-sofya": "Sofia",
    "w-belgrad": "Belgrade", "w-bukres": "Bucharest", "w-rodos": "Rhodes", "w-lefkosa": "Nicosia", "w-kudus": "Jerusalem",
    "w-sam": "Damascus", "w-beyrut": "Beirut", "w-halep": "Aleppo", "w-kahire": "Cairo", "w-iskenderiye": "Alexandria",
    "w-tunus": "Tunis", "w-cezayir": "Algiers", "w-fas": "Fez", "w-marakes": "Marrakesh", "w-tiflis": "Tbilisi", "w-baku": "Baku",
    "w-tahran": "Tehran", "w-isfahan": "Isfahan", "w-semerkant": "Samarkand", "w-buhara": "Bukhara", "w-roma": "Rome",
    "w-venedik": "Venice", "w-floransa": "Florence", "w-napoli": "Naples", "w-londra": "London", "w-bruksel": "Brussels",
    "w-munih": "Munich", "w-viyana": "Vienna", "w-prag": "Prague", "w-budapeste": "Budapest", "w-krakov": "Kraków",
    "w-varsova": "Warsaw", "w-kopenhag": "Copenhagen", "w-barselona": "Barcelona", "w-lizbon": "Lisbon", "w-moskova": "Moscow",
    "w-meksiko": "Mexico City", "w-pekin": "Beijing", "w-sanghay": "Shanghai", "w-singapur": "Singapore", "w-kalkuta": "Kolkata",
    "w-sidney": "Sydney",
}
