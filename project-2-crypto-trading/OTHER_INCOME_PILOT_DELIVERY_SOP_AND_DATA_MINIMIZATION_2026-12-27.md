# Projekt 2 — operativni SOP za prvi Excel/CSV pilot
Datum: 2026-12-27
Grana: research/project2-evidence-and-other-income-2026-12-27
Status: interni postupak; nije odobren početak rada s klijentskim podacima.

## Svrha i granica
Ovaj SOP nadopunjuje postojeću pilot-ponudu, sintetički CSV/XLSX demo, prospect screen i porezno-pravne kontrolne točke. Ne ponavlja izradu demo datoteke i ne predstavlja dokaz potražnje. Cilj je spriječiti da prvi stvarni posao prijeđe dogovoreni opseg ili obradi nepotrebne/osjetljive podatke.

## 0. Uvjeti prije prihvaćanja posla — sve moraju biti ispunjene
- Postoji stvarni zahtjev kupca i jasno potvrđen problem; pohvala ili općenit interes nisu narudžba.
- Kupac je izričito zatražio ponudu za ograničen pilot i prihvatio pisani opseg, rok, kriterije prihvata i cijenu.
- Prije naplate provjereni su odgovarajući oblik obavljanja djelatnosti, porezi, doprinosi, PDV/fiskalizacija i izdavanje računa za konkretan slučaj. Ovaj SOP nije pravni ili porezni savjet.
- Dogovorena je zakonita osnova i uloga za obradu podataka, odgovarajuće povjerljivost i sigurnosne mjere te način brisanja/povrata. Ako se to ne može jasno utvrditi, posao se ne prihvaća.
- Ulaz se može svesti na agregirane ili anonimizirane operativne podatke. Ako zadatak zahtijeva osobne, gostujuće, financijske, računovodstvene, porezne, bankovne, platne, zdravstvene ili druge osjetljive podatke, odbiti ga u ovoj početnoj fazi.

## 1. Minimalni opseg
- Jedna CSV ili XLSX datoteka, jedan izvještajni period i unaprijed dogovorena shema.
- Jedna očišćena kopija, jedan jednostavan sažetak i dnevnik transformacija/iznimaka.
- Izvorna datoteka nikad se ne prepisuje.
- Nema integracija, pristupa računima, automatiziranog slanja, trajnog hostinga, knjigovodstva, poreznog obračuna ni pravnih/financijskih zaključaka.
- Svaka promjena opsega traži novu pisanu procjenu; ne proširivati posao prešutno.

## 2. Siguran primitak
Prije prijenosa:
1. Zatražiti samo opis stupaca, približan broj redaka i primjer sa sintetičkim podacima.
2. Navesti koje se vrste podataka ne prihvaćaju.
3. Dogovoriti siguran kanal i ograničiti pristup na osobe kojima je nužan.
4. Ne tražiti lozinke, API ključeve, pristupne tokene, pristup bankovnim/booking/računovodstvenim sustavima ili cijele korisničke baze.
5. Zabilježiti datum primitka, naziv datoteke, veličinu, dogovoreni opseg i kontrolni SHA-256; ne kopirati sadržaj u javni repozitorij ili razgovor.

Ako se u primitku neočekivano pojave zabranjene ili nepotrebne osobne/osjetljive stavke: zaustaviti obradu, ne otvarati više nego što je potrebno za prepoznavanje problema, sigurno obrisati kopiju prema dogovorenom postupku i obavijestiti naručitelja kroz dogovoreni kanal. Ne pokušavati samostalno anonimizirati podatke izvan dogovorenog opsega.

## 3. Obrada i sljedivost
- Raditi na kopiji u zasebnom radnom direktoriju s ograničenim pristupom.
- Evidentirati shemu, broj ulaznih redaka i primijenjene determinističke transformacije.
- Normalizirati samo unaprijed dogovorene formate.
- Moguće duplikate, praznine, neispravne datume i sumnjive iznose označiti; ne brisati ih i ne popunjavati nagađanjem.
- Sažetak uključuje samo zapise koji prolaze eksplicitna pravila validacije; uz svaki zbroj navesti broj uključenih redaka.
- Ne slati podatke u javne AI servise ili druge vanjske usluge bez izričitog dopuštenja i prethodno provjerene pravne/osnovne sigurnosne osnove.

## 4. Kontrola kvalitete prije isporuke
- Ponovno otvoriti izlaznu datoteku u neovisnom čitaču.
- Provjeriti da izvorna datoteka nije promijenjena.
- Provjeriti broj ulaznih, prihvaćenih, označenih i isključenih redaka; zbrojevi moraju biti ponovljivo izračunljivi.
- Provjeriti da tekst iz izvora nije interpretiran kao Excel formula.
- Provjeriti da iznosi s više od dvije decimale ili nevaljani iznosi nisu tiho zaokruženi.
- Ručno pregledati dnevnik promjena i sve iznimke.
- Neovisno ponoviti ključne zbrojeve iz očišćenih redaka.
- Ako kontrola ne prođe, ne isporučiti dok se uzrok ne razjasni; ne prikrivati neuspjeh.

## 5. Isporuka i prihvat
Isporučiti samo dogovorene datoteke i kratku bilješku:
- što je obrađeno i prema kojim pravilima;
- broj redaka i broj iznimaka;
- koje stavke zahtijevaju potvrdu naručitelja;
- što nije bilo uključeno;
- kontrolni hash izlaza i datum isporuke.

Naručitelj potvrđuje primitak i prihvat prema unaprijed dogovorenim kriterijima. Ne tvrditi da je izvorna poslovna evidencija računovodstveno ili porezno ispravna.

## 6. Brisanje, evidencija i incidenti
- Čuvati samo minimum evidencije potreban za ugovor, naplatu i dokaz isporuke; ne pohranjivati sadržaj datoteke dulje nego što je dogovoreno i zakonito potrebno.
- Po završetku potvrditi povrat ili brisanje radnih kopija prema dogovorenom roku; ne obećavati brisanje iz sigurnosnih kopija ako se to ne može kontrolirati.
- Ako se datoteka izgubi, pogrešno pošalje ili otkrije neovlašten pristup, zaustaviti rad, sačuvati minimalne činjenice o događaju i postupiti prema primjenjivim obvezama i dogovorenom planu; ne prikrivati incident.

## 7. Mjerenje ekonomike
Za svaki stvarno odobren pilot mjeriti odvojeno:
- vrijeme prodajnog razgovora i pripreme;
- vrijeme primitka, obrade, kontrole, dorade i podrške;
- platformsku/procesorsku naknadu i druge izravne troškove;
- naplaćeni iznos i stvarno primljeni iznos;
- efektivni neto prihod po ukupnom satu;
- broj iznimaka, reklamacija i ponovnih obrada.

Ne postavljati cijenu na temelju pretpostavke. Cijenu testirati tek nakon potvrđenog problema, razgovora s kupcem i izračuna stvarnog vremena/troškova. Ne računati interes, ponudu ili neplaćeni rad kao prihod.

## Kontrolna odluka
Ako bilo koja od kontrola u odjeljku 0 nije zadovoljena, ne prihvatiti podatke ni plaćanje. Prvi cilj nije što prije uzeti posao, nego dokazati da se usluga može isporučiti sigurno, zakonito, ponovljivo i s pozitivnom ekonomikom.
