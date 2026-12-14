# Wybiegaj

Generator tras biegowych dla polskich miast. Wpisujesz kilometry, a aplikacja proponuje pętle po ulicach i ścieżkach, omijając duże skrzyżowania i główne ulice, z uwzględnieniem terenu, pogody i pory dnia. Drugi tryb układa trasę w kształcie (serce, gwiazda, piłka albo własny rysunek).

## Funkcje
- 6 miast: Kraków, Warszawa, Wrocław, Poznań, Gdańsk, Łódź
- Pętla na dystans: 16 wariantów, 3 najlepsze z oceną (skrzyżowania, zieleń, główne ulice, przewyższenie)
- Trasy w kształcie (GPS art) z oceną podobieństwa
- Profil wysokości, znaczniki kilometrów, nazwy ulic, wskazówki krok po kroku
- Pogoda na żywo z Open-Meteo (gdy strona działa poza claude.ai), godziny wschodu i zachodu słońca
- Eksport GPX do Garmin Connect i Stravy

## Uruchomienie lokalne
Strona jest statyczna, ale wczytuje dane przez `fetch`, więc potrzebuje serwera:

```bash
python3 -m http.server 8000
# otwórz http://localhost:8000
```

## Jak działa
- `data/<miasto>.json`: graf ulic (węzły, krawędzie z długością, klasą drogi, flagami zieleń/woda i nazwą ulicy)
- `data/<miasto>-base.json`: parki, woda i rzeki do rysowania mapy
- `data/<miasto>-ele.json`: wysokość każdego węzła (w decymetrach)
- Routing: A* w przeglądarce z funkcją kosztu (główne ulice, przecięcia dużych ulic, zieleń, woda, teren, pogoda)

## Odtworzenie danych
Skrypty w `scripts/` pobierają dane z Overture Maps (OpenStreetMap, ODbL) i AWS Terrain Tiles:

```bash
pip install pyarrow shapely pandas numpy requests pillow
python3 scripts/stats.py "release/2026-11-18.0/theme=transportation/type=segment/" stats_segment.json
# ... analogicznie water i land_use, potem:
bash scripts/city.sh krakow 19.86,50.01,20.04,50.10
python3 scripts/ele.py krakow
```

Skrypty mają zakodowane ścieżki `/tmp/work`, do poprawienia przy przenoszeniu.

## Licencja danych
© współtwórcy OpenStreetMap, przez Overture Maps (ODbL).
