# Slobodna Eva — Spiralni ciklus 227: odbijanje spremljenog staging zahtjeva schema-v1

## Nalaz
Ciklus 226 provjerava nepodudaranje ugrađenog task ID-a i putanje. Zasebna granica staging protokola jest spremljeni zahtjev schema-v1: zajednički Bridge validator ga prihvaća za neke bezopasne operacije, ali staging relay mora zahtijevati schema-v2.

## Izolirana regresija
Test sprema inače valjan health_check zahtjev schema-v1 pod očekivanu putanju. Status mora završiti s stored_task_mismatch, a trag čitanja smije sadržavati samo točnu staging request putanju; result grana ne smije se čitati.

## Sigurnosne granice
Test-only, fail-closed. Nema produkcijskog koda, ActivationConsumer povezivanja, lokalnog Bridge zadatka, UIA/Chrome interakcije, fokusa, tipkanja, Entera, navigacije ili slanja poruke. thread_identity_verified=false, send_authorized=false, message_sent=false i read_only=true ostaju nepromijenjeni. Nema promjena stabilnog Lenovo/Windows runtimea, Bridgea, schedulera, Chrome sesije, SQLite ili Ollama. Free-only; bez tajni, plaćenih servisa ili novih ovisnosti. Draft/nespojeno; naslagano na Spiral 226, ne na main. Exact-head Python 3.10–3.14 i Windows CI obvezni.
