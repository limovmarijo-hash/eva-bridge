# Projekt 2 — ciklus 138: reset snapshot u preklapajućim gap prozorima

## Nalaz
Ciklus 137 zaključava dva preklapajuća ne-reset snapshot-gap konteksta. Zasebni raniji ciklusi pokrivaju reset snapshotove unutar prethodnih ili sljedećih prozora, ali nije izravno provjerena njihova kombinacija: reset snapshot između dvaju preklapajućih gap konteksta.

## Izolirana regresija
Test stvara prvi ne-reset gap, zatim reset snapshot, zatim drugi ne-reset gap prije nego što se dovrši pet događaja prvog sljedećeg prozora. Provjerava da reset ostaje kronološki dokaz u oba odgovarajuća prozora, da se ne broji kao treći gap, da oba konteksta zadrže točne neovisne prozore, da broj preskočenih ID-jeva ostane točan i da integritet ostane REVIEW_REQUIRED.

## Granice
PAPER/research, test-only. Nema promjena produkcijskog replaya, strategije, pragova, fillova, naknada, slippagea, trgovačkog ponašanja, računa, naloga, sredstava, tajni, plaćenih servisa, novih ovisnosti ili lokalnog Lenovo/EVA runtimea. Nema tvrdnje o tržišnim podacima ili profitabilnosti. Draft/nespojeno; naslagano na ciklus 137, ne na main. Exact-head Python 3.10–3.14 i Windows CI obvezni.
