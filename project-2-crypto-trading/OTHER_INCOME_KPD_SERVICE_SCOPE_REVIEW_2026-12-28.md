# Projekt 2 — klasifikacija konkretnog CSV/XLSX pilota: opseg usluge i otvoreno pitanje

Datum: 2026-12-28 (Europe/Zagreb)  
Polazna točka: `research/project2-kpd-2027-official-crosscheck-2026-12-28`  
Nova izolirana grana: `research/project2-kpd-service-scope-2026-12-28`  
Status: dokumentacijsko istraživanje; nije pravno, porezno ni službeno klasifikacijsko mišljenje.

## 1. Zašto je potrebna preciznija provjera

U prethodnoj bilješci KPD 63.10.11 — „Usluge obrade podataka” označen je kao preliminarni kandidat. Ova provjera razdvaja dvije različite klasifikacije:

- **NKD 2025 63.10.0** opisuje gospodarsku djelatnost pružatelja.
- **KPD 2025 63.10.11** klasificira konkretan proizvod/uslugu koji bi se iskazivao na stavci eRačuna.

Ne smije se zaključiti da NKD šifra automatski određuje KPD stavku računa. Porezna uprava zahtijeva odgovarajuću šesteroznamenkastu KPD oznaku za stavku robe/usluge, a za pomoć pri primjeni upućuje na DZS.

## 2. Usporedba stvarnog prototipa sa službenim opisima

### Stvarni opseg postojećeg sintetičkog prototipa

Trenutačni CSV/XLSX pilot tehnički demonstrira:
- provjeru strukture CSV tablice i očekivanih zaglavlja;
- normalizaciju podržanih datuma i decimalnih iznosa;
- označavanje neispravnih, praznih i dupliciranih zapisa bez tihog popravljanja izvora;
- neutralizaciju formula-rizičnog teksta u izlazima namijenjenima otvaranju u tabličnom programu;
- izradu izvještaja o kvaliteti, broju redaka, zbrojevima i pronađenim problemima;
- očuvanje izvornog ulaza i evidentiranje njegova SHA-256 sažetka.

Ovo je opis tehničkog prototipa, ne odobrena komercijalna ponuda. Prototip je i dalje samo za sintetičke podatke.

### Službeni opis NKD 2025 63.10.0

Službeni opis razreda 63.10 obuhvaća, među ostalim:
- cjelovitu obradu podataka koje dostavljaju korisnici;
- izradu specijaliziranih izvještaja iz podataka koje dostavljaju korisnici;
- unos podataka;
- digitalizaciju datoteka radi daljnje obrade.

To je sadržajno blisko nekim funkcijama prototipa, ali opis NKD djelatnosti nije sam po sebi dokaz da je pojedina stavka usluge KPD 63.10.11.

Službeni opis sadrži i važno klasifikacijsko upozorenje: ako računalo služi samo kao alat za obavljanje neke druge vrste usluge, djelatnost se razvrstava prema prirodi stvarno pružene usluge. Zato konačan opis mora jasno odvojiti tehničku obradu tabličnih podataka od knjigovodstva, poreznog savjetovanja, revizije, poslovnog savjetovanja ili odlučivanja o financijskoj ispravnosti podataka.

### Službeni naziv KPD 63.10.11

Odluka KPD 2025 navodi naziv „Usluge obrade podataka”. U objavljenoj tablici izmjena koje stupaju na snagu 1. 1. 2027. šifra 63.10.11 nije navedena među promijenjenim ili brisanim stavkama. To potvrđuje naziv u objavljenoj klasifikaciji, ali ne i primjenjivost na ovaj konkretni paket usluga.

## 3. Radna klasifikacijska procjena

| Pitanje | Nalaz |
|---|---|
| Je li prototip tehnička obrada podataka? | Da, prema opisanom ograničenom opsegu demonstracije. |
| Je li NKD 63.10.0 sadržajno relevantan kandidat za djelatnost? | Da, postoji značajno preklapanje sa službenim opisom obrade podataka i specijaliziranih izvještaja. |
| Je li KPD 63.10.11 potvrđen za konkretnu stavku računa? | Ne. Ostaje preliminarni kandidat. |
| Je li klasifikacija za 2027. provjerena? | Objavljena izmjena NN 119/2026 ne navodi 63.10.11 kao promijenjenu ili obrisanu stavku; prije stvarne primjene treba ponovno provjeriti važeći KLASUS. |
| Smije li se početi naplaćivati ili obrađivati stvarne klijentske podatke? | Ne na temelju ove provjere. Ostaju otvoreni pravni, porezni, GDPR, ugovorni i tehnički prihvatni uvjeti. |

## 4. Precizan upit za DZS — pripremljen, nije poslan

Predmet: Molba za klasifikacijsko mišljenje o tehničkoj obradi CSV/XLSX podataka — KPD 2025

Poštovani,

molimo uputu za razvrstavanje sljedeće usluge prema KPD-u 2025, uključujući primjenu izmjena koje stupaju na snagu 1. siječnja 2027.

Predmet usluge bio bi ograničen na tehničku obradu tabličnih datoteka koje dostavlja naručitelj: provjeru strukture i formata, normalizaciju datuma i brojčanih zapisa, označavanje dupliciranih ili neispravnih redaka bez samovoljnog mijenjanja izvornika te izradu tehničkog izvještaja o kvaliteti i sažetih agregata iz dostavljenih podataka.

Usluga ne bi uključivala knjigovodstvo, obračun poreza, reviziju, porezno ili poslovno savjetovanje, potvrđivanje istinitosti podataka niti donošenje poslovnih odluka za naručitelja.

Je li za ovako opisanu isporuku odgovarajuća KPD oznaka 63.10.11 — „Usluge obrade podataka”, ili se prema sadržaju isporuke primjenjuje druga potkategorija? Molimo i uputu na relevantna objašnjenja ili isključenja klasifikacije.

Hvala i srdačan pozdrav.

Upit nije poslan; služi kao pripremljen nacrt za buduće službeno razjašnjenje. Relevantni službeni kontakti navedeni su na stranicama Porezne uprave i DZS-a: KPD@dzs.hr i klasifikacija@dzs.hr.

## 5. Izvori

1. DZS / Narodne novine — Odluka o KPD 2025, NN 151/2024: https://narodne-novine.nn.hr/clanci/sluzbeni/full/2024_12_151_2491.html
2. DZS / Narodne novine — izmjene KPD 2025, NN 119/2026: https://narodne-novine.nn.hr/clanci/sluzbeni/2026_10_119_1423.html
3. DZS — KLASUS, KPD 2025 s početkom primjene 1. 1. 2027.: https://web.dzs.hr/app/klasus/ClassificationVersionFrm.aspx?id=19680808
4. Porezna uprava — eRačun, KPD oznake i kontakt za pomoć: https://porezna.gov.hr/fiskalizacija/bezgotovinski-racuni/eracun
5. DZS / Eurostat — NKD/NACE 2025, opis razreda 63.10 i njegovih uključivanja/isključenja: https://web.dzs.hr/App/NKD_Browser/assets/docs/NKD_2025_Statisti%C4%8Dka_klasifikacija_%28publikacija%29.pdf#page=341
6. Eurostat — CPA guidance i objašnjenje da se za razvrstavanje proizvoda koriste uključivanja i isključenja: https://ec.europa.eu/eurostat/web/cpa/guidance

## 6. Sljedeća odluka

Do službenog odgovora DZS-a zadržati 63.10.11 samo kao istraživačku hipotezu. Ne stavljati je na račun, ne predstavljati je kao potvrđenu i ne pokretati komercijalnu obradu. Nastaviti samo sintetičke testove, uz zasebnu provjeru Excel/LibreOffice open-save-reopen kompatibilnosti i svih pravnih/GDPR preduvjeta.

Ova dokumentacija ne mijenja PAPER-only pravila trgovanja i ne uvodi plaćene usluge, stvarne transakcije ili pristup klijentskim podacima.
