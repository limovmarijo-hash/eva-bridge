# Projekt 2 — ciklus 135: višestruki reseti u prethodnom gap kontekstu

## Nalaz

Ciklus 134 potvrđuje jedan reset snapshot u prethodnom prozoru kasnijeg stvarnog ne-reset snapshot jaza. Dodatna granica je više uzastopnih reset epoha unutar istog pet događaja prethodnog prozora.

## Izolirana regresija

Novi PAPER/research test umeće dva reset snapshot događaja, svaki nakon pada update ID-a na 1, prije kasnijeg ne-reset snapshot skoka. Provjerava točno dva reset brojača, jedan stvarni snapshot gap, dva preskočena ID-a, točan kronološki slijed svih pet prethodnih događaja, pet sljedećih događaja bez dopunjavanja te REVIEW_REQUIRED.

## Sigurnosne granice

Test-only. Nema promjena produkcijskog replaya, strategije, pragova, fillova, naknada, slippagea, trgovačkog ponašanja, računa, naloga, sredstava, tajni, plaćenih servisa, novih ovisnosti ili lokalnog Lenovo/EVA runtimea. Nema tvrdnje o profitabilnosti ni stvarnim tržišnim podacima. Draft/nespojeno; naslagano na ciklus 134, ne na main. Exact-head Python 3.10–3.14 i Windows CI obvezni.
