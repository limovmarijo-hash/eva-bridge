# Slobodna Eva — Spiralni ciklus 233: escapirani delimitatori JSON stringova

## Neovisna provjera
Ciklusi 231–232 potvrđuju granicu dubine 256 za obične i izmjenično ugniježđene JSON spremnike. Decoder prije parsiranja skenira tekst i mora zanemariti znakove `[`, `]`, `{` i `}` unutar stringova, uključujući escapirane navodnike i obrnute kose crte.

## Izolirana regresija
- Pohraniti valjan schema-v2 zahtjev čiji string parametar sadrži sve četiri zagrade, navodnik i obrnutu kosu crtu.
- Pozvati read-only statusni put i potvrditi da zahtjev ostaje valjan te da nedostajući rezultat daje samo `queued`.
- Potvrditi točan redoslijed čitanja: samo odgovarajuća datoteka zahtjeva na `requests-v2`, zatim odgovarajuća datoteka rezultata na `results-v2`.

## Granice
Test-only, fail-closed regresija. Bez promjene produkcijskog decoder-a, Bridgea, ActivationConsumera, lokalnog runtimea, schedulera, Chrome/UIA, fokusa, tipkanja, Entera, navigacije, slanja poruka, SQLite ili Ollama. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` i `read_only=true` ostaju nepromijenjeni. Free-only; bez tajni, plaćenih servisa ili novih ovisnosti. Draft/nespojeno; naslagano na Spiral ciklus 232, ne na `main`. Potrebna je exact-head provjera Python 3.10–3.14 i Windows CI.
