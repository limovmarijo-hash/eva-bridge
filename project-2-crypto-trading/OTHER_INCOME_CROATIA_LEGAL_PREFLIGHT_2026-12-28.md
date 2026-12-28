# Projekt 2 — pravni i operativni preduvjeti za pilot dodatnog prihoda (Hrvatska)

Datum provjere: 2026-12-28 (Europe/Zagreb)
Opseg: Excel/CSV čišćenje i jednostavan poslovni pregled.
Status: istraživačka kontrolna lista; nije pravno, porezno ni računovodstveno mišljenje. Nema registracije, naplate ni kontakta s klijentima.

## Sažetak odluke

Pilot se može nastaviti samo kao sintetička demonstracija i istraživanje potražnje. Prije prihvaćanja plaćenog posla potrebno je utvrditi odgovarajući pravni oblik i registriranu djelatnost, porezni status, izdavanje računa i primjenjiva pravila Fiskalizacije 2.0. Posebno je važno da se obveze eRačuna za porezne obveznike izvan sustava PDV-a proširuju od 1. siječnja 2027.

## 1. Registracija i dopuštena djelatnost

Portal Obrtnog registra definira obrt kao samostalno i trajno obavljanje dopuštene gospodarske djelatnosti radi dohotka ili dobiti, uključujući pružanje usluga na tržištu. Razlikuje slobodne, vezane i povlaštene obrte. Ta opća definicija ne određuje automatski točnu NKD/KPD šifru za ovaj pilot.

Prije ponude ili prihvaćanja plaćenog posla treba:
- potvrditi je li predviđena aktivnost povremena ili predstavlja samostalno i trajno pružanje usluga na tržištu;
- potvrditi odgovarajući oblik registracije i točnu djelatnost/NKD oznaku s nadležnim uredom ili stručnom osobom;
- provjeriti porezni status i obveze doprinosa prema stvarnoj situaciji;
- ne predstavljati uslugu kao knjigovodstvo, porezno savjetovanje, reviziju ili pravno savjetovanje.

Službeni izvor: https://portor.gov.hr/index.php/o-obrtu/

## 2. Računi i Fiskalizacija 2.0 — važna promjena 1. 1. 2027.

START FAQ navodi da porezni obveznik za svaku prodaju ili obavljenu uslugu izdaje račun, osim ako je primjenjivom zakonskom iznimkom drukčije određeno. Isti izvor navodi upis u Registar poreznih obveznika i vođenje propisanih evidencija za obrtnike.

Službena Porezna uprava navodi za tuzemne B2B transakcije:
- od 1. 1. 2026. obveznici u sustavu PDV-a moraju izdavati, zaprimati i fiskalizirati eRačune;
- tijekom 2026. porezni obveznici izvan sustava PDV-a imaju obvezu zaprimanja i fiskalizacije zaprimanja eRačuna;
- od 1. 1. 2027. obveza izdavanja i fiskalizacije izlaznih eRačuna širi se i na porezne obveznike izvan sustava PDV-a;
- za male porezne obveznike izvan sustava PDV-a Porezna uprava navodi besplatnu aplikaciju MIKROeRAČUN;
- obveznici izdavanja eRačuna moraju stavke robe/usluga povezati s odgovarajućom šesteroznamenkastom oznakom KPD 2025.

Ova promjena je neposredno relevantna jer se pilot razmatra 28. 12. 2026. Ne pretpostavljati da je običan PDF račun ili e-mail dovoljan za domaći B2B eRačun. Prije prve fakture provjeriti aktualne upute Porezne uprave, primjenjivu iznimku, KPD oznaku i način razmjene.

### Ažuriranje provjereno 28. 12. 2026.

Službene objave Porezne uprave nakon izrade početne kontrolne liste preciziraju dvije važne praktične činjenice:
- Nadogradnja MIKROeRAČUN-a za besplatno izdavanje i fiskalizaciju eRačuna puštena je u produkciju 21. 10. 2026.; zato se više ne smije opisivati kao funkcionalnost koja tek treba biti dovršena.
- Od 1. 1. 2027. primjenjuju se izmjene KPD 2025 objavljene u Narodnim novinama br. 119/26. Porezna uprava je 22. 12. 2026. objavila i novu verziju validatora eRačuna s novim šifarnikom KPD koji stupa na snagu 1. 1. 2027.
- Za pristup MIKROeRAČUN-u od 1. 1. 2027. potrebna je vjerodajnica najmanje značajne razine sigurnosti.

Operativna posljedica: prije prve eventualne fakture nakon 1. 1. 2027. treba provjeriti točnu šesteroznamenkastu KPD oznaku u ažuriranom KLASUS-u/važećem šifarniku, koristiti aktualni validator i potvrditi pristupnu vjerodajnicu. Ne zaključivati KPD šifru samo iz opisa usluge ili NKD djelatnosti. MIKROeRAČUN je opcija koju treba provjeriti prema stvarnom poreznom statusu i korisničkoj dostupnosti, a ne dokaz da je pružatelj usluge registriran ili da ispunjava sve ostale obveze.

Dodatni službeni izvori:
- Porezna uprava — novosti; objave o izmjenama KPD-a (29. 10. 2026.), besplatnom izdavanju kroz MIKROeRAČUN (21. 10. 2026.) i vjerodajnici za pristup (13. 11. 2026.): https://porezna.gov.hr/fiskalizacija/bezgotovinski-racuni/bezgotovinski-racuni-novosti/1
- Porezna uprava — validator eRačuna, nova verzija od 22. 12. 2026.: https://porezna.gov.hr/fiskalizacija/bezgotovinski-racuni/bezgotovinski-racuni-novosti/o/validator-sijecanj

Službeni izvori:
- START FAQ: https://start.gov.hr/st/cesta-pitanja.html
- Porezna uprava — eRačun i faze obveze: https://porezna.gov.hr/fiskalizacija/bezgotovinski-racuni/eracun
- Porezna uprava — Fiskalizacija 2.0: https://porezna.gov.hr/fiskalizacija/bezgotovinski-racuni/fiskalizacija-bezgotovinskih-racuna
- Porezna uprava — vodič: https://porezna.gov.hr/fiskalizacija/bezgotovinski-racuni/bezgotovinski-racuni-novosti/o/vodic-kroz-fiskalizacijudvanula

## 3. Osobni podaci i povjerljivost

Ako klijentske datoteke sadrže osobne podatke, prije obrade mora se utvrditi uloga za konkretnu aktivnost:
- voditelj obrade određuje svrhu i ključna sredstva obrade;
- izvršitelj obrađuje osobne podatke u ime voditelja i prema njegovim dokumentiranim uputama;
- ako je pilot u ulozi izvršitelja, obrada mora biti uređena odgovarajućim ugovorom ili drugim obvezujućim pravnim aktom iz članka 28. GDPR-a;
- za svaku obradu mora postojati odgovarajuća pravna osnova; ugovor o izvršitelju sam po sebi nije pravna osnova za obradu.

Za početni pilot zadržati zabranu stvarnih osobnih, osjetljivih, financijskih, zdravstvenih, platnih, bankovnih, payroll i drugih visokorizičnih podataka. Ne slati klijentske datoteke vanjskim AI servisima bez izričitog odobrenja, odgovarajuće pravne osnove i provjerenih ugovornih/sigurnosnih uvjeta. Izvorne datoteke ne mijenjati; unaprijed dogovoriti ograničenje pristupa, rok čuvanja, povrat i sigurno brisanje.

Službeni izvori AZOP-a:
- Uloge voditelja i izvršitelja, uključujući ugovor iz članka 28.: https://azop.hr/ugovor-izmedu-voditelja-obrade-i-izvrsitelja-obrade/
- Pravne osnove obrade: https://azop.hr/pravni-temelji-za-obradu-osobnih-podataka-clanak6-gdpr/

## 4. Minimalni uvjeti prije prvog plaćenog pilota

- [ ] Potvrđen pravni oblik i registrirana djelatnost koja pokriva stvarno pruženu uslugu.
- [ ] Potvrđen porezni status, doprinosi, evidencije i obveza izdavanja računa.
- [ ] Provjerene obveze Fiskalizacije 2.0/eRačuna koje vrijede na datum transakcije; za 2027. uključiti obvezu izdavanja eRačuna ako se primjenjuje.
- [ ] Potvrđena KPD 2025 oznaka za stavku usluge na eRačunu, ako je obvezna.
- [ ] Utvrđene GDPR uloge, pravna osnova, ugovor iz članka 28. ako je potreban, sigurnost, rok čuvanja i brisanje.
- [ ] Definiran opseg i izričito isključeni knjigovodstveni/porezni/pravni poslovi.
- [ ] Proveden Excel/LibreOffice open-save-reopen test na sintetičkim datotekama za CSV/XLSX zaštitu.
- [ ] Nema tvrdnji o prihodima, klijentima, rezultatima ili tržišnoj potražnji bez stvarnog dokaza.

## 5. Trenutačna odluka

Nema osnove za prihvaćanje naplate ili stvarnih klijentskih podataka u ovoj fazi. Nastaviti samo sa sintetičkom demonstracijom, tehničkim regresijama i istraživanjem potražnje. Ovaj dokument ne potvrđuje da je korisnik registriran, da ispunjava porezne uvjete ili da je pilot spreman za komercijalni rad.
