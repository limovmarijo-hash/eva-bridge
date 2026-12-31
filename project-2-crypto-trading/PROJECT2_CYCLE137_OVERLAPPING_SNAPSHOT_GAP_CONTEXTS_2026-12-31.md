# Projekt 2 — ciklus 137: preklapanje forenzičkih prozora snapshot-gap događaja

## Nalaz
Dosadašnji ciklusi zasebno provjeravaju prethodni i sljedeći prozor dokaza. Nedostaje izravna regresija za drugi stvarni ne-reset snapshot gap koji se pojavi unutar pet događaja nakon prvog jaza.

## Izolirana provjera
Test stvara dva uzastopna ne-reset snapshot jaza. Provjerava da je drugi gap-snapshot istodobno sljedeći dokaz prvog konteksta i središnji događaj vlastitog konteksta, da oba konteksta zadrže vlastite točne pet-događajne prozore, da se ne miješaju i da ukupni status ostane REVIEW_REQUIRED.

## Granice
PAPER/research, test-only. Nema promjena produkcijskog replaya, strategije, pragova, fillova, naknada, slippagea, računa, naloga, sredstava, tajni, plaćenih servisa, novih ovisnosti ili lokalnog Lenovo/EVA runtimea. Nema tvrdnje o tržišnim podacima ili profitabilnosti. Draft/nespojeno; naslagano na ciklus 136, ne na main. Exact-head Python 3.10–3.14 i Windows CI obvezni.
