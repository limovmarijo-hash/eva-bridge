# Projekt 4 — Spiralni sustav napretka Eve, ciklus 54

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 53 / PR #116, head `b8a8118b57690fb7f99310b1844ba11fe13ac9c9`
Radna grana: `research/project4-deterministic-expiry-regression-cycle54-2026-12-28`

## 1. Neovisni nalaz

Neovisni pregled ciklusa 53 pronašao je vremensku osjetljivost u regresijskom testu nevaljanog `completed_at` nakon isteka zadatka. Test je koristio rok od jedne sekunde, dok `StagingBridgeTaskRelay.submit` validira rok prema stvarnom satu. Sporiji CI runner mogao bi isteći prije predaje zadatka i učiniti test nedeterminističkim.

## 2. Izolirana korekcija

- Povećati rok zadatka na pet minuta kako bi predaja ostala valjana prema stvarnom satu.
- Zadržati deterministički sat staging relaya na šest minuta nakon stvaranja zadatka.
- Fiksirati Bridge fallback sat na istih šest minuta, tako da rezultat sigurno nastaje nakon isteka bez čekanja ili spavanja.
- Zadržati provjeru da fallback ne backdatea nevaljani timestamp i da relay odbija rezultat kao `result_timestamp_out_of_range`.

## 3. Granice

- Draft grana naslagana na PR #116; nema promjena na `main` i nema mergea.
- Samo regresijski test i dokumentacija; bez runtime koda, instalacijskog pina ili lokalne instalacije.
- Bez ActivationConsumera, stabilnog Bridgea ili desetominutne aktivacije.
- Bez tajni, plaćenih servisa ili financijskih aktivnosti.

## 4. Verifikacija

CI mora proći na točnom završnom headu. Ova promjena uklanja utrku s jednosekundnim stvarnim rokom, a zadržava simulaciju isteka putem kontroliranih satova.

Hosted CI ne dokazuje Lenovo round-trip ili stvarnu ChatGPT aktivaciju.

**Status:** Draft; čeka exact-head CI.
