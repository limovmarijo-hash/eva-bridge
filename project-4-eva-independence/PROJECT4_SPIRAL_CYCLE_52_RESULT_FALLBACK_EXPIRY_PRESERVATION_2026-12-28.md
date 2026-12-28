# Projekt 4 — Spiralni sustav napretka Eve, ciklus 52

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 51 / PR #114, head `c77851c7e1908a59326f52fb33dfbf6dcd34f75e`
Radna grana: `research/project4-result-fallback-expiry-preservation-cycle52-2026-12-28`

## 1. Neovisni nalaz

Neovisni pregled ciklusa 51 otkrio je vremensku asimetriju u fallbacku za prevelik rezultat. Bridge je zamjenjivao preveliki uspješan rezultat terminalnom pogreškom, ali je pritom postavljao novi `completed_at=utc_now()`. Relay odbija pogrešku `result_too_large` ako je vrijeme dovršetka nakon isteka izvornog taska. Ako je posao dovršen prije isteka, a fallback serijaliziran/objavljen nakon isteka, valjan terminalni fallback mogao bi biti odbijen.

To je protokolni rubni slučaj; nije dokaz da se dogodio u lokalnom radu.

## 2. Izolirana korekcija

- Sačuvati valjani izvorni `completed_at` iz rezultata koji se zamjenjuje.
- Ako izvorno vrijeme nije valjan UTC timestamp, koristiti trenutačno vrijeme kao fail-closed fallback; relay i dalje primjenjuje vlastitu provjeru vremenskog raspona.
- Dodati integracijski test: task istječe nakon dovršetka rada, ali prije objave fallbacka; stvarni Bridge producer zapisuje fallback, a staging relay mora ga prihvatiti kao terminalni `error/result_too_large`.
- Postojeći ciklus 51 test ostaje netaknut.

## 3. Granice

- Draft grana naslagana na PR #114; bez promjena na `main` i bez mergea.
- Promjena je ograničena na Bridge fallback timestamp i integracijski test.
- Bez lokalne instalacije, ActivationConsumer integracije, promjene stabilnog runtimea ili desetominutne aktivacije.
- Bez tajni, plaćenih servisa ili financijskih aktivnosti.

## 4. Verifikacija

- CI mora proći na točnom završnom headu ove grane.
- Integracijski test koristi stvarni `LocalBridgeRelay.publish_result`, staging relay validator i privremeni filesystem.
- Hosted CI ne dokazuje Lenovo round-trip ili stvarnu ChatGPT aktivaciju.


## 5. CI nalaz i korekcija staging installera

Prvi CI pokušaj na PR #115 izvršio je 319 testova na Pythonu 3.12: 318 su prošla, a jedini pad bio je očekivana provjera integriteta instalacijskog pina. Nova Bridge datoteka promijenila je Git blob SHA, ali staging installer još je pin-ao prethodni blob. Windows job prošao je sve provjere, uključujući Windows PowerShell 5.1.

Korigiran je samo immutable installer pin: izvorni commit `a5b192f8c86d0c55bf7c5eba5f265275d8bf134f`, Bridge blob `f8149218b5df4d4622f40defcdfa8f4f2f921103`. Blob `bridge_capabilities.py` na tom istom commit-u nepromijenjen je i potvrđeno odgovara postojećem pinu. Potrebna je nova CI provjera na ažuriranom headu; raniji neuspjeh se ne prikazuje kao prolaz.

## 6. Završna CI verifikacija nakon ispravka pina

- Točan PR head: `b7e21ff8f657869f8c06059fa7b5139f344ad360`.
- GitHub Actions run `52390351490`: **SUCCESS, 6/6 jobs**.
- Python 3.10, 3.11, 3.12, 3.13 i 3.14: cijeli Project 4 unit-test discovery i CLI syntax checks prošli.
- Windows: fokusirani Project 4 testovi, PowerShell 7 i Windows PowerShell 5.1 sintaktičke provjere prošli.
- Prvi run `52390177959` nije uspješan rezultat; njegov jedini stvarni testni pad bio je zastarjeli installer blob pin, koji je ispravljen prije ovog drugog runa.
- Hosted CI potvrđuje samo kod i testove na runnerima; ne dokazuje Lenovo staging round-trip ili stvarnu ChatGPT aktivaciju.

**Status ciklusa 52:** korekcija, regresija i staging installer pin prošli su exact-head CI. PR ostaje Draft i nije spojen.

## 7. Sljedeći korak

Provjeriti točan CI head i, ako prođe, zadržati Draft. Daljnji ciklus pokrenuti samo na temelju nove konkretne protokolne razlike.
