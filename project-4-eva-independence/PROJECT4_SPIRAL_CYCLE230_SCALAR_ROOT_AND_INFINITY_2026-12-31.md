# Slobodna Eva — Spiralni ciklus 230: skalarni korijeni i predznačene beskonačnosti

## Nalaz
Ciklus 229 pokriva JSON niz/null korijene, NaN i eksponent koji prelazi u beskonačan float. Preostala uska granica su valjani JSON skalarni korijeni (broj, string, boolean) i izričiti nestandardni Infinity/-Infinity tokeni, uključujući njihove ugniježđene oblike.

## Izolirana regresija
- Odbiti korijenske vrijednosti 0, -1, 1.5, string, true i false.
- Odbiti korijenske Infinity i -Infinity te ugniježđene pozitivne/negativne beskonačnosti.
- Svaki slučaj mora završiti s stored_task_invalid.
- Trag čitanja mora sadržavati samo točnu staging request putanju; result grana ne smije biti pročitana.

## Sigurnosne granice
Test-only, fail-closed. Nema promjena produkcijskog koda, ActivationConsumera, Bridgea, lokalnog runtimea, schedulera, Chrome/UIA, fokusa, tipkanja, Entera, navigacije ni slanja poruka. thread_identity_verified=false, send_authorized=false, message_sent=false i read_only=true ostaju nepromijenjeni. Bez tajni, plaćenih servisa ili novih ovisnosti. Draft/nespojeno; naslagano na Spiral 229, ne na main. Exact-head Python 3.10–3.14 i Windows CI obvezni.
