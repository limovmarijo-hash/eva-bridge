# Projekt 4 — Spiralni sustav napretka Eve, ciklus 13

Datum: 2026-12-28 (Europe/Zagreb)  
Grana: `research/project4-thread-state-parent-path-guard-2026-12-28`  
Nadovezuje se na Draft PR #46 / ciklus 12.  
Opseg: izolirano odbijanje simboličkih poveznica i junction roditeljskih direktorija spremišta.

## 1. Nalaz

Pregled ciklusa 12 pokazao je da je spremište provjeravalo samo završnu datoteku pomoću `Path.is_symlink()`. Ako je roditeljski direktorij bio simbolička poveznica, zapis i čitanje mogli su se preusmjeriti izvan očekivane lokacije. To je konkretna rupa u putanji, ne dokaz kompromitacije.

## 2. Izmjena

Dodana je pomoćna provjera svih postojećih komponenti roditeljske putanje prije i nakon stvaranja direktorija. Na Python verzijama koje je podržavaju provjerava i junction direktorije. Završna komponenta i dalje se provjerava zasebno.

Provjera se ponavlja neposredno prije čitanja kako bi se smanjio prostor za zamjenu putanje. Ovo je obrambeni preflight, a ne race-free sandbox: za pouzdanu uporabu i dalje su potrebni privatni ACL-i roditeljske mape i serijalizacija pisaca.

## 3. Regresije

Dodana su dva testa:
- zapis odbija symlink roditeljski direktorij i ne stvara datoteku na odredištu;
- čitanje odbija symlink roditeljski direktorij.

Testovi preskaču samo ako host ne dopušta stvaranje direktorijskih symlinkova. Postojeći testovi monotonosti, hash-a, svježine i receipt validacije ostaju nepromijenjeni.

## 4. Granice

- Samostalna grana i Draft PR; nema spajanja u `main`.
- Nema instalacije na Lenovo računalo niti promjene stabilne desetominutne aktivacije, Task Schedulera, Bridgea, Consumera, Chromea, SQLite baze ili Ollama modela.
- Nije dokazana Windows ACL/reparse-point politika niti race-free zaštita od istodobne zamjene direktorija.
- Nema integracije receipt producera; izdavatelj receipt-a i dalje nije kriptografski autentificiran.
- Ciklus 13 ne mijenja zaključak da se spremište ne smije koristiti u stabilnom toku dok izvor thread ID-a i staging provjera ne budu neovisno dokazani.

## 5. Sljedeća odluka

Nakon CI provjere, sljedeći stvarni dokazni korak ostaje staging producer koji veže thread ID iz foreground Chrome UI Automation izvora na točan aktivacijski događaj. Taj korak zahtijeva lokalni Lenovo runtime; ne smije se simulirati niti zaključiti iz GitHub CI-ja.

## 6. CI rezultat

GitHub Actions run `52237752369` na točnom headu `73f9de4a7c68a23ba1bd0a8463cf450cdae5122d` završio je uspješno:
- Python 3.10, 3.11, 3.12, 3.13 i 3.14: unit-test i CLI syntax koraci PASS;
- PowerShell 7 i Windows PowerShell 5.1 parseri: PASS.

Ovaj CI rezultat potvrđuje testove na GitHub runnerima. Ne potvrđuje Windows Lenovo junction/reparse ponašanje, ACL ili stvarni staging runtime.
