# Projekt 2 — Binance Vision licenca i rizici arhiva
Datum provjere: 2026-12-28 (Europe/Zagreb)
Grana: `research/project2-evidence-and-other-income-2026-12-27`
Status: dokumentacijska kontrolna točka; bez preuzimanja tržišnih podataka, backtesta ili lokalnog izvršavanja.

## Zašto je ova provjera napravljena
Najnoviji službeni Binance Vision FAQ i Dataset Terms nose datum 21.12.2026. To je bitna nova informacija za PAPER istraživanje i za svaku buduću odluku o objavi, dijeljenju ili komercijalizaciji rezultata. Ovaj dokument ne zamjenjuje pravni savjet ni uvjete licence.

## 1. Uvjeti korištenja — obvezna granica projekta
Službeni dokumenti:
- FAQ (21.12.2026.): https://github.com/binance/binance-public-data/blob/master/FAQ.md
- Dataset Terms v1.1 (21.12.2026.): https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md
- CC BY-NC-SA 4.0: https://creativecommons.org/licenses/by-nc-sa/4.0/

Prema tekstu koji je pregledan 28.12.2026.:
- Preuzimanje arhiva je besplatno, ali besplatan pristup nije neograničena dozvola za korištenje, prikaz ili redistribuciju.
- Osnovni okvir je CC BY-NC-SA 4.0 uz dodatne Binance Vision Dataset Terms.
- Dopuštene nekomercijalne aktivnosti uključuju akademsko istraživanje, nemonetizirane obrazovne projekte, povijesni backtesting za isključivo osobno neprodukcijsko istraživanje i nekomercijalne open-source evaluacije podatkovne znanosti.
- Dodatna izričita dozvola pokriva osobno trgovanje na vlastitom računu, vlastitim sredstvima i za vlastitu korist. To ne dopušta upravljanje tuđim sredstvima, trgovanje za klijente, prihvaćanje tuđeg kapitala/naknada, prodaju signala, modela ili analitike, komercijalni softver/usluge za korisnike ili redistribuciju podataka/izvedenih feedova.
- PAPER/simulacija nije automatski dopuštena samo zato što nema stvarnih naloga. Prema FAQ-u, privatno osobno istraživanje i evaluacija razlikuju se od plaćenih simulatora, pretplatničkih backtesting usluga i platformi za evaluaciju koje naplaćuju sudionike ili nude novčane isplate.
- Podaci i rezultati izvedeni, izračunati ili ekstrahirani iz arhiva — uključujući indikatore, kalibrirane parametre, modele i izlaze — također su obuhvaćeni uvjetima. Ne pretpostavljati da agregiranje ili nemogućnost rekonstrukcije izvornog zapisa automatski uklanja licencna ograničenja.
- Komercijalna uporaba izvan izričite osobne trading dozvole zahtijeva zasebnu pisanu enterprise licencu. FAQ upozorava da i besplatna ili još neobjavljena značajka može biti komercijalna ako služi privlačenju kupaca, prodaji ili drugoj poslovnoj koristi.
- Cloud/AI pružatelj može obrađivati podatke samo u dopuštenom opsegu i kao procesor: bez zadržavanja nakon obrade, treniranja/poboljšavanja modela ili vlastite uporabe. Odgovornost za postupanje pružatelja ostaje na korisniku.
- Uvjeti se mogu mijenjati; prava na ranije preuzete kopije ovise o uvjetima koji su vrijedili pri preuzimanju. Za svaki budući dohvat sačuvati datum, URL, checksum i tada važeće uvjete.

### Operativna odluka za Projekt 2
1. Održavati isključivo privatno, osobno, neprodukcijsko PAPER istraživanje. Ne naplaćivati pristup, simulaciju, backtest, signale ili rezultate koji koriste Binance Vision podatke ili izvedenice.
2. Ne koristiti Binance Vision podatke/izvedenice u podprojektu „Ostali načini zarade”, u klijentskim pilotima, komercijalnim alatima, marketingu ili sadržaju namijenjenom stvaranju kupaca/prihoda.
3. Ne objavljivati sirove arhive, izvedene feedove, modele, težine ili rezultate trećim stranama na temelju osobne trading dozvole. Svaku namjeravanu javnu objavu agregata/grafova zasebno provjeriti prema CC BY-NC-SA i dodatnim uvjetima prije objave.
4. Vanjsku AI/računalnu obradu koristiti samo ako se mogu dokazati procesorski uvjeti iz licence (bez zadržavanja, treniranja i vlastite uporabe); ako se to ne može potvrditi, ne slati joj podatke ili izvedenice.
5. Ne pokušavati zaobići rate limit, IP/geografska ograničenja ili blokade; dohvat mora slijediti objavljene protokole.
6. Ako se kasnije pojavi komercijalna namjera ili rad za treće osobe, zaustaviti korištenje podataka/izvedenica u toj aktivnosti dok se ne utvrdi odgovarajuća pisana licenca.

Ova odluka ne mijenja PAPER-only režim i ne predstavlja odobrenje za stvarno trgovanje.

## 2. Integritet arhiva — dokumentirani rizici
Binanceov javni repozitorij navodi da dnevni podaci postaju dostupni sljedeći dan, da ZIP arhive imaju prateće .CHECKSUM datoteke te da se arhive mogu naknadno ažurirati. Checksum potvrđuje integritet preuzete datoteke u odnosu na objavljeni hash; sam po sebi ne dokazuje potpunost tržišnih događaja.

Pregledani javni zapisi:
- Binance Public Data issue #525: USD-M/COIN-M dnevni aggTrades i klines za 2026-10-28 vraćali su 404 za više simbola; susjedni datumi bili su dostupni, a raw trades i drugi skupovi za taj dan bili su objavljeni. Ne popunjavati taj dan izvedenim ili interpoliranim podacima bez zasebno dokazane metodologije i jasne oznake izvora. https://github.com/binance/binance-public-data/issues/525
- Binance Public Data issue #512: BTCUSDT USD-M bookDepth arhive za 2026-10-07 i 2026-10-09 prijavljene su kao djelomične unatoč podudaranju SHA-256 s objavljenim checksumom. To pokazuje da checksum ne dokazuje cjelodnevnu pokrivenost. https://github.com/binance/binance-public-data/issues/512
- Binance Public Data issue #291: prijavljene su nedostajuće aggTrades arhive za pojedine datume/simbole; zapis uključuje naknadno ispravljene stavke. https://github.com/binance/binance-public-data/issues/291

### Posljedica za ingest i analizu
- Za svaki točan objekt provjeriti ZIP i CHECKSUM zasebno; zabilježiti HTTP status, vrijeme dohvaćanja, URL i SHA-256.
- Nakon checksum provjere obvezno provjeriti CSV/ZIP strukturu, broj redaka, početne/završne ID-jeve i timestampove, monotoničnost, duplikate, rupe i očekivanu pokrivenost.
- Za L2 bookDepth posebno provjeriti stvarni vremenski raspon i broj uzoraka; checksum ne može otkriti semantički nepotpun dan.
- Držati aggTrades, raw trades, bookDepth, Spot i USD-M odvojeno; ne spajati ih kao da su istovjetni izvori.
- Svaku prazninu, 404 ili nedostupan objekt označiti kao UNKNOWN/MISSING za taj izvor i datum. Ne interpolirati i ne promicati u VERIFIED.
- Ne izvoditi OFI, microprice, queue position, maker-fill ili markout zaključke bez odgovarajućeg, sinkroniziranog i pokrivenog L2 izvora.

## 3. Status aktualnog dohvata u ovoj kontrolnoj točki
Pokušaj otvaranja točnih checksum URL-ova za BTCUSDT i SOLUSDT USD-M dnevni aggTrades za 2026-12-26 nije uspio kroz web retrieval sučelje (alat je vratio nedostupnost URL-a prije prikaza sadržaja). To je ograničenje web rute, ne dokaz da arhiva ne postoji.

Naknadni lokalni EVA Bridge checkpoint uspješno je pribavio oba službena ZIP-a i sidecar checksum datoteke. Task `66ca5b581a85be06637f7960cdae0bd4` potvrdio je podudaranje SHA-256, ZIP CRC, sedmerostupčani USD-M schema, kontinuirane agg_trade_id vrijednosti i cjelodnevne UTC timestampove. Zasebna dnevna Kline usporedba podudara se točno za base volume, quote volume, taker-buy base i taker-buy quote za oba simbola. Detalji: `BINANCE_UM_AGGTRADES_CHECKSUM_PROBE_2026-12-26.md`.

U ovoj kontrolnoj točki:
- web retrieval za točne URL-ove nije uspio;
- lokalni Bridge download i validacija jesu uspjeli;
- 2026-12-26 BTCUSDT/SOLUSDT zato imaju status STRUCTURE_PASS + VOLUME_RECONCILED, a ne NEPROVJERENI.

## 4. Sljedeći korak
Ne ponavljati 26 Dec download. Arhive BTCUSDT i SOLUSDT za 2026-12-20 sada su preuzete u izoliranu staging mapu; oba objavljena SHA-256 checksum-a prošla su, a validator `20261228035333000000000000000000` vratio je `STRUCTURE_PASS` za oba simbola. Dnevna Kline usporedba 20 Dec je dovršena: SOLUSDT se podudara, a BTCUSDT ostaje REVIEW_REQUIRED (Kline − aggTrades −0,214 BTC / −9.933,51620 USDT; taker-buy razlike nula). 21 Dec BTC je također REVIEW_REQUIRED (+0,194 BTC / +9.032,98220 USDT; taker-buy −0,020 BTC), dok SOLUSDT prolazi. BTC 22/23 ostaje REVIEW_REQUIRED; BTC 24–26 i SOL 20–26 podudaraju se. Zbroj dnevnih BTC razlika 20–23 jednak je nuli za sva četiri volumenska pokazatelja; uzrok nije dokazan. Read-only per-minute reconciler i devet testova uspješno su izvršeni na Windows hostu. BTC ima 201/237/302/220 minutnih odstupanja po danima 20–23 Dec, ali neto razlike postoje samo na UTC granicama 23:59/00:00 i međusobno se poništavaju. SOL kontrola ima 44/55/65/63 minutnih odstupanja, ali bez neto reziduala u bilo kojem kontinuiranom rasponu. Oba simbola pokazuju jednake i suprotne susjedne minute; to upućuje na razliku u vremenskom razvrstavanju, ali točan Binance timestamp rule još nije potvrđen. Sljedeće: pregledati sirove aggTrades retke oko najvećih parova minuta i provjeriti definicije vremena. Bez sedam potpuno provjerenih dana i razriješenih/izričito isključenih BTC razlika nema sedmodnevnog flow baselinea.

## 5. Granica dokaza
Ovaj dokument bilježi pregled javnih uvjeta i prijavljenih problema s arhivama. Ne potvrđuje lokalno preuzimanje, checksum, potpunost podataka, strategijski rezultat, profitabilnost, pravnu podobnost pojedinog slučaja ili aktualno stanje lokalnog EVA sustava.


## USD-M aggTrades schema and coverage caveat

The current official [USD-M Futures market-data API reference](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data) says `/fapi/v1/aggTrades` aggregates same-price/same-taking-side market fills within 100 ms. It also says RPI orders are aggregated without a distinguishing tag and insurance-fund/ADL trades are not returned. The current REST response includes `nq` (normal quantity excluding RPI), while the seven-column daily archive schema validated in this sample does not contain `nq`. Therefore the archive is not a fully tagged raw trade tape; avoid assuming complete trade-type coverage or using it to infer all market-flow categories. Kline documentation identifies bars by open time but does not state whether its trade-type inclusion exactly matches aggTrades.
