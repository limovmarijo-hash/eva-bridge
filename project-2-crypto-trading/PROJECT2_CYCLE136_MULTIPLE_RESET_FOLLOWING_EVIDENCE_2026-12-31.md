# Projekt 2 — ciklus 136: višestruki reseti u sljedećem gap kontekstu

## Nalaz

Ciklus 135 potvrđuje dva reset snapshot događaja u prethodnom prozoru kasnijeg stvarnog ne-reset jaza. Zrcalna granica je više reset epoha unutar sljedećeg pet-događajnog prozora istog jaza.

## Izolirana regresija

Novi PAPER/research test postavlja dva reset snapshot događaja unutar sljedećeg prozora. Provjerava dva reset brojača, jedan stvarni gap, točan broj preskočenih ID-jeva, svih pet sljedećih događaja kronološkim redom bez dopunjavanja i status REVIEW_REQUIRED.

## Sigurnosne granice

Test-only. Nema promjena produkcijskog replaya, strategije, pragova, fillova, naknada, slippagea, trgovačkog ponašanja, računa, naloga, sredstava, tajni, plaćenih servisa, novih ovisnosti ili lokalnog Lenovo/EVA runtimea. Nema tvrdnje o profitabilnosti ni stvarnim tržišnim podacima. Draft/nespojeno; naslagano na ciklus 135, ne na main. Exact-head Python 3.10–3.14 i Windows CI obvezni.