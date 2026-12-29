# Projekt 4 — Spiralni ciklus 73: zatvaranje descriptor-a kada fdopen ne uspije

Datum: 2026-12-29 (Europe/Zagreb)
Polazna točka: PR #144 / ciklus 72, test cleanup-a nakon `os.fsync` pogreške.

## 1. Neovisni nalaz

Pregled `Relay.import_gpt_responses` otkrio je rubni resursni slučaj: `tempfile.mkstemp` vraća otvoreni file descriptor, a izraz `os.fdopen(fd, ...)` nalazi se unutar cleanup bloka. Ako sam `os.fdopen` baci prije nego što vrati file object/context manager, descriptor potencijalno ostaje otvoren iako se pokušava ukloniti privremena datoteka.

## 2. Potvrda i korekcija

- Prvi valjan regresijski CI test na headu `74ff4ac329838d1e0e9ad1cf42ed374eacaaaae5` potvrdio je da descriptor ostaje otvoren kada `os.fdopen` baci `OSError` (workflow run `52422175451`, Python 3.12).
- Produkcijski kod sada eksplicitno zatvara sirovi descriptor ako `os.fdopen` ne uspije vratiti file object; pogreška se zatim ponovno podiže, a postojeći `finally` uklanja temp datoteku.
- Test bilježi descriptor i putanju stvarne privremene datoteke te provjerava zatvaranje, uklanjanje i izostanak finalnog inbox targeta.
- Korekcija je ograničena na ovaj resource-cleanup rubni slučaj.
- Ažuriran je i SHA-1 Git blob pin za `eva_local_bridge.py` u staging installeru; CI je otkrio da postojeći integritetni test namjerno odbija nepodudarni pin.

## 3. Granice

- Produkcijska korekcija je ograničena na zatvaranje descriptor-a kada `os.fdopen` ne uspije; normalni uspješni tok nije promijenjen.
- Regresijski test potvrđuje da descriptor i temp datoteka ne ostaju otvoreni/zaostali.
- Bez promjena na `main`, bez mergea, stabilnog runtimea, instalera ili aktivacije.
- Sintetički filesystem i mock Git; ne dokazuje Lenovo runtime.

## 4. Verifikacija

Hosted CI na novom exact PR headu nakon korekcije i osvježavanja staging pina je u tijeku. Lokalni Lenovo runtime nije testiran.
