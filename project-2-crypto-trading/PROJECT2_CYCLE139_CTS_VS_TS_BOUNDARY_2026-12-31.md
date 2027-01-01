# Projekt 2 — ciklus 139: razdvajanje trade timestamp-a od order-book cts-a

## Nalaz
Sedmodnevni javni BTCUSDT arhivski audit (2026-12-14 do 2026-12-20) završio je s MULTI_DAY_ARCHIVE_CLOCK_AUDIT_OK. Ipak, usporedni clock-alignment brojači pokazuju da se broj tradeova kojima se može pridružiti prethodno stanje knjige razlikuje kada se koristi order-book cts nasuprot transportnom ts (npr. 2026-12-14: 3,403,068 nasuprot 3,403,025). To nije dokaz pogreške: semantika dvaju satova mora ostati eksplicitna.

## Izolirana regresija
Dodana je sintetička granica u kojoj je delta dostupna na cts=1100, ali transportni ts=1300, a trade se događa na 1150. Test zahtijeva da replay koristi cts, primijeni delta prije tradea i pripiše cijenu novom opposite-book nivou. Time se sprječava slučajno prebacivanje na transportni ts.

## Granice
PAPER/research, test-only. Nema promjena produkcijskog replaya, strategije, pragova, fillova, naknada, slippagea, trgovačkog ponašanja, računa, naloga, sredstava, tajni, plaćenih servisa, novih ovisnosti ili lokalnog Lenovo/EVA runtimea. Nema tržišnog signala ni tvrdnje o profitabilnosti. Draft/nespojeno; naslagano na ciklus 138, ne na main. Exact-head Python 3.10–3.14 i Windows CI obvezni.
