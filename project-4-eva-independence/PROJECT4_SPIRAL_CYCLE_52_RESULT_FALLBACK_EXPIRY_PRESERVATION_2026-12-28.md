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

## 5. Sljedeći korak

Provjeriti točan CI head i, ako prođe, zadržati Draft. Daljnji ciklus pokrenuti samo na temelju nove konkretne protokolne razlike.
