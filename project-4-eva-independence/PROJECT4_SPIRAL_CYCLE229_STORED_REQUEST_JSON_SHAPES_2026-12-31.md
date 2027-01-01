# Slobodna Eva — Spiralni ciklus 229: JSON korijenski tipovi i konačnost spremljenog zahtjeva

## Nalaz
Ciklus 228 dokazuje da neispravan JSON i duplicirani ključevi u spremljenom zahtjevu zaustavljaju status-read prije čitanja result grane. Preostaje izravno zaključati istu granicu za valjan JSON koji nije objekt i za numeričke rubne slučajeve koje strogi dekoder mora odbiti.

## Izolirana regresija
- Pokriti JSON korijenske vrijednosti niza i null.
- Pokriti nestandardni NaN i eksponent koji se dekodira u beskonačan float.
- Za svaki slučaj zahtijevati stored_task_invalid.
- Trag čitanja mora sadržavati samo točnu request putanju; result grana ne smije biti pročitana.

## Sigurnosne granice
Test-only, fail-closed. Nema promjena produkcijskog koda, ActivationConsumera, Bridgea, lokalnog runtimea, schedulera, Chrome/UIA, fokusa, tipkanja, Entera, navigacije ni slanja poruka. thread_identity_verified=false, send_authorized=false, message_sent=false i read_only=true ostaju nepromijenjeni. Bez tajni, plaćenih servisa ili novih ovisnosti. Draft/nespojeno; naslagano na Spiral 228, ne na main. Exact-head Python 3.10–3.14 i Windows CI obvezni.
