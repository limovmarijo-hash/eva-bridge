# Projekt 4 — Slobodna Eva (privremeni istraživački prostor)

**Status:** istraživanje i arhitekturna priprema; nije produkcijski sustav.

Ovaj direktorij je privremeno smješten u repozitoriju `eva-bridge` na zasebnoj grani `project4/slobodna-eva-research`, isključivo zato što je zasebni repozitorij Slobodna Eva još potrebno otvoriti. Ne mijenja se `main` niti postojeće automatizacijske skripte.

## Cilj
Izgraditi novu, model-agnostičnu AI aplikaciju/runtime sa vlastitim identitetom, memorijom, zadacima, raspoređivačem, oporavkom nakon prekida i sigurnim alatima. Projekt 4 je odvojen od prva tri projekta; kasnije treba naslijediti i nastaviti njihove zadatke.

## Važno
- Ne kopirati tuđe repozitorije ili težine modela u ovaj repozitorij.
- Instalirati službene pakete/releaseove nakon provjere licence, verzije, checksumova i sigurnosnih objava.
- Ne spremati API ključeve, privatne SSH ključeve, tokene, lozinke, osobne podatke ili privatne arhive u Git.
- Ne mijenjati postojeće EVA automatizacijske datoteke.
- Ovaj repozitorij je trenutno javan: sve što se ovdje commit-a može biti javno.
- Ne tvrditi da je sustav autonoman dok testovi oporavka i samostalnog izvršavanja ne prođu.

## Sadržaj
- `ARCHITECTURE.md` — početna modularna arhitektura.
- `COMPONENTS.md` — kandidati, službeni izvori, licence i odluke.
- `MODEL_STRATEGY.md` — strategija izbora modela i ograničenja besplatnog ARM servera.
- `SECURITY_AND_TESTS.md` — sigurnosne granice i kriteriji dokazivanja autonomije.
- `NEXT_STEPS.md` — plan instalacije i rada nakon dostupnosti servera.

## Trenutni status činjenica
- GitHub grana je kreirana od postojeće `main` revizije; `main` nije mijenjan.
- Dokumentacija u ovoj grani je istraživačka, nije izvršena na stvarnom serveru.
- Nisu preuzeti ni instalirani modeli.
- Konačni izbor stacka čeka benchmark na stvarnoj instanci.
