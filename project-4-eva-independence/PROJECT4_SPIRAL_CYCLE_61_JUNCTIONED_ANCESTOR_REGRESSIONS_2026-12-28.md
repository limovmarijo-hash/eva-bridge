# Projekt 4 — Spiralni sustav napretka Eve, ciklus 61

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 60 / PR #126
Radna grana: `research/project4-junctioned-ancestor-regressions-cycle61-2026-12-28`

## 1. Neovisni nalaz

Ciklus 60 dodao je zajednički preflight koji pregledava sve postojeće komponente konfigurirane putanje te odbija symlink/junction predake prije rada s inbox/outbox sadržajem. Njegove nove regresije izravno su pokrivale symlink predak za obje putanje, dok su postojeće junction regresije pokrivale završne direktorije. Nedostajala je izravna provjera junctiona na roditeljskoj komponenti.

## 2. Izolirana korekcija

Dodane su dvije testne regresije:
- handoff outbox odbija junctionirani roditeljski direktorij prije poziva publishera;
- GPT response inbox odbija junctionirani roditeljski direktorij prije stvaranja receipt datoteke.

Testovi simuliraju junction semantiku preko `Path.is_junction` na točnoj roditeljskoj komponenti. Ne stvaraju stvarni junction i ne ovise o administratorskim pravima; time provjeravaju da helper ne provjerava samo završnu komponentu.

## 3. Granice

- Samo testovi i ciklusna evidencija; nema promjena produkcijskog Bridge koda.
- Naslagano na PR #126; bez promjene ili mergea u `main`.
- Nema lokalne instalacije, ActivationConsumera, stabilnog Bridgea ni desetominutne aktivacije.
- Nema tajni, plaćenih servisa, novih ovisnosti ili financijskih aktivnosti.
- Hosted CI ne dokazuje Lenovo runtime niti race-free filesystem sandbox.

## 4. Verifikacija

- Polazni ciklus 60 head: `96d01ae7e48225d4ef8266de4d3471a914c0267e`.
- Test commit: `69a0885bc762b47add62ec0c213ddc7cd45455e7`.
- Dvije nove regresije dodane su u `project-4-eva-independence/tests/test_local_bridge.py`.
- Exact-head code/test head: `96479aab2f2652e6e518606a8014149a38310b57`.
- GitHub Actions run `52403337902`: **SUCCESS, 6/6 poslova**.
- Python 3.10–3.14 unit-test i compile poslovi prošli.
- Windows `test_local_bridge.py`: **66/66 testova OK**; PowerShell 7 i Windows PowerShell 5.1 sintaktičke provjere prošle.
- Novi junction-ancestor testovi izvršeni su u Windows jobu; nisu preskočeni.
- Hosted CI potvrđuje testne ugovore, ne Lenovo runtime niti race-free filesystem sandbox.

**Status:** Draft; exact-head code/test CI uspješan; nema mergea.
