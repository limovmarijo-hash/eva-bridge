# Projekt 4 — ciklus 42: zapis završne CI provjere

Ovaj zapis prati korekciju testa nakon dva neuspjela pokušaja.

- Python 3.12 prihvatio je JSON s 1.200 razina ugniježđenja.
- Python 3.14 prihvatio je JSON s 10.000 razina ugniježđenja.
- Zato je uvedena eksplicitna granica od 256 strukturnih razina prije JSON dekodiranja; ponašanje više ne ovisi o verzijskoj granici dekodera.
- Skeniranje ignorira zagrade unutar stringova i poštuje escape znakove.
- Nestandardne konstante, ne-finite floatovi i dalje se odbijaju; duplicirani ključevi ostaju odbijeni.
- Potrebna je puna CI potvrda na točnom završnom headu. Ne tvrdi se da je lokalni Bridge runtime provjeren.
