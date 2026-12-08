# ESA SpOC-3 · CCGA

Ky projekt përdor algoritmin gjenetik me koevolucion bashkëpunues (CCGA) për të gjetur pozitat dhe shpejtësitë fillestare të satelitëve në raport me anijen amë. Qëllimi është të rritet mbulimi interferometrik në tri matje. I njëjti algoritëm përdoret për të tria instancat e [sfidës ESA SpOC-3](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/About).

| Parametri | Instanca | Satelitë | Rrjeta për plan |
|---|---|---:|---:|
| `tiny` | Tiny DRO | 5 | 11 × 11 |
| `dro` | Large DRO | 40 | 21 × 21 |
| `halo` | Large Halo | 40 | 21 × 21 |

## Instalimi

Ekzekutimi i zakonshëm përdor Python me mbështetje për NumPy 2.x. Komandat ekzekutohen në PowerShell nga dosja që përmban `main.py`.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Ekzekutimi

```powershell
.\.venv\Scripts\python.exe main.py tiny
.\.venv\Scripts\python.exe main.py dro
.\.venv\Scripts\python.exe main.py halo
```

Parametrat e parazgjedhur janë:

| Parametri | Vlera | Përshkrimi |
|---|---|---|
| `--objective` | `min` | Objektivi që optimizohet: `min` ose `max` |
| `--evaluations` | `10000` | Buxheti i vlerësimeve |
| `--seed` | `42` | Seed-i për gjenerimin e numrave të rastësishëm |

Vlera `42` është zgjedhur arbitrarisht. Seed-i mundëson përsëritjen e kërkimit me të njëjtët parametra dhe mjedis.

Shembull me 100 000 vlerësime dhe seed-in `7`:

```powershell
.\.venv\Scripts\python.exe main.py dro --objective min --evaluations 100000 --seed 7
```

Buxheti pranon numra të plotë pozitivë, ndërsa seed-i numra të plotë jonegativë. Buxheti më i madh lejon më shumë kërkim, por nuk garanton përmirësim të rezultatit.

## Matjet dhe objektivat

Formacioni vlerësohet në tri kohë: në fillim (`t0`), pas një periode orbitale (`t1`) dhe pas dy periodave (`t2`). Për secilën kohë llogaritet mbulimi në planet `XY`, `XZ` dhe `YZ`.

Mbulimi i një plani është numri i zhvendosjeve të ndryshme ndërmjet qelizave të zëna, pjesëtuar me `(2g−1)²`, ku `g` është numri i qelizave në njërën anë të rrjetës. Zhvendosjet jozero numërohen në të dy drejtimet. Kur ka të paktën një qelizë të zënë, numërohet edhe zhvendosja zero.

`S₀`, `S₁` dhe `S₂` janë shumat e mbulimit në tri plane për secilën kohë.

| Objektivi | Formula | Çfarë përmirëson kërkimi |
|---|---|---|
| `min` | `−min(S₀, S₁, S₂)` | Mbulimin në matjen më të dobët |
| `max` | `−max(S₀, S₁, S₂)` | Mbulimin në matjen më të fortë |

Përshkrimi i sfidës jep formulën `−max`, ndërsa kodi i shkarkueshëm i vlerësimit për të tria instancat përdor `−min`. Projekti mbështet të dyja dhe përdor `min` si parazgjedhje për krahasimin me rekordet.

Çdo kërkim optimizon vetëm objektivin e zgjedhur. Në të dyja rastet, rezultati më negativ është më i mirë. Në barazim, përzgjidhet formacioni me shumën më të madhe të mbulimit në të tria matjet.

```powershell
.\.venv\Scripts\python.exe main.py dro --objective max
```

Terminali shfaq mbulimin për çdo matje dhe të dyja rezultatet për të njëjtin formacion. Vetëm rezultati `−min` krahasohet me rekordin e instancës.

Diferenca llogaritet si:

```text
100 × (rezultati −min − rekordi) / |rekordi|
```

Rekordet në program janë vlera reference të rrumbullakuara, jo vlera që përditësohen automatikisht nga faqja.

Burimet: [Tiny DRO](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/p/tiny-observatory-in-dro) · [Large DRO](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/p/large-observatory-in-dro) · [Large Halo](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/p/large-observatory-in-halo)

## Si funksionon CCGA

1. **Inicializimi.** Për çdo satelit krijohet një popullatë me dhjetë kandidatë të rastësishëm, secili me gjashtë gjene reale. Kandidati i parë i çdo popullate bëhet përfaqësuesi fillestar. Bashkimi i përfaqësuesve formon zgjidhjen fillestare.
2. **Vlerësimi bashkëpunues.** Kandidatët e një sateliti provohen si pjesë e formacionit të plotë, duke mbajtur fiks përfaqësuesit e satelitëve të tjerë. Përfaqësuesi aktual përfshihet në krahasim dhe kandidati fitues merr vendin e tij.
3. **Evolucioni.** Tre kandidatët më të mirë ruhen. Gjashtë kandidatë krijohen me kryqëzim dhe mutacion, ndërsa një kandidat gjenerohet rastësisht për të ruajtur larminë.
4. **Përsëritja.** Popullatat vizitohen në rend të rastësishëm në secilin kalim. Kërkimi përfundon kur arrihet buxheti i vlerësimeve dhe ruan formacionin më të mirë të gjetur.

Çdo kërkim krijon popullata të reja nga seed-i. Zgjidhjet e ruajtura nuk përdoren si kandidatë fillestarë. Algoritmi është heuristik dhe nuk garanton optimumin global.

### Modeli orbital

`orbits.json` përmban matricat e parallogaritura për orbitat DRO dhe Halo. Për secilën orbitë ka një matricë `3 × 6` për çdo matje. Shumëzimi i matricës me gjashtë kushtet fillestare të një sateliti jep pozitën e tij relative në kohën përkatëse.

Matricat e dy matjeve të mëvonshme përfshijnë pjesëtimin me faktorin `1.23` të zgjerimit të rrjetës. Satelitët me të paktën një koordinatë jashtë intervalit të hapur `(-1, 1)` përjashtohen nga llogaritja e mbulimit në atë matje.

### Dekodimi i shpejtësisë

Tre gjenet e para përcaktojnë pozitën fillestare. Nga kjo pozitë, metoda e katrorëve më të vegjël llogarit një shpejtësi bazë që minimizon shumën e katrorëve të largimeve të parashikuara nga qendra në dy matjet e mëvonshme.

Tre gjenet e tjera ndryshojnë këtë shpejtësi. SVD shkallëzon ndryshimet sipas ndikimit të drejtimeve të ndryshme në pozitat e ardhshme. Shpejtësitë përfundimtare kufizohen brenda kufijve të lejuar.

Ky dekodim është përshtatje për problemin, jo pjesë e domosdoshme e CCGA-së. Ai orienton kërkimin drejt formacioneve që mbeten brenda rrjetës, por kufizon hapësirën e shpejtësive që eksplorohen.

### Rivlerësimi me delta

Kur krahasohen kandidatët për një satelit, zhvendosjet ndërmjet satelitëve të tjerë llogariten një herë. Për secilin kandidat shtohen vetëm zhvendosjet që ai formon me pjesën tjetër të formacionit.

Me `K` kandidatë dhe `N` satelitë, rivlerësimi i plotë shqyrton deri në `O(KN²)` çifte për plan. Ripërdorimi e ul këtë në `O(N² + KN)`. Numërimi në maskat e rrjetës shton `O(Kg²)` punë. Këto shprehje përshkruajnë vlerësimin e një grupi kandidatësh, jo të gjithë kërkimin.

## Kompleksiteti kohor dhe hapësinor

Analiza i referohet implementimit aktual, ku popullata ka 10 kandidatë për satelit, secili me 6 gjene. Numri i matjeve dhe i planeve është gjithashtu konstant.

Përdoren shënimet:

- `N`: numri i satelitëve;
- `E`: buxheti i vlerësimeve;
- `g`: numri i qelizave në njërën anë të rrjetës.

### Kompleksiteti kohor

Inicializimi i popullatave kërkon `O(N)` punë.

Në fillim dhe në fund të kërkimit, mbulimi llogaritet nga të gjitha çiftet e satelitëve. Krijohen deri në `N²` zhvendosje për plan. Heqja e përsëritjeve me `np.unique` përfshin renditje, prandaj këto llogaritje kanë kosto deri në `O(N² log N)`.

Gjatë kërkimit, për një grup kandidatësh:

- llogaritja e zhvendosjeve ndërmjet satelitëve të tjerë kërkon `O(N²)`;
- shtimi i zhvendosjeve të kandidatëve kërkon `O(N)`, pasi numri i kandidatëve është konstant;
- përpunimi i maskave të rrjetës kërkon `O(g²)`.

Prandaj, një grup kërkon deri në `O(N² + g²)` punë. Me buxhet prej `E` vlerësimesh, kufiri i sipërm për kohën e kërkimit është:

`O(N² log N + E(N² + g²))`

Për një instancë fikse, `N` dhe `g` nuk ndryshojnë. Në këtë rast, kostoja rritet në mënyrë lineare me buxhetin `E`.

Algoritmi nuk ndalet herët kur gjen rezultat të mirë; vazhdon deri në përfundimin e buxhetit. Megjithatë, koha konkrete mund të ndryshojë sipas numrit të satelitëve që mbeten brenda rrjetës dhe ngarkesës së kompjuterit. Cilësia e rezultatit nuk ka garanci për përmirësim proporcional me kohën.

### Kompleksiteti hapësinor

Popullatat dhe përfaqësuesit kërkojnë `O(N)` hapësirë. Matricat e përkohshme të zhvendosjeve kërkojnë deri në `O(N²)`, ndërsa maskat e mbulimit kërkojnë `O(g²)`.

Kufiri i sipërm për memorien e kërkimit është:

`O(N² + g²)`

Memoria nuk rritet me buxhetin `E`, sepse algoritmi nuk ruan çdo kandidat të vlerësuar.

Kjo analizë përfshin kërkimin CCGA dhe llogaritjen e mbulimit. Leximi i historikut, gjenerimi i raportit dhe ruajtja e skedarëve kryhen veçmas, pas matjes së kohës së kërkimit.

## Ruajtja dhe verifikimi lokal

Çdo kërkim ruan dy skedarë në `solutions/`:

- **`.json`**: vektori i pozitave dhe shpejtësive, në gjashtë grupe sipas rendit `dx`, `dy`, `dz`, `dvx`, `dvy`, `dvz`.
- **`.meta.json`**: instanca, objektivi, seed-i, buxheti, parametrat e algoritmit, matjet, rezultatet dhe koha e kërkimit.

Ekzekutimet e përsëritura marrin prapashtesa `_run02`, `_run03` e kështu me radhë. Opsioni `--output` cakton një rrugë tjetër për zgjidhjen; një skedar ekzistues nuk mbishkruhet. Dosja `solutions/` përjashtohet nga Git.

Opsioni `--verify` kontrollon formatin dhe kufijtë e vektorit, pastaj rillogarit rezultatet me modelin lokal. Nuk nis kërkim të ri dhe nuk shton rresht në historikun e provave.

```powershell
.\.venv\Scripts\python.exe main.py dro --verify solutions/dro_min_seed42_eval10000.json
```

Instanca dhe emri i skedarit duhet t’i përkasin zgjidhjes përkatëse. Large DRO dhe Large Halo kanë të dyja nga 240 vlera, prandaj gjatësia e vektorit nuk e dallon orbitën.

## Historiku dhe raporti i provave

Pas çdo kërkimi të përfunduar, `main.py` shton një rresht në `results.csv` dhe rindërton `results.md`.

CSV-ja ruan të gjitha ekzekutimet. Tabelat përdorin vetëm ekzekutimin e fundit për çdo kombinim të instancës, objektivit, buxhetit dhe seed-it. Kështu, përsëritjet nuk shfaqen disa herë dhe nuk marrin peshë shtesë në medianë.

Raporti ndahet në tri pjesë:

### Rezultatet më të mira

Për secilën instancë dhe objektiv paraqitet një provë me rezultatin më të mirë nga kombinimet e ruajtura.

Kur disa prova japin të njëjtin rezultat më të mirë, shfaqet ajo me më pak vlerësime. Nëse edhe numri i vlerësimeve është i njëjtë, shfaqet prova me numrin më të vogël të seed-it. Ky është rregull për përzgjedhjen e rreshtit që paraqitet.

### Krahasimi me kushte të njëjta

Përmbledhja përdor seed-et **1–10** për buxhetet **10 000** dhe **100 000** vlerësime, veçmas për secilën instancë dhe objektiv.

Tabelat tregojnë:

- seed-et që ndajnë rezultatin më të mirë;
- rezultatin më të mirë;
- medianën e rezultateve;
- kohën mediane të kërkimit.

Nëse të dhjetë seed-et japin të njëjtin rezultat më të mirë, shfaqet `1–10 (të gjithë)`. Kur mungojnë prova, raporti i rendit seed-et që mungojnë dhe statistikat llogariten vetëm nga provat ekzistuese.

### Renditja e të gjitha kombinimeve

Kjo pjesë përfshin të gjitha kombinimet e provuara, edhe seed-et dhe buxhetet jashtë krahasimit 1–10.

Renditja përdor rezultatin e objektivit përkatës. Rezultatet e barabarta ndajnë të njëjtin vend, me renditje si `1, 1, 2`. Vetëm tabelat MIN përmbajnë krahasim me rekordin e ESA-s.

Provat me buxhete të ndryshme shfaqen në të njëjtën renditje. Kolonat e buxhetit dhe kohës tregojnë koston e secilës provë; renditja sipas rezultatit nuk është renditje sipas shpejtësisë.

### Rindërtimi i raportit

`results.csv` është burimi i të dhënave për raportin. Ai mund të rindërtohet pa nisur kërkim të ri:

```powershell
.\.venv\Scripts\python.exe -c "from results import rebuild_report; rebuild_report()"
```

`results.md` gjenerohet automatikisht. Ndryshimet në strukturën ose tekstet e raportit bëhen në `results.py`.

Historiku mund të vazhdohet në një kompjuter tjetër duke ruajtur CSV-në bashkë me kodin, edhe pa JSON-et e provave të mëparshme. Vektorët JSON nevojiten për rivlerësimin e zgjidhjeve të ruajtura.

## Përfundime nga eksperimentet

Krahasimi përdor seed-et 1–10 për secilën instancë dhe objektiv, me buxhete prej 10 000 dhe 100 000 vlerësimesh. Rezultatet e plota paraqiten në `results.md`.

- **Tiny DRO:** të dhjetë seed-et arritën të njëjtin rezultat, rreth `−0.142857`, për të dy objektivat dhe buxhetet. Rritja e buxhetit shtoi kohën e kërkimit pa përmirësuar rezultatin në këto prova.
- **Large DRO:** për objektivin MIN, mediana u përmirësua nga rreth `−1.726948` me 10 000 vlerësime në `−1.806663` me 100 000 vlerësime.
- **Large Halo:** për objektivin MIN, mediana u përmirësua nga rreth `−1.391434` në `−1.468769` me të njëjtën rritje të buxhetit.
- Edhe për objektivin MAX, mediana e instancave të mëdha u përmirësua me buxhetin më të madh. Këto rezultate nuk krahasohen drejtpërdrejt me rekordet e bazuara në MIN.

Provat tregojnë se kërkimi shtesë ndihmoi instancat e mëdha, me koston e një kohe më të gjatë ekzekutimi. Për Tiny DRO, buxheti më i vogël ishte i mjaftueshëm për rezultatin e arritur në këto prova.

Provat eksploruese me seed-e dhe buxhete të tjera ruhen veçmas nga përmbledhja e krahasimit. Rezultati më i mirë tregon çfarë arriti algoritmi në një provë, ndërsa mediana përshkruan performancën e grupit të provave. Asnjëra nuk provon se algoritmi gjen gjithmonë optimumin global.

## Testet

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

Të 10 testet kaluan. Ato kontrollojnë pjesë të algoritmit, llogaritjen me delta, buxhetin e vlerësimeve, riprodhueshmërinë, komandat dhe ruajtjen e skedarëve. Testet e raportimit kontrollojnë ruajtjen e ekzekutimeve, përdorimin e provës së fundit, filtrimin e seed-eve dhe buxheteve, medianën dhe renditjen me barazime. Kontrollohet edhe që `--verify` nuk ndryshon historikun ose raportin.

Testet që krijojnë skedarë përdorin dosje të përkohshme dhe nuk ndryshojnë rezultatet e projektit.

## Kontrolli me evaluatorin e ESA-s

`verify_esa.py` krahason matricat orbitale lokale dhe rezultatin `−min` me evaluatorin zyrtar për të njëjtin vektor.

Ky kontroll përdor një mjedis të veçantë. Konfigurimi i përdorur në Windows është Python 3.12, heyoka 3.2.0 dhe NumPy 1.26.4, me varësitë e tjera të ESA-s.

Komandat e mëposhtme përdorin Conda:

```text
conda create -n esa-check -c conda-forge python=3.12 heyoka.py=3.2.0 pygmo "numpy<2" scipy pillow matplotlib
conda activate esa-check
```

Skedarët `esa_tiny.py`, `esa_dro.py` dhe `esa_halo.py` janë kodi zyrtar i marrë nga lidhjet **Evaluation code** në faqet e instancave. Komandat e verifikimit ekzekutohen nga dosja e projektit, me mjedisin `esa-check` aktiv.

Shembull:

```text
python verify_esa.py dro solutions/dro_min_seed32_eval1000000.json esa_dro.py
```

Toleranca e krahasimit të matricave është `rtol=10⁻⁸` dhe `atol=10⁻⁸`. Toleranca për diferencën ndërmjet rezultateve është `10⁻¹²`.

U kontrolluan vektorë nga të tria instancat, përfshirë zgjidhjet më të mira MIN të ruajtura për Large DRO dhe Large Halo në kohën e verifikimit:

| Instanca | Seed | Vlerësime | Rezultati lokal `−min` | Rezultati ESA `−min` |
|---|---:|---:|---:|---:|
| Tiny DRO | 9 | 100000 | −0.142857143 | −0.142857143 |
| Large DRO | 7 | 900000 | −1.859012493 | −1.859012493 |
| Large Halo | 9 | 100000 | −1.460440214 | −1.460440214 |
| Large DRO | 32 | 1000000 | −1.872099941 | −1.872099941 |
| Large Halo | 4 | 1000000 | −1.509220702 | −1.509220702 |

Të pesë kontrollet kaluan. Dallimi maksimal absolut i matricave ishte rreth `3.024 × 10⁻¹⁰` për DRO dhe `1.469 × 10⁻¹⁰` për Halo. Këto kontrolle konfirmojnë përputhjen për vektorët e testuar.

[Varësitë e ESA-s](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/Dependencies)

## Struktura e projektit

| Skedari | Përgjegjësia |
|---|---|
| `main.py` | Parametrat e ekzekutimit, raportimi dhe ruajtja e zgjidhjeve |
| `ccga.py` | Popullatat, bashkëpunimi, përzgjedhja, kryqëzimi, mutacioni dhe dekodimi |
| `problem.py` | Projeksionet, rrjeta, mbulimi, delta dhe renditja e vektorit |
| `orbits.json` | Matricat orbitale për tri matjet |
| `results.py` | Ruajtja e historikut dhe gjenerimi i tabelave |
| `results.csv` | Të dhënat e të gjitha ekzekutimeve |
| `results.md` | Raporti i gjeneruar nga historiku |
| `requirements.txt` | Varësitë për ekzekutimin e zakonshëm |
| `test_ccga.py` | Testet e algoritmit dhe të vlerësimit |
| `test_cli.py` | Testet e komandave dhe të ruajtjes |
| `test_results.py` | Testet e historikut, përsëritjeve, filtrimit, medianës dhe renditjes |
| `verify_esa.py` | Kontrolli kundrejt evaluatorit zyrtar |
| `esa_tiny.py`, `esa_dro.py`, `esa_halo.py` | Evaluatorët zyrtarë të ESA-s |