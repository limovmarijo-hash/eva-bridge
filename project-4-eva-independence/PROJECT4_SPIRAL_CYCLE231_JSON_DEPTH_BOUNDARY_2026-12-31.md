# Slobodna Eva — Spiralni ciklus 231: granica dubine JSON zahtjeva

## Nalaz
Ciklus 230 zatvara skalarne korijene i predznačene beskonačnosti. Sljedeća uska granica je deterministička dubina ugniježđivanja JSON-a: dekoder mora prihvatiti točno dopuštenu granicu i odbiti jednu razinu iznad nje, bez oslanjanja na različite Python recursion limite.

## Izolirana regresija
- Potvrditi da objektni korijen s ukupnom dubinom 256 prolazi strogi dekoder.
- Odbiti objektni korijen s dubinom 257 kao stored_task_invalid.
- Potvrditi da previše dubok spremljeni zahtjev zaustavlja get_status prije čitanja results-v2 grane; trag čitanja smije sadržavati samo točnu requests-v2 putanju.

## Sigurnosne granice
Test-only, fail-closed. Nema promjena produkcijskog koda, ActivationConsumera, Bridgea, lokalnog runtimea, schedulera, Chrome/UIA, fokusa, tipkanja, Entera, navigacije ni slanja poruka. thread_identity_verified=false, send_authorized=false, message_sent=false i read_only=true ostaju nepromijenjeni. Bez tajni, plaćenih servisa ili novih ovisnosti. Draft/nespojeno; naslagano na Spiral 230, ne na main. Exact-head Python 3.10–3.14 i Windows CI obvezni.
