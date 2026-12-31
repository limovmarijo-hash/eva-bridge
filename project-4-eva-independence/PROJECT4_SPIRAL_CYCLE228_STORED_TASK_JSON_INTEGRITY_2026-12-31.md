# Slobodna Eva — Spiralni ciklus 228: odbijanje neispravnog spremljenog JSON zahtjeva

## Nalaz
Ciklus 227 zatvara nepodudaranje schema-v1 i schema-v2 spremljenih zahtjeva. Pregled status-read puta pokazuje zasebnu granicu: JSON parser mora odbiti neispravan zapis i duplicirane ključeve u spremljenom requestu prije nego što relay pročita bilo što iz result grane.

## Izolirana regresija
- Pokriti neispravan JSON, duplicirani top-level ključ i duplicirani ugniježđeni ključ u spremljenom zahtjevu.
- Za svaki slučaj zahtijevati stored_task_invalid.
- Potvrditi trag čitanja koji sadrži isključivo točnu request putanju; result grana ne smije biti pročitana.
- Bez produkcijskog koda: postojeći strogi parser ostaje nepromijenjen.

## Sigurnosne granice
Test-only, fail-closed. Ne mijenja ActivationConsumer, Bridge, lokalni runtime, scheduler, Chrome/UIA, fokus, tipkanje, Enter, navigaciju ni slanje poruka. thread_identity_verified=false, send_authorized=false, message_sent=false i read_only=true ostaju nepromijenjeni. Bez tajni, plaćenih servisa ili novih ovisnosti. Draft/nespojeno; naslagano na Spiral 227, ne na main. Exact-head Python 3.10–3.14 i Windows CI obvezni.
