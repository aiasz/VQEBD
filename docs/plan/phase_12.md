# Fázis 12 — Saját, a méréssel egy időben végzett kiolvasási kalibráció: megjósolja-e így a zajmodell a gépet? (`v1.2.0` terv)

| | |
|---|---|
| **Fázis** | 12 *(a Fázis 11 kísérleti ágának folytatása; a mesterterv 10. „közösségi visszacsatolás" fázisától független)* |
| **Dokumentum-verzió** | 2.2.0 *(a **terv** saját verziószáma, nem a projekté; a 2.1.0 a pilot utáni, a 8.4 szerinti technikai véglegesítés — 5.7 fejezet; a 2.1.1 és a 2.2.0 a befagyasztás előtti ellenőrzések pontosításai — 5.8 és 15. fejezet; a cím a 2.2.0-ig „futás előtti” kalibrációt mondott; a jóváhagyott 1.0.0 változat [git: `e46c8e5`] a szerző kérésére végzett negyedik átnézés után egyszerűsítve — a fő kérdés és a szerkezet változott, lásd 4.6 és 15. fejezet)* |
| **Dátum** | 2026-12-09 *(1.0.0: 2026-12-01; 2.0.0, 2.1.0, 2.1.1 és 2.2.0: 2026-12-09)* |
| **Státusz** | **JÓVÁHAGYVA (2026-12-09); a pilot lefutott (2026-12-09, 67 QPU-s); a protokoll befagyasztása a szerző jóváhagyására vár.** A szerző az irányról (meglévő repó, `v1.2.0`, egyszerűsített menet) és a 14. fejezet mind a hét kérdéséről döntött; a sorozat méreténél a 24 blokkot választotta. A pilot kódja (12.A-min), a pilot (P0), majd az elemző kód és az adatcsomag (12.A-teljes) elkészült; a pilot eredménye és a 8.4 szerint véglegesített technikai elemek az 5.7 fejezetben. A sorozatból (J1–J24) még semmi nem futott. Minden hardveres blokk előtt külön `--dry-run` és a szerző külön jóváhagyása kell. |
| **Célverzió** | `v1.2.0` *(a kiadott `v1.1.0` — a Fázis 11 — nem változik)* |
| **Tesztterv** | [`TP-F12`](../testing/TP-F12_heron_jit.md) |
| **Előzmény** | [`phase_11.md`](phase_11.md), [`TR-F11`](../testing/TR-F11_heron_modell.md) (13.6, 17., 18., 20., 21.), `v1.1.0` |
| **Szerző** | Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic). Az alapötlet — a kiolvasási hibát magunk mérjük meg a futás előtt — a szerző kérdéséből (TR-F11 21.2/7) és az IBM-nek tett jelzésére kapott válaszból ered (1. fejezet). A szerző kérésére az MI az irányt végiggondolta (2026-11-27), az AiaszAI többügynökös MI-rendszerrel kétszer megvitatta (2026-11-27, 11-28), majd kétszer újra átnézte (2026-12-01, 12-09). A 2026-12-09-i átnézést a szerző azzal kérte, hogy a leghasznosabb, legkézzelfoghatóbb irányt kövessük; ő vetette fel azt is, legyen-e ez önálló kutatás, és ő döntött a meglévő repó és az egyszerűsített menet mellett (4.6). A terv szövegét és az előzetes számításokat az MI készítette; lásd [`AI_DISCLOSURE.md`](../../AI_DISCLOSURE.md) |

> **Fontos a tervről.** Ez — a Fázis 11 tervéhez hasonlóan — nem külső regiszterben előre regisztrált protokoll, hanem a
> repóban, git-időbélyeggel rögzítendő **belső előzetes meghatározás**. Az MI írta; a döntéseket (14. fejezet) a szerző hozza
> meg. A tervet négy MI-ellenőrzés érte (4. fejezet): egy külön MI-ügynök újraszámolta a 0.1.0 számait; az AiaszAI (más
> nyelvi modellek) két alkalommal bírálta az irányt; a tervet író MI (Claude) pedig kétszer nézte át újra, szimulációval
> (2026-12-01, 12-09) — ez utóbbi kettő **nem független** ellenőrzés. **Mind MI-kimenet, nem emberi szakértői vélemény.**
> A terv fő kérdése a négy kör alatt többször változott; ezt a 4.6 és a 12. fejezet (R18) nyíltan kezeli.
>
> **A pilot utáni pontosítás (2.1.0, 5.7 fejezet).** A pilot megmutatta — és az IBM dokumentációja megerősíti —, hogy a
> szolgáltató a job áramköreit **nem a beküldés sorrendjében** futtatja, a lövéseket pedig áramkörök között összefésüli.
> A saját kalibráció ezért nem „a mérés előtt”, hanem **a méréssel egy időben, ugyanabban a fél percben** készül. A terv
> erre az esetre előre kimondott szabálya (8.4, R1) lép életbe: a H12 modellje a job két kalibrációjának összevont
> mátrixa (**MS-együtt**). Ahol a terv szövege „futás előtti” vagy „mérés előtti” saját mérést mond, az a sorozatban így
> értendő: *ugyanabban a jobban, a H₂-méréssel egy időben mért*. A kérdés, a mérce, a blokkszám és a megállási szabály
> nem változott.
>
> **A befagyasztás előtti részletes átnézés (2.2.0, 5.8 fejezet).** A szerző kérésére — a publikálhatóságot szem előtt
> tartva — három, egymástól független MI-ellenőrző nézte át a mérő kódot, a statisztikát és (bírálói szemmel) a tervet.
> Számítási vagy mérési hibát nem találtak; a pilot minden értékét a nyers adatból, saját kóddal újraszámolták. Találtak
> viszont a szabály szövegében kétféleképp érthető pontokat, a futtatóban egy adatvesztési utat, és azt, hogy a terv nem
> mondja ki elég világosan, mit tesztel valójában a H12. A 2.2.0 ezeket zárja le. **A kérdés, a ±3,0 mHa mérce, a modell
> (MS-együtt), a 24 blokk, a megállási szabály és a protokoll ujjlenyomata nem változott;** az új elemek a meglévő
> szabály pontosításai és előre megnevezett **leíró** vizsgálatok. Az R18 vállalása (a fő kérdés újabb MI-átnézés alapján
> nem módosul) érvényben marad.

---

## 0. Összefoglaló

**A kérdés egy mondatban.** Ha a kiolvasási hibát **közvetlenül a mérés előtt, ugyanabban a jobban mi magunk mérjük meg** —
és nem az IBM közölt, órákkal–napokkal korábbi adataiból vesszük —, akkor a kalibrációból épített zajmodell **±3,0 mHa-en
belül megjósolja-e** a gép nyers H₂-energiahibáját? Ez ugyanaz a mérce, amelyen a Fázis 11 modellje megbukott (H1
elutasítva), egyetlen változtatással: a modell kiolvasási bemenete saját, friss mérés.

**Mit tesztel ez valójában (2.2.0, kimondva).** A kiolvasási mátrix ugyanabban a jobban, a H₂-méréssel egy időben
készül. Emiatt a gép − modell eltérés jó közelítéssel nem más, mint a gép *kiolvasásra korrigált* energiája mínusz a modell
*kiolvasás nélküli* energiája (a pilotban a kettő 0,1 mHa-en belül egyezik, 5.8). A próba tehát **a modell közölt adatokból
épített kapu- és koherenciarészét** teszteli — és azt, hogy a kiolvasás leírható-e egyetlen tévesztési mátrixszal (R4). A
saját kiolvasási mérést a H12 nem igazolja, hanem felhasználja; hogy a saját mérés mennyivel jobb a közölt adatnál, az a
leíró eredményekből (F1, F2, F4) derül ki.

**Miért ez.** A Fázis 11-ben a modell a 0,735 Å-nél átlagosan +7,7 mHa-rel tért el a géptől. Az utólagos elemzés szerint
az eltérés nagy része a kiolvasásból jön: ha a modell a gép saját kiolvasási hatását használná, a becsült eltérés +0,6 mHa
lenne (B7). Ez azonban csak **felső becslés**, a TREX-mérésből visszaszámolva. A Fázis 12 ezt méri meg közvetlenül.

**Hogyan — három lépés.**

1. **Pilot (P0), minimális kóddal:** egyetlen blokk, ~69 QPU-s. Megmutatja, mennyire tér el a saját kiolvasási mérésünk az
   IBM közölt adataitól, és tisztázza a technikai kérdéseket (költség, sorrend, időzítés). Az adata a próbába nem számít.
2. **Egy sorozat, 24 blokk, 2 naponként, 2027 januárjától** *(a blokkszámot a szerző 2026-12-09-én
   választotta — 14. fejezet, 2. kérdés)*. Egy blokk egyetlen, ~30 másodperces job: saját kiolvasási
   kalibráció → H₂-mérés → rövid diagnosztika → kalibráció újra. **Minden blokk beleszámít** a próbába. A 10. blokk után
   egy előre rögzített, csak a szórást néző szabály megállítja a sorozatot, ha a kérdés 24 blokkal sem volna eldönthető.
3. **Kiértékelés** az előre rögzített szabállyal (H12, 8. fejezet), mellette előre megnevezett leíró eredmények (6. fejezet).

**Mit kapunk a végén.**

- **A fő számot:** mennyivel tér el a modell a géptől, ha a kiolvasást magunk mérjük — intervallummal, a Fázis 11
  +7,7 mHa-je mellett —, és az ítéletet: egyenértékű / részben / elutasítva.
- Mennyire különbözik a saját kiolvasási mérés az IBM közölt adatától.
- A gép hibájának bontását: mennyi a kiolvasás, mennyi a kapu- és koherenciahiba.
- Meddig marad érvényes egy saját kiolvasási kalibráció (másodpercek, napok, hetek).
- Egy receptet (néhány másodperces saját kalibráció a mérés elé) és nyílt, feldolgozható adatot, külön DOI-val.

**Mibe kerül.** A pilot ~69 s; a sorozat 24 × ~30 s, a gördülő keret legfeljebb ~70%-áig. A sorozat vége: 2027 február
második fele. Új függőség és környezetváltás nem kell (3. fejezet).

**Az esélyekről őszintén.** A szimuláció (E16; durva paraméterekkel) szerint 24 blokkal ~76%, 20 blokkal ~63% az esélye
az „egyenértékű” ítéletnek — **ha** a Fázis 11 becslései igazak. Ha a modell kapu- és koherenciarésze a becsültnél
pontatlanabb, az esély 15–25%: akkor az az eredmény, hogy a kiolvasás javítása nem elég. A fő szám és az intervalluma
mindkét esetben közölhető.

**Mi változott az 1.0.0-hoz képest (4.6).** (1) A fő kérdés újra a szerző eredeti ötlete: a *futás előtti* saját mérés,
nem a két nappal korábbi; (2) a mérce a gép mért energiája, a Fázis 11 saját küszöbével — az 1.0.0 elsődleges végpontja a
H₂-mérést nem is használta; (3) két szakasz helyett egy sorozat, amelyben minden blokk számít; (4) a pilot megelőzi a
kód nagy részét és a befagyasztást; (5) a blokk egyszerűbb (a változó ellenőrző áramkör és a kalibráló mini-jobok
kimaradtak). Ami az 1.0.0 megerősítő kérdése volt (meddig érvényes egy korábbi saját mérés), az leíró eredményként
megmarad (F4).

**Közérthetően.** A Fázis 11-ben a kvantumgép „műszerlapjából” (a gyártó korábbi méréseiből) építettünk számítógépes
másolatot, és azt kérdeztük, megjósolja-e, mennyit téved a valódi gép. Nem sikerült kimutatni, hogy elég jól megjósolná.
Olyan ez, mint egy mérleg pontatlanságát a régi hitelesítési lapból megmondani. Most minden mérés előtt mi magunk teszünk
ismert súlyokat a mérlegre, és ebből számoljuk ki, mennyit fog tévedni — a kérdés az, hogy így már eltaláljuk-e. Három
dolgot érdemes szem előtt tartani: a kvantumgép továbbra sem „pontos” (nyers hibája a Fázis 11-ben 8–55 mHa volt, a kémiai
pontosság 1,6 mHa) — a kísérlet a *másolatot* teszteli, a mérce a valódi gép, a pontos értéket klasszikus számítás adja; a
saját próbamérés is géphasználat; és egy gép, egy qubitpár, egy molekula eredménye nem általánosítható.

---

## 1. Honnan jön a felvetés, és mit jelent pontosan

| Mikor | Mi történt | Hol |
|---|---|---|
| 2026-11-12 … 11-22 | Az `ibm_kingston` 10 napig nem közölt új kalibrációt a qubitpárunkra; a C6 85,8 órás adatokkal futott. A szerző ezt jelezte az IBM támogatásának. | TR-F11 12.1, 14.2 |
| 2026-11-23 | Az IBM válasza — a szerző tájékoztatása szerint; a szövegét az MI nem látta — egy oktatóanyagra hivatkozott. **Az oktatóanyag** szerint a közölt értékek olyan eljárásból származnak, amely „typically run about once a day”, a qubitek ennél gyorsabban is elmászhatnak, és a javasolt módszer a **futás előtti saját karakterizálás**. | TR-F11 13.6 |
| 2026-11-26 | A szerző a végleges jegyzőkönyv átnézésekor nyolc kérdést tett fel. A 4. (külön van-e a 0→1 és az 1→0 tévesztés) vezetett a szimmetrikus kiolvasás korlátjának felismeréséhez; a 7. éppen azt kérdezte, mennyit javítana egy futás előtt mért kiolvasási mátrix. | TR-F11 21.2 |
| 2026-11-26 | A jegyzőkönyv a lehetséges következő irányok között elsőként a saját, futás előtti karakterizálást nevezi meg. | TR-F11 20., 21.3 |
| 2026-11-27 | A szerző kérése: az irányt alaposan végig kell gondolni és meg kell tervezni; majd: az ötletet az AiaszAI-vel is meg kell vitatni, van-e jobb folytatás. | ez a dokumentum |
| 2026-11-28 | A szerző kérése: az iránykeresést az AiaszAI-vel még egyszer le kell futtatni, és az eredményt újra át kell nézni. | 4.3–4.4 |
| 2026-12-01 | A szerző kérése: a terv alapos átnézése (jó-e a kutatás folytatásához, hogyan legyen további haszna és feldolgozhatósága); az átdolgozott tervet a szerző jóváhagyta (1.0.0). | 4.5 |
| 2026-12-09 | A szerző kérése: a jóváhagyott terv újbóli alapos átnézése (van-e benne hiba), és a leghasznosabb, legkézzelfoghatóbb irány kiválasztása; a szerző felvetése: legyen-e önálló kutatás; a szerző döntése: meglévő repó, egyszerűsített menet. | 4.6 |

**Mit jelent pontosan.** A zajmodell bemenete eddig az IBM `backend.properties()` adatai voltak (T1, T2, kiolvasási hiba,
kapuhibák). A felvetés szerint a bemenet egy része **saját mérés** legyen. Ez három dolgot változtat, és a tervnek ezeket
szét kell választania: (1) az **időpontot** (órák–napok helyett másodpercek); (2) a
**körülményt** (a kiolvasási hibát pontosan úgy mérjük, ahogy a saját áramkörünk kiolvas: ugyanaz a két qubit, egyszerre
kiolvasva); (3) a **módszert** (saját négy áramkör az IBM kalibrációs eljárása helyett).

**Mit nem jelent.** Nem jelenti a gép pontosságának javítását, és a Fázis 11 eredménye sem változik: az változatlanul
közölve marad (H1 elutasítva), a küszöbét utólag nem módosítjuk.

---

## 2. Miért érdemes: mit mutatott a Fázis 11

Minden sor a `TR-F11` végleges (1.0.1) jegyzőkönyvéből való. A 17. és a 21. szakasz megfigyelései **utólagosak és
felderítők** — okot nem bizonyítanak, de kijelölik, hol érdemes keresni.

| # | Megfigyelés | Számok | Forrás |
|---|---|---|---|
| B1 | A modell hibájának nagy része kiolvasási hiba | a modellben a nyers hiba ~60–75%-a | `phase_11.md` M11 |
| B2 | A kiolvasás modellezése nélkül a modell sokkal rosszabb | H2 igaz: +252 mHa² [+131; +373], mind a 8 blokkban | TR-F11 15.2 |
| B3 | A gépen a kiolvasás hatása (nyers − TREX) nagyobb, mint a modellben, és blokkonként sem követi | 0,735 Å: 24,6 ↔ 17,4 mHa; r = −0,15 / −0,56 / −0,35 | TR-F11 17.2/2 |
| B4 | A modell ingadozását a q1 **közölt** kiolvasási hibája hajtja, a gépé ezt nem követi | r(modell, q1 kiolvasás) = +0,87 … +0,90; r(gép, q1 kiolvasás) = −0,16 / −0,58 / +0,01 | TR-F11 17.2/1 |
| B5 | A modell a kiolvasást szimmetrikusnak vette, pedig a q1-nél az 1→0 tévesztés 9 blokkból 8-ban nagyobb | pl. C5: 2,44% ↔ 0,88%; a 0,735 Å-es állapot 98,8%-ban éppen erre érzékeny | TR-F11 18.11, 21.2/4 |
| B6 | A közölt aszimmetrikus értékekkel a javulás kicsi | 0,735 Å: +7,72 → +6,46 mHa (a torzítás ~1/6-a) | TR-F11 21.2/4 |
| B7 | **Felső becslés:** ha a modell a gép saját, egyidejű kiolvasási hatását használná, a 0,735 Å-es torzítás nagy része eltűnne | +7,72 [+1,15; +14,29] → **+0,57 [−2,00; +3,15]**; 1,5 Å: +0,16 [−2,31; +2,62]; 2,0 Å: −1,20 [−2,58; +0,18] | TR-F11 21.2/7 |
| B8 | A közölt T2 egyszer irreálisan kicsi volt; a modell ~8 mHa-t ugrott, a gép alig | q1 T2 = 22 µs (C7) → 301 µs (C8); modell 32,5 → 24,4 mHa, gép 35,4 → 32,2 mHa (0,735 Å) | TR-F11 21.2/3 |
| B9 | A friss közölt kalibráció nem bizonyult pontosabbnak egy rögzítettnél | 8-ból 6 blokkban a rögzített (B0) kalibráció egyezett jobban | TR-F11 15.4 |
| B10 | Két job között órák is eltelhettek | a nyers job a C2-nél 15,0, a C6-nál 18,2 órát állt sorban | TR-F11 21.2/5 |
| B11 | A gép Pauli-tagonkénti viselkedése nem volt visszamérhető | az Estimator csak az összesített energiát adta; bitstringek nincsenek | TR-F11 21.2/1 |
| B12 | A terv előre kimondta a negatív eredmény következményét | „a reziduumok elemzése (drift? áthallás? egy-qubites hiba?) a következő lépés” | `phase_11.md` 3. |
| B13 | A legegyszerűbb jóslat — „a gép ma is annyit téved, mint az előző blokkban” — nagyjából olyan jó volt, mint a közölt modell | 0,735 Å, C2–C9: négyzetes középhiba 8,4 ↔ 7,3 mHa (naiv ↔ modell); a kiugró C1 nélkül (C3–C9) 4,6 ↔ 6,7 mHa; 1,5 Å: 6,0 ↔ 4,8; 2,0 Å: 2,5 ↔ 2,6 | E12 *(utólagos, 2026-12-01)* |

**Mit mond ez együtt.** B6 és B7: a *közölt* adatok jobb felhasználása alig segít, a gép *saját* kiolvasási viselkedése
viszont — a felső becslés szerint — az eltérés nagy részét megmagyarázná. B7 azonban **csak becslés** (a TREX-ből
visszaszámolva), és csak az *egyidejű* kiolvasásról szól. Hogy egy *korábbi* saját mérés mennyit ér, arról nincs adat;
B11 miatt azt sem tudjuk, a gép hibája tagonként miből áll. Ezt a kettőt méri meg a Fázis 12 (F3, F4). B13 pedig
figyelmeztet: a „jobb a közölt modellnél” gyenge mérce — ezért a megerősítő kérdés abszolút mérce (8.1), a naiv jóslat
pedig a leíró összevetés része (F2). A modell valódi haszna ott lehet, ahol naiv jóslat nincs: egy korábban le nem
futtatott áramkörnél; ez egy későbbi fázis kérdése (4.6).

---

## 3. Előzetes ellenőrzések (2026-11-27, kvóta nélkül)

A projekt saját konténerében (`vqebd:1.1.0`, hálózat nélkül), a mentett Fázis 11-es adatfájlokból és helyi szimulációból.
**Előzetes becslések:** eldobható szkriptekből származnak, amelyek nem részei a repónak; a 12.A lépésben tesztelt
szkriptként bekerülnek (`scripts/heron_jit_power.py`), és a befagyasztás előtt újraszámoljuk őket.

**Olvasási útmutató.** Az E1–E15 a terv korábbi változataihoz készült; a szövegükben szereplő „1. szakasz”,
„2. szakasz”, „7. fejezet szabálya”, „H12a / H12b” és „változó ellenőrző áramkör” az 1.0.0 szerkezetére vonatkozik
(4.5). A 2.0.0 tervezéséhez az E1–E6, az E9–E13 és az új E16–E17 tartozik; az E14–E15 azt indokolja, miért nem a
korábbi szerkezet maradt.

| # | Ellenőrzés | Eredmény | Következmény |
|---|---|---|---|
| E1 | Megvan-e a szükséges eszköz a rögzített környezetben (Qiskit 1.4.6, Aer 0.17.2, qiskit-ibm-runtime 0.41.1)? | A `SamplerV2` és az `execution_span` modul importálható | **Nem kell környezetváltás** és új függőség. Az IBM-oktatóanyag Qiskit ≥ 2.0-t kér, de az a teljes, 156 qubites csomaghoz kell; két qubithez néhány egyszerű áramkör elég |
| E2 | Ugyanolyan mérés-e a Sampler nyers mérése, mint a Fázis 11 „nyers” (Estimator, resilience 0) mérése? | Az 5.H nyers jobjának mentett metaadata: `enable_measure: false`, `enable_gates: false`, `measure_mitigation: false`, `num_randomizations: 1` | Az 5.H nyers mérése twirling és enyhítés nélküli sima mintavétel volt; a Sampler ugyanezt adja, bitstringekkel. A Fázis 11 blokkfájljai a szerver metaadatát nem tárolták: a C1–C9-re ez **következtetés** (ugyanaz a kódút; a nyers jobok szórása és ensemble-hibája megegyezik, ami egyetlen randomizációra utal). A pilot „híd-mérése” (9.1) hardveren is ellenőrzi |
| E3 | Mibe kerül egy lövés? | nyers job: 49 152 lövés / 15 QPU-s = **0,305 ms/lövés** (C1–C9, mind a kilenc blokkban 15 s); 5.H: 81 920 lövés / 24 s = 0,293 ms/lövés | A költség jó közelítéssel a lövésszámmal arányos (9.1). A Sampler tényleges költségét a pilot méri újra |
| E4 | Mekkora a mérés saját lövészaja? | a nyers energia blokkon belüli standard hibája (C1–C9 átlaga): **2,99 / 2,42 / 1,67 mHa** (0,735 / 1,5 / 2,0 Å) | Alsó korlát a blokkok közti szórásra: 8192 lövéssel a 0,735 Å-nél ~3 mHa alá nem mehet |
| E5 | Működik-e a saját mátrixos modell elvben? — zárt hurkú szimuláció „virtuális eszközzel” (ismert, aszimmetrikus és enyhén korrelált kiolvasási mátrix, 0,4–2,0%-os tévesztések; a valódi H₂-áramkör és θ\*; 4000 ismétlés) | a saját mátrixból épített modell eltérése a „géptől”: **−0,06 / +0,05 / +0,01 mHa** (torzítatlan); egy szándékosan elavult, szimmetrikus „közölt” mátrixszal: +5,7 / +3,4 / +3,5 mHa | Az eljárás torzítatlan, ha a kiolvasás klasszikus tévesztési mátrixszal leírható — ezt a feltevést a hardver teszteli (R4) |
| E6 | Mennyi zajt visz a modellbe maga a kalibráció? (ugyanaz a szimuláció) | állapotonként 8192 kalibrációs lövéssel **~1,6 / 0,7 / 0,7 mHa** (4096-tal ~2,1 / 1,1 / 0,9). Két szórás különbségéből becsült értékek, ±0,1–0,2 mHa bizonytalanok (a független ellenőrzés saját szimulációja 0,735 Å-nél 1,4–1,9 mHa-t adott) | Állapotonként 8192 lövés (4096 a mérés előtt + 4096 utána) észszerű |
| E7 | Mekkora szórás várható a blokkok között? — a Fázis 11 legjobb helyettesítője: TREX-gép − kiolvasás nélküli modell (C1–C8) | átlag +0,75 / +0,77 / −1,32; szórás **4,41 / 3,76 / 2,35 mHa**; a TREX-mérés lövészajának (3,08 / 2,52 / 1,79 mHa, C1–C9 átlaga) levonása után ~3,2 / 2,8 / 1,5 mHa „valódi” blokk-közi eltérés marad (n = 8, nagyon bizonytalan) | A szórás **nem ismert elég pontosan** egy megerősítő mérés megtervezéséhez — ezért kell a felderítő szakasz |
| E8 | Kimutatható lett volna-e a javulás a Fázis 11 adatából? — helyettesítő páros összevetés a 0,735 Å-nél: \|gép − közölt modell\| − \|gép − B7 felső becslése\|, blokkonként | +24,5; +6,1; +1,5; −2,2; +6,6; +4,7; −0,9; +6,2; +8,8 mHa (C1…C9): átlag **+6,1**, szórás **7,8** (a C1 nélkül +3,9, ill. 3,9) | A javulás valószínű, de a páros különbség szórása 3,9 és 7,8 között bármi lehet — ettől függ, hogy 10 vagy 50 blokk kellene (7. fejezet). Ráadásul ez az *egyidejű* kiolvasás felső becslése, nem a két nappal korábbié |
| E9 | Mennyire érzékeny a modell a kiolvasási mátrix elmászására? (helyi számítás) | ha az 1→0 tévesztés mindkét qubiten 0,1 százalékponttal változik: **0,8 / 0,5 / 0,5 mHa**; 0,5 százalékponttal: 4,2 / 2,4 / 2,5 mHa | A korábbi saját mátrixból adott előrejelzés csak akkor jó, ha a kiolvasás két nap alatt legfeljebb néhány tized százalékpontot mászik el. **Hogy így van-e, nem tudjuk** — az 1. szakasz méri meg |
| E10 | Használható-e a tükör-áramkör (U·U†) a kapuzaj mérésére? (helyi szimuláció, a Heron-adatokhoz hasonló nagyságrendű zajjal) | a \|00⟩-ba visszatérés hiánya ~1,2–1,3%; fele akkora kapuzajnál ~0,9%, kétszeresnél ~2,0–2,1%; T2 = 22 µs mellett ~2,9%. 4096 lövéssel a hiány standard hibája ~0,17 százalékpont | A kétszeres kapuzaj vagy egy B8-szerű hibás T2 geometriánként is ≥ 4 standard hibányi jel: a tükör-áramkör olcsó, jó diagnosztika. **Korlát:** a tükrözés a rendszeres (koherens) hibák egy részét kioltja, ezért végpontnak nem alkalmas (4.1) |
| E11 | Befér-e az ingyenes keretbe? | a keret 2026-11-26-án 465 / 600 s; 11-30-án 114 s szabadul fel (TR-F11 22.4), utána 12-02 és 12-24 között a C1…C9 blokkonkénti 39 s-a | A pilot legkorábban 2026-11-30 után indítható; 2026-12-24-re a Fázis 11 használata teljesen kifut, a januári sorozat a keret legfeljebb ~70%-áig ér (9.2) |

**Kiegészítő ellenőrzések (2026-12-01, a harmadik átnézés; kvóta nélkül, a `c1…c9.json` blokkfájlokból és szimulációval).**
Ezek is eldobható szkriptekből származnak; a K6 tesztelt változatba veszi át és újraszámolja őket.

| # | Ellenőrzés | Eredmény | Következmény |
|---|---|---|---|
| E12 | Mennyire jó a Fázis 11 adatán a **naiv jóslat**? A blokk nyers gépi hibáját az előző blokk nyers hibájával (perzisztencia), ill. az eddigi blokkok átlagával jósoljuk, és ezt a közölt modellel (MK) vetjük össze | négyzetes középhiba, C2–C9 (0,735 / 1,5 / 2,0 Å): MK 7,3 / 4,8 / 2,6; perzisztencia 8,4 / 6,0 / 2,5; átlag 10,9 / 6,0 / 2,7 mHa. A kiugró C1 nélkül (C3–C9): MK 6,7 / 5,0 / 2,7; perzisztencia 4,6 / 5,0 / 2,3; átlag 4,9 / 3,7 / 2,1 mHa | A C1 után a gép elég stabil volt ahhoz, hogy a naiv jóslat a 0,735 Å-nél felérjen a modellel — a perzisztencia 4,6 mHa-je szinte tiszta lövészaj (√2 · 3 mHa). A naiv jóslatok a modell-létrába kerülnek (5.3); a modell igazi próbája egy változó, le nem futtatott áramkör (5.2) |
| E13 | Mennyit **ingadozik** blokkonként a közölt kiolvasási modell eltérése a gép kiolvasási hatásától? Helyettesítő: (nyers − TREX) − (modell kiolvasással − kiolvasás nélkül) | C1–C9 (0,735 / 1,5 / 2,0 Å): átlag +7,1 / +2,5 / +1,1 mHa, szórás 8,7 / 5,7 / 4,2; a két job lövészajának (4,3 / 3,5 / 2,5) levonása után ~7,6 / 4,5 / 3,4 mHa. A C1 nélkül a 0,735 Å-nél: átlag +5,0, ~4,4 mHa ingadozás | **Felső becslés** (a nyers és a TREX-job között órák teltek el, B10; a TREX sem tökéletes). A közölt kiolvasási modell hibája tehát nemcsak állandó torzítás, hanem blokkonként ~4 mHa-t ingadozik is — ez határozza meg a végpont szórását, bármelyik szinten mérjük (7. fejezet) |
| E14 | Mennyi eséllyel **indítható** a 2. szakasz, és mennyi eséllyel ad választ? Szimuláció: a közölt kiolvasási eltérés N(4,2…6,0; 3,0…4,4) mHa (E13), két nap alatti elmászás 0 / 0,8 / 2,5 / 4,2 mHa (0 / 0,1 / 0,3 / 0,5 százalékpont, E9), kalibrációs zaj 1,6 mHa (E6), kapumodell-eltérés N(0,6; 3,2) (B7, E7), H₂-lövészaj 3,0 mHa (E4); 9 felderítő érték, 6000 ismétlés | **A 0.3.0 szabálya** (energiaszintű végpont, 80%-os erő 3,0 mHa-re a szórás felső határával): indítható 6–31%, indul *és* a (0.3.0-beli) H12 igaz 2–13%. Ugyanez a szabály kiolvasási szintű végponttal: indítható 13–68%. **Pontossági szabállyal és kiolvasási szintű végponttal** (7. fejezet): indítható 54–98%, jellemzően 12–15 blokkal; a kiolvasási kérdés (H12a) igaz 24–73%, az energiaszintű (H12b) 11–50% — a legkisebb értékek a 0,5 százalékpontos elmászásnál, ahol a régi saját mátrix valóban nem jobb | A régi szabály nagy valószínűséggel akkor is „nem indítható”-t adott volna, ha a hatás a tervezési hatás kétszerese — a 7. fejezet ezért pontossági szabályra vált, és a végpont a kiolvasás szintjére kerül (5.5). A paraméterek durvák (E13 felső becslés), a számok csak nagyságrendet mutatnak |
| E15 | Beszámíthatók-e az 1. szakasz blokkjai a 2. szakasz próbájába („belső pilot”)? Szimuláció: nincs valódi hatás, a blokkszámot a 8 felderítő érték szórásából választjuk, és a 8 érték is a próbába kerül | az elsőfajú hiba 5% helyett 5,5–11% (a valódi szórástól függően; Wilcoxon és t-próba hasonlóan) | Nem számíthatók be — a terv eredeti döntése (6. fejezet) helyes, változatlan |

**A 2.0.0-hoz készült ellenőrzések (2026-12-09, a negyedik átnézés; kvóta nélkül).** Eldobható szkriptből; a K7
tesztelt változatba veszi át és újraszámolja.

| # | Ellenőrzés | Eredmény | Következmény |
|---|---|---|---|
| E16 | Mekkora eséllyel ad „egyenértékű” ítéletet egyetlen, rögzített N blokkos sorozat a Fázis 11 mércéjével (mindhárom geometrián a 90%-os intervallum ±3,0 mHa-en belül)? Szimuláció: az eltérés torzítása a Fázis 11 pontbecslése (+0,57 / +0,16 / −1,20 mHa, B7); szórása a H₂-lövészajból (E4), a saját mátrix zajából (E6, állapotonként 8192 lövés) és a kapu-rész valódi ingadozásából áll (2,8 / 3,1 / 1,3 mHa: a TREX-gép − kiolvasás nélküli modell eltérésének C1–C9 szórása a lövészaj levonása után); a geometriák függetlenek; 20 000 ismétlés | mindhárom geometria (zárójelben a 0,735 Å egyedül): N = 10: 9% (28%); 16: 43% (61%); **20: 63% (74%)**; **24: 76% (82%)**. N = 20-nál más feltevésekkel: torzítás nélkül 72%; kétszeres torzítással 15%; a 0,735 Å-nél +1,5 mHa többlettorzítással 20%; fele akkora kapu-ingadozással 87%, másfélszeressel 26%; kétszeres lövésszámmal 83% | Egy 20–24 blokkos sorozat ~60–75% eséllyel ad „egyenértékű” ítéletet, **ha** a Fázis 11 becslései igazak; ha a modell kapu- és koherenciarésze pontatlanabb, az esély kicsi — akkor az az eredmény. Tíz blokk kevés. A torzítás becslése maga is bizonytalan (kilenc blokkból, ±~1,4 mHa); a számok nagyságrendi tájékoztatások |
| E17 | Mennyi van ma (2026-12-09) a gördülő keretben? A blokkfájlok dátumaiból becsülve — nem élő lekérdezés | a C1–C4 használata kifutott; bent van a C5–C9 (5 × 39 s ≈ 195 s a 600-ból), amely 12-10, 12-14, 12-20, 12-22 és 12-24 után rendre kifut | A pilot (~69 s) bármikor befér; a januári sorozat üres keretről indul (9.2) |

**Újraszámolás tesztelt kóddal (K7, 2026-12-09).** A `scripts/heron_jit_power.py` a Fázis 11 blokkfájljaiból újraszámolta
az E3, E4, E7, E12, E13, E16 és E17 sort (`vqebd.heron_jit_power`; az eredmény:
[`design_checks.json`](../figures/data/f12/design_checks.json)). **Mind egyezik** a fenti számokkal a kerekítésen, illetve
a szimulációs zajon (±1 százalékpont) belül; két apró pontosítás: az E13-ban a C1 nélküli ingadozás 4,5 mHa (a táblázatban
~4,4), és az E17 a C8 TREX-jobját — amely a blokkfájlban hibásan 0 s-mal szerepel (TR-F11 14.3) — a többi blokk
24 s-ával számolja. Az E16 a pilotban **mért** zajjal (H₂-lövészaj 3,2 / 2,8 / 1,9 mHa; az összevont saját mátrix zaja
1,3 / 0,6 / 0,6 mHa) is lefutott: az „egyenértékű” ítélet esélye 24 blokkal **~73%** (a fenti 76% helyett), 20 blokkal
~58% — ha a Fázis 11 becslései igazak. Az E5, E6, E9 és E10 tesztelt megfelelői a zárt hurkú tesztek és az elemzés
kalibrációszaj-becslése; az E8, E14 és E15 az elvetett kétszakaszos elrendezéshez készült, a 2.0.0 terv nem épít rájuk,
ezeket nem számoltuk újra.

---

## 4. Az irány megvitatása

*A 4.1–4.5 a terv korábbi változatainak története. A bennük lévő fejezet- és eredményhivatkozások (például 5.5,
7. fejezet, F9–F10, H12a / H12b, 1. és 2. szakasz) az akkori változatra vonatkoznak (1.0.0: git `e46c8e5`). A
jelenlegi tervet a 4.6 és az 5–14. fejezet írja le.*

### 4.1 Az első változat (0.1.0) és a bírálata

**Az első változat:** saját kiolvasási mátrix ugyanabban a jobban; két megerősítő kérdés (jobb-e a saját mátrixos modell a
közöltnél; ±3,0 mHa-en belül van-e az átlagos eltérés); 1 pilot + 20 blokk, ~6 hét, ~564 QPU-s.

**A bírálat** (AiaszAI, két kör; MI-modellek válaszai) és amit belőle elfogadtunk:

| # | Kifogás | Értékelés | Mi lett belőle |
|---|---|---|---|
| 1 | **A „jobb-e” kérdés szinte magától értetődő:** ha a modellhiba nagy része kiolvasás, és azt ugyanabban a jobban mérjük, a javulás konstrukcióból adódik | **jogos** — a 0.1.0 is jelezte („részben magától értetődő”), de nem vonta le a következtetést | az egyidejű saját mátrixos modell csak leíró; a megerősítő kérdés **időbeli előrejelzés** (8. fejezet) |
| 2 | **A ±3,0 mHa-es egyenértékűségi próba alultervezett:** saját becslésünk szerint 20 blokkal is 35–90% az esély | **jogos** | nem marad megerősítő kérdés; leíróan közöljük |
| 3 | **A blokkok közti szórást nem ismerjük,** mégis hat hétre köteleznénk el magunkat | **jogos** (E7, E8) | **felderítő szakasz** előbb, döntési ponttal (6–7. fejezet) |
| 4 | Olcsó kiegészítések ugyanabban a jobban sokkal többet adnának: tükör-áramkör, Hartree–Fock-referencia, koherencia-próba, minden bitstring mentése | **jogos**; a tükör-áramkört helyi számítással ellenőriztük (E10) | bekerültek a blokkba (5.2) |
| 5 | A tükör-áramkör a koherens hibák egy részét kioltja, ezért a modell javára torzíthat | elfogadva (ismert tulajdonság; a projektben nem mértük) | a tükör-áramkör **diagnosztika**, nem végpont |
| 6 | A blokkszámot ne a felderítő szórás pontbecsléséből, hanem annak felső konfidenciahatárából számoljuk, előre rögzített képlettel és plafonnal | **jogos** | 7. fejezet |
| 7 | 6 felderítő blokk kevés a szórás becsléséhez; legalább 8–10 kell | **jogos** (8 blokknál a szórás 80%-os felső határa ~1,35-szöröse a becslésnek, 6-nál ~1,46-szorosa) | 8 blokk (a 0.4.0-ban 10, 9 kétnapos értékkel) |
| 8 | Az előrejelzést minden job **előtt** fájlba kell írni és commitolni | **jogos** | 8.2 |
| 9 | Érdemesebb lenne hibaenyhítéseket összehasonlítani azonos lövésköltségen (saját mátrix ↔ TREX ↔ ZNE), 4–6 qubiten is | **nem vettük át fő iránynak** (4.2, C) — a második körben a bíráló is a zajmodell-validálást tartotta értékesebbnek | tartalék irány, ha a megerősítő szakasz nem indítható |
| 10 | A legszűkösebb erőforrás nem a QPU-idő, hanem a külső (emberi) visszajelzés | **jogos**; a Fázis 11 R6 javaslata (emberi statisztikus) sem teljesült | párhuzamos, QPU nélküli sáv (13. fejezet) |

### 4.2 A megfontolt irányok

| | Irány | Mellette | Ellene | Döntés |
|---|---|---|---|---|
| **A** | **Kétszakaszos terv:** felderítő hibaköltségvetés saját kiolvasási kalibrációval → előrejelzési próba | a Fázis 11 előre kimondott következő lépése (B12); a legerősebb bizonyíték (B1–B7) erre mutat; a megerősítő kérdés valódi előrejelzés; a kötelezettség először csak ~3 hét; a második, a tervet nem ismerő iránykeresés is a saját kiolvasási kalibrációt rangsorolta elsőnek (4.3) | két qubiten nincs QPU-megtakarítás — az érték diagnosztikai és módszertani | **javasolt** |
| B | Az első változat: egyidejű saját mátrix, 20 megerősítő blokk | egyszerű | a 4.1 1–3. kifogása | elvetve |
| C | Hibaenyhítések összehasonlítása azonos lövésköltségen | relatív összevetés, robusztus az elmászásra; gyakorlati kérdés | a projekt saját áttekintése szerint a hibaenyhítések hardveres összehasonlítása ismert terület, a zajmodell-validálás látszott nyitottnak ([`10_literature_positioning.md`](../10_literature_positioning.md) 3. és 6.); két qubiten a kiolvasás dominál, az eredmény előre sejthető; 4–6 qubites UCCSD-nél a saját zajos szimulációnk mélységi falat mutatott (LiH (2e,3o): +466 mHa) | tartalék |
| D | Skálázás 4–8 qubitre (ahol a modell tényleg megtakarítana) | ez lenne a gyakorlati haszon | korai: két qubiten sem értjük az eltérést; egyszerre túl sok új változó | későbbi fázis, ha az A után a modell kapu- és koherenciarésze megbízhatónak látszik |
| E | Teljes saját karakterizálás az IBM-oktatóanyag szerint (kiolvasás, T1, T2, randomizált benchmarking) | minden bemenet saját | új környezet (Qiskit ≥ 2.0, a rögzített lock megbontása); ha minden egyszerre változik, nem tudjuk, mi segített | elvetve; a koherencia-próba (5.2) ennek olcsó töredéke |
| F | A gép időbeli stabilitása önálló eredményként | biztosan lesz mérési eredmény | önmagában kevés | **az A része** (6. fejezet, F3) |
| G | Replikáció másik qubitpáron vagy eszközön | az általánosíthatóság egyetlen útja | a Fázis 11 szabálya szerint új tanulmány; előbb egy páron értsük meg | későbbi fázis |
| H | A mérés szüneteltetése, a negatív eredmény megírása és külső visszajelzés | 0 QPU-s; a legnagyobb hiányt pótolja | a mérést nem helyettesíti | **párhuzamos sáv** (13. fejezet) |
| I | A zajmodell **rangsorolási** képessége: megjósolja-e legalább a qubitpárok (vagy beállítások) sorrendjét a H₂-energiahibára *(a második iránykeresés új javaslata, 4.3)* | olcsó (néhány pár, egy geometria); az „egy qubitpár” korlátot is érinti; mindkét kimenetel közölhető | a kalibráció-alapú qubit- és elrendezésválasztás ismert terület (4.4); ha a párok kiolvasási hibája nagyon eltér, a sorrend magától értetődő, ha kevéssé, a blokkok közti szórás (E7) mellett eldönthetetlen; több pár a Fázis 11 szabálya szerint új tanulmány | tartalék; az 5.4 előtanulmány megmutatja, van-e a párok között elég nagy és tartós különbség |
| J | Többqubites kiolvasási felmérés minden blokkban (közölt ↔ mért kiolvasási hiba 12–16 qubiten, ~+1,3 s blokkonként) | a kiolvasási részre enyhítené az „egy qubitpár” korlátot | sok qubit egyidejű kiolvasása más körülmény, mint a pár mérése (áthallás); a fő kérdéshez nem kell; a blokk már így is széles (4.3) | **nem kerül az 1. szakaszba**; a közölt adatokról az 5.4 ad ingyenes képet |
| K | A hardveren futó (zárt hurkú) optimalizálás | a VQE „igazi” formája | 15–18 órás sorban állás és 600 s-os keret mellett kivitelezhetetlen; a QPU-optimalizálót a Fázis 11 óta nem használjuk | elvetve |

*A 2.0.0-ban a B irány módosított változata lett a terv (4.6): a kétszakaszos szerkezet megszűnt, az A tartalma
(hibaköltségvetés, a kalibráció érvényességi ideje) leíró eredményként megmaradt (6. fejezet).*

### 4.3 A második iránykeresés (2026-11-28)

**Miért és hogyan.** Az első megvitatásban az AiaszAI a kész tervet bírálta — egy bíráló pedig hajlamos abból kiindulni,
amit elé tesznek. A szerző kérésére ezért az iránykeresést megismételtük úgy, hogy az első két futás **csak a projekt
állapotát** kapta meg (eredmények, keret, korlátok), ezt a tervet nem.

| Futás | Mit kapott | Mit kértünk |
|---|---|---|
| 1 | csak a projekt állapotát | három független javaslattevő három-három iránya, majd összehasonlítás, rangsor és egyetlen ajánlás |
| 2 | csak a projekt állapotát | szigorú bíráló szerepében: melyik egy kísérletet látná a legszívesebben, és mi lenne időpazarlás |
| 3 | a jelenlegi tervet és az új ötleteket | visszaegyeztető bírálat |

**Amit a terv ismerete nélkül javasoltak (1–2. futás):**

| Javaslat | Ki javasolta | Viszonya a tervhez |
|---|---|---|
| Saját, futás előtti kiolvasási kalibráció | három javaslattevőből kettő első helyen (az egyik aszimmetrikus enyhítő mátrixként); az összesítő is ezt rangsorolta elsőnek | **ez a terv iránya** (4.2 A). A javasolt változat azonban az egyidejű mátrix ±3,0 mHa-es próbája volt — az, amelyet a 4.1 1–2. kifogása miatt már elvetettünk; az alulméretezettség veszélyét az összesítő maga is jelezte |
| A zajmodell rangsorolási képessége (qubitpárok, beállítások) | két javaslattevő (az egyiknél fő javaslat) | új ötlet; tartalék (4.2 I) |
| LiH (4 qubit) hardveren, ZNE és TREX együtt | egy javaslattevő, harmadik helyen | 4.2 D — későbbi fázis |
| ZNE ↔ TREX összehasonlítás hardveren | a bíráló szerepű futás | 4.2 C — tartalék |
| Közlés, benchmark-adatbázis, szakértői visszajelzés | egy javaslattevő; az összesítő és a bíráló szerint **ez legyen előbb** | 13. fejezet; a kezdés időpontja a szerző döntése (9.2, 14. fejezet) |
| A hardveren futó optimalizálás | egy javaslattevő, utolsó helyen; a többi kifejezetten ellenezte | elvetve (4.2 K) |

**Az összesítő ajánlása (1. futás):** új QPU-kísérlet előtt legyen erőelemzés a meglévő adatból, rögzített legkisebb
kimutatandó hatás és emberi szakértői átnézés; ha az erőelemzés szerint a hatás kimutatható, a saját kiolvasási
kalibráció a következő lépés. Az erőelemzést a 3. fejezet (E7, E8) és a 7. fejezet már tartalmazza, és éppen azt mutatta,
hogy a szórás nem ismert elég pontosan — ezért **felderítő** az 1. szakasz, és ezért van előre rögzített döntési pont.

**A visszaegyeztető kör (3. futás) megállapításai:**

| # | Megállapítás | Értékelés | Mi lett belőle |
|---|---|---|---|
| 1 | A blokk sok elemet zsúfol össze, és nincs megmutatva, melyik mennyi bizonytalanságot csökkent | **jogos** | lövés- és bizonytalansági költségvetés (5.2) |
| 2 | A döntési szabály számítása nincs elég pontosan megadva (a szórás képlete, mely blokkok számítanak, hiányos jobok, több geometria) | **részben jogos** (a geometria és a kizárás rögzítve volt; a képlet és a hiányzó blokk esete nem) | 7. fejezet, 7–8. pont |
| 3 | Az újdonságot szűkebben kell megfogalmazni | **jogos** | 4.4 |
| 4 | Többqubites kiolvasási felmérés: az áthallás miatt több zajt hoz, mint információt; a fő kérdéshez nem kell | elfogadva | nem kerül be (4.2 J) |
| 5 | A rangsor-irány mint fő irány elvetése | egyetértettek | tartalék (4.2 I) |
| 6 | A történeti kalibrációs adatok elemzése hasznos az elmászás időskálájához, de a célpár egyidejű mérését nem helyettesíti | elfogadva | 5.4 |
| 7 | Bayes-faktoros megállási szabály a mostani helyett | **nem vettük át** — a futás összesítője maga is szükségtelennek ítélte; a 7. fejezet szabálya előre rögzített | — |
| 8 | „Ne várj emberi visszajelzésre” (a 3. futás két részválasza) ↔ „előbb emberi átnézés” (az 1. futás összesítője, a 2. futás) | **egymásnak ellentmondó tanácsok** | a szerző döntése; javaslat: korlátos várakozás (9.2, 14. fejezet) |

**A válaszok minőségéről.** A 3. futás két részválasza félreolvasta a tervet: azt hitte, a saját kiolvasási mátrix csak
6–10 órával a mérés után készül, és erre építette a fő kifogását; a futás összesítője ezt maga helyesbítette. A javaslatok
QPU-becslései (például 130 s nyolc blokkra, vagy 3000 s) nem a mi költségadatunkból (E3) származnak, és részben a keretet
is meghaladják; nem használtuk fel őket. A 2. futás válasza több értelmetlen szót tartalmazott. Mindez megerősíti: ezek
**MI-kimenetek**, a tartalmukat egyenként kellett mérlegelni, és emberi szakértői véleményt nem pótolnak.

### 4.4 Szakirodalmi ellenőrzés: mi ismert, és mi marad a terv saját kérdése

A második iránykeresés ötleteihez 2026-11-28-án célzott, **nem szisztematikus** keresést végeztünk. Az MI a művek
kivonatát és nyilvános HTML-változatát olvasta (a második műnél csak a kivonatot és a keresőtalálat összefoglalóját);
**ember nem olvasta el őket** — a
[`10_literature_positioning.md`](../10_literature_positioning.md) fenntartásai itt is érvényesek.

| Mű | Mit állít (a kivonat és a HTML-változat szerint) | Következmény a tervre |
|---|---|---|
| Wilson, Singh, Mueller (2020): *Just-in-time Quantum Circuit Transpilation Reduces Noise*, [arXiv:2005.12820](https://arxiv.org/abs/2005.12820) | Régebbi IBM-eszközökön (Almaden, Paris) a közvetlenül a futás előtt mért kiolvasási és kétqubites kapuhibákból jobb qubit-leképezés adódott, mint a napi kalibrációból; a kalibráció utáni elmászást is leírja. Zajmodellt nem épít, a hardver viselkedését nem jósolja | Az, hogy **a friss saját mérés többet ér a napi kalibrációnál, nem új** — a terv ezt nem állíthatja saját eredményként |
| Nation, Treinish (2023): *Suppressing Quantum Circuit Errors Due to System Variability*, PRX Quantum 4, 010327, [arXiv:2209.15512](https://arxiv.org/abs/2209.15512) | Kalibrációs adatból számolt költségfüggvénnyel rangsorol qubit-elrendezéseket (mapomatic); jelzi, hogy a kalibrációs adat a valós teljesítményt nem fogja meg teljesen | A rangsor-irány (4.2 I) **ismert területre** esne |
| `[bautra2026]` (már a projekt irodalomjegyzékében): *Evaluating Calibration-Based Digital Twins for IBM Quantum Hardware Simulation*, [arXiv:2603.14607](https://arxiv.org/abs/2603.14607) | Kalibrációból épített „digitális ikreket” vet össze hardverrel (`ibm_brisbane`, `ibm_sherbrooke`), véletlen ötqubites áramkörök kimeneteloszlásán; a jobokat az elmászás csökkentésére kötegelve futtatja, de a kalibráció korát változóként nem elemzi, a kiolvasást külön nem vizsgálja | Más feladat és mérőszám; a kalibráció kora és a kiolvasás szerepe ott nem vizsgált kérdés |

**A terv kérdése szűkebben megfogalmazva.** Nem azt vizsgáljuk, hogy a saját mérés általában jobb-e a közöltnél, hanem
ezt: *egy Heron r2 eszköz egy rögzített qubitpárján, a H₂ VQE-energiahibáján, a job előtt rögzített előrejelzéssel*
(a) a hardveres energiahiba mekkora része kiolvasás, és mekkora kapu- és koherenciahiba, a modell megfelelő részéhez
képest; (b) meddig marad érvényes egy saját kiolvasási mátrix (másodpercek, órák, napok); (c) egy két nappal korábbi
saját mátrix jobb előrejelzést ad-e, mint a közölt kalibráció. Ez **benchmark- és validálási tanulmány**, nem új módszer.
Hogy ezek a kérdések valóban nyitottak-e, azt ez a keresés nem bizonyítja; a publikálás előtti szisztematikus keresés és
emberi megerősítés (`10_literature_positioning.md` 6.) továbbra is kötelező.

### 4.5 A harmadik átnézés (2026-12-01)

**Miért és hogyan.** A szerző kérésére a 0.3.0 változatot újra átnéztük: megfelel-e a kutatás folytatására, és hogyan
legyen az eredménynek további haszna és feldolgozhatósága. Az átnézést a tervet író MI (Claude) végezte, új
munkamenetben — **ez nem független ellenőrzés**. Ezért a megállapításokat számokra építettük: a Fázis 11 blokkfájljaiból
számoltunk (E12, E13), és a döntési szabályt szimuláltuk (E14, E15). A szerző ezután kérte, hogy a javaslatok alapján,
átgondolva dolgozzuk át a tervet. Az átdolgozás közben az átnézés egyik saját becslése is módosult: az első, durvább
szimuláció szerint a kiolvasási szintű végpont 8 blokkal annyit érne, mint az energiaszintű 16-tal; a Fázis 11-ből vett
paraméterekkel (E13) ez túl optimistának bizonyult, és kiderült, hogy a fő gond a döntési szabály (1. sor).

| # | Megállapítás | Alap | Mi lett belőle |
|---|---|---|---|
| 1 | **A 7. fejezet szabálya szinte biztosan „nem indítható”-t ad,** akkor is, ha a valódi hatás a tervezési hatás kétszerese: a 80%-os erő a 3,0 mHa-es hatásra *és* a szórás felső határa együtt jellemzően 25–55 blokkot kívánna, a plafon 20 | E13, E14 | **pontossági szabály:** a blokkszám a hatás ±3,0 mHa pontosságú becsléséhez kell (7. fejezet); a régi szabály alternatíva marad (14. fejezet, 6. kérdés) |
| 2 | **Az energiaszintű végpont a legzajosabb úton méri a kérdést:** a H₂-mérés lövészaja (~3 mHa) és a kapuzaj ingadozása mindkét abszolút eltérésbe belekerül, és nem esik ki | E4, E7, E14 | **elsődleges végpont a kiolvasás szintjén** (5.5); az energiaszintű kérdés rögzített sorrendben másodikként megmarad (8.1, H12b), mert az nem körkörös (R18) |
| 3 | **A megerősítő kérdés ellenfele gyenge:** a Fázis 11 szimmetrikus modellje (MK) nem használja a közölt adatban meglévő aszimmetriát | B5, B6 | a viszonyítási alap az **MKa**; az MK leíró, a folytonosság kedvéért (5.3, 8.1) |
| 4 | **Hiányzik a naiv viszonyítási alap;** a Fázis 11-ben az „előző blokk értéke” nagyjából olyan jó volt, mint a közölt modell | E12, B13 | naiv jóslatok a modell-létrában (5.3); blokkonként **változó ellenőrző áramkör**, ahol naiv jóslat nincs (5.2, F10) |
| 5 | Az előrejelzések commitolása csak a 2. szakaszban volt kötelező, pedig a kód úgyis elkészül | 8.2 | **már az 1. szakaszban is** (6. fejezet): a felderítő adat is valódi, időbélyeges előrejelzés lesz |
| 6 | **A feldolgozhatóság nincs megtervezve:** a Fázis 11 blokkfájljainak sincs leírt sémája (a [`04_data_schema.md`](../04_data_schema.md) csak az SQLite-táblát írja le), a futtatott áramkörök nincsenek mentve, a jegyzőkönyvek csak magyarul vannak | a repó | **adatcsomag** (5.6, K10–K11); az angol összefoglaló a 12.A elejére kerül (13. fejezet) |
| 7 | A pilot és a sorozat összekötése kétnapos ütemben szoros keretet és ünnepi blokkokat hozna | E11 | a pilot a 12.A után, decemberben; a sorozat 2027 januárjában, amikor a Fázis 11 használata már kifutott (9.2) |
| 8 | Az 1. szakasz blokkjai ne számítsanak bele a 2. szakasz próbájába | E15 | megerősítve, változatlan |

**Ami nem változott:** a kétszakaszos felépítés; az eszköz, a qubitpár, a geometriák és a lövésszám; a Wilcoxon-próba;
a 3,0 mHa mint a tervezés léptéke; a 20 blokkos plafon; minden hardveres szabály (blokkonkénti jóváhagyás, szárazfutás,
80%-os kapu).

### 4.6 A negyedik átnézés és a szerző döntése (2026-12-09)

**Miért és hogyan.** A szerző a jóváhagyott 1.0.0 tervről azt kérte: vizsgáljuk meg alaposan, van-e benne hiba, és
gondoljuk át, hogyan érdemes továbbhaladni úgy, hogy a leghasznosabb, legkézzelfoghatóbb irányt kövessük. Emlékeztetett
az alapötletre is: ne a közzétett mérési adatokból dolgozzunk, hanem magunk mérjünk, mielőtt a kísérletet ráfuttatjuk.
Az átnézést ismét a tervet író MI végezte (**nem független**); a megállapításokat a terv szövegére és egy újabb
szimulációra (E16) építette.

| # | Megállapítás | Mi lett belőle |
|---|---|---|
| 1 | **Az 1.0.0 elsődleges kérdése (H12a) nem használta a H₂-mérést:** csak kiolvasási mátrixokat hasonlított össze, a válaszához a négy kalibráló áramkör is elég lett volna — miközben a blokk lövéseinek 45%-a a H₂-mérésre ment. Ezt a 0.4.0 átdolgozás (4.5) hozta be; a kérdés elvált a kutatás tárgyától (megjósolja-e a modell a gép energiahibáját) | a fő kérdés mércéje újra a gép mért energiája (8. fejezet) |
| 2 | **A szerző ötlete csak leíró eredmény volt:** a futás előtt mért mátrixot a terv nem tesztelte, csak a két nappal korábbit. Ez a 4.1/1 kifogásból következett („az egyidejű mérés javulása magától értetődő”), de az a kifogás csak a „jobb-e a közölt modellnél” kérdésre igaz. Hogy a modell így **±3 mHa-en belül** eltalálja-e a gépet, az nem magától értetődő: ehhez a kapu- és koherenciarésznek is jónak kell lennie | **H12:** a futás előtti saját méréssel a modell megfelel-e a Fázis 11 mércéjének (8. fejezet) |
| 3 | **Hetekig tartó kódolás előzte volna meg az első mérést:** minden kód (K1–K11) és a befagyasztás a pilot elé került, miközben a legtöbb bizonytalanságot egyetlen ~30 másodperces job eldönti | a pilot minimális kóddal, a befagyasztás a pilot **után** (5.5, 11. fejezet) |
| 4 | **A két szakasz eldobta az első tíz blokkot a próbából** (E15 miatt helyesen — de ez 20–40 nap többletet jelentett) | egy rögzített méretű sorozat, minden blokk számít; a vak elköteleződés ellen csak szórást néző megállási szabály a 10. blokk után (7. fejezet) |
| 5 | Kisebbek: a modell a mérés előtti és utáni kalibrációt összevonta (nem szigorúan „előtte mért”); a koherencia-próba késleltetése is QPU-idő; a H12b a H12a-tól függött | a modell bemenete csak a mérés **előtti** kalibráció (5.3); a blokk egyszerűbb (5.2) |

**A szerző kérdése: legyen-e ez önálló kutatás?** A szerző felvetette, hogy mivel a `v1.1.0` már ki van adva, érdemes-e az
egészet új kutatásként kezelni. Tudományos értelemben a Fázis 12 új tanulmány (saját kérdés, saját befagyasztott
protokoll, saját adatkönyvtár és jegyzőkönyv). Külön repó mellett az önálló megjelenés, ellene az szólt, hogy a fő
eredmény egy összehasonlítás a Fázis 11-gyel (ugyanaz a kód, modell és adat kell hozzá), és hogy a futtató, a kvótakapu, a
konténer és a tesztek mind megvannak. **A szerző döntése (2026-12-09): a meglévő repó, `v1.2.0` kiadásként;** az adat külön
Zenodo-rekordot kap (5.6). Önálló repóról vagy cikkről a mérések után is lehet dönteni.

**A szerző döntése a menetről (2026-12-09): az egyszerűsített terv** — pilot előbb, minimális kóddal; utána egyetlen
sorozat arra a kérdésre, hogy a futás előtt mért saját kiolvasással a modell ±3 mHa-en belül megjósolja-e a gépet.

**Viszony a korábbi változatokhoz — nyíltan.** A 2.0.0 a legelső változat (0.1.0, a 4.2 táblázat B iránya) magjához tér
vissza: saját mátrix ugyanabból a jobból, egyetlen sorozat, ±3,0 mHa-es egyenértékűség. A közben felhozott kifogásokra így
felel:

| A 4.1 kifogása | A 2.0.0 válasza |
|---|---|
| 1. A „jobb-e a közölt modellnél” kérdés magától értetődő | elfogadva: ez **nem** megerősítő kérdés, csak leíró (F2). A megerősítő kérdés az abszolút mérce (±3,0 mHa), amely nem következik a konstrukcióból |
| 2. A ±3,0 mHa-es próba alultervezett (20 blokkal 35–90%) | számszerűsítve (E16): 20 blokkal ~63%, 24 blokkal ~76%, ha a Fázis 11 becslései igazak. Ezt **tudatosan vállaljuk**: a korábbi változatok kérdéseinek esélye sem volt jobb (E14: 24–73%, ill. 11–50%), a kérdésük viszont kevésbé volt kézzelfogható. A fő szám és az intervalluma az ítélettől függetlenül közölhető |
| 3. A blokkok közti szórást nem ismerjük, mégis hat hétre köteleznénk el magunkat | megállási szabály a 10. blokk után, amely csak a szórást nézi (7. fejezet); a pilot előbb fut |
| 4–8. Gazdagabb blokk, bitstringek, előre rögzítés | megmaradt: tükör-áramkör, koherencia-próba, minden bitstring, a job előtt commitolt előrejelzés-fájl (5.2, 8.2) |

**Ami a korábbi változatokból megmarad:** a naiv jóslatok (E12), az MKa mint a közölt adat legjobb felhasználása, az
adatcsomag (5.6), a történeti előtanulmány (5.4), az angol összefoglaló és az emberi visszajelzés kérése (13. fejezet).
**Ami kimarad:** a kétszakaszos szerkezet, a kiolvasási szintű végpont mint megerősítő kérdés (leíróként az F4 része), a
változó ellenőrző áramkör és a kalibráló mini-jobok — az utóbbi kettő egy későbbi fázis jelöltje (a modell kiterjesztése
korábban nem futtatott áramkörre, másik qubitpárra).

---

## 5. A mérés felépítése

### 5.1 Mi marad a Fázis 11-ből, és mi változik

| Változatlan | Változik |
|---|---|
| eszköz: `ibm_kingston`; fix fizikai qubitpár: **[1, 2]** | a hardveres mérés a **Samplerrel** fut (bitstringek), az energiát magunk számoljuk |
| molekula és geometriák: H₂, R ∈ {0,735; 1,5; 2,0} Å; ugyanaz az ansatz és θ\* | egy blokk = **egyetlen job** (eddig kettő); a blokkokban nincs TREX-job |
| 8192 lövés H₂-mérőáramkörönként; ugyanaz a transzpilálás (3-as szint, rögzített seed) | saját kiolvasási kalibráció a jobon belül, a H₂-mérés előtt és után; rövid diagnosztika |
| a blokk a statisztikai egység; a mérce: geometriánként 90%-os intervallum, δ = 3,0 mHa | a modell kiolvasási bemenete **saját mérés**; a kapu- és koherenciarész közölt adat marad |
| 80%-os kvótaszabály, élő `usage()` kapu, `--dry-run`, blokkonkénti külön szerzői jóváhagyás, nincs automatikus futtatás, nincs QPU-optimalizáló | a közölt kalibráció frissülésére **nem várunk** (az életkort rögzítjük) |
| a közölt kalibrációból épített modell (MK) mint viszonyítási alap | 24 blokk a Fázis 11 8 blokkja helyett; megállási szabály a 10. blokk után |

### 5.2 Egy blokk tartalma (egyetlen Sampler-job, a PUB-ok ebben a sorrendben)

| # | Tartalom | Áramkör | Lövés | Mire jó |
|---|---|---|---|---|
| 1 | **Kiolvasási kalibráció a mérés előtt:** a pár négy alapállapota (\|00⟩, \|01⟩, \|10⟩, \|11⟩), mindkét qubit egyszerre kiolvasva | 4 | 4 × 8192 | **a modell bemenete:** a pár teljes 4 × 4-es kiolvasási mátrixa, másodpercekkel a H₂-mérés előtt |
| 2 | **H₂-mérés:** geometriánként a θ\*-beli ansatz Z-bázisban (IZ, ZI, ZZ), majd X-bázisban (XX) | 6 | 6 × 8192 | a nyers energia és a Pauli-tagonkénti értékek |
| 3 | **Tükör-áramkör:** a 0,735 Å-es ansatz és az inverze egymás után, Z-bázisban | 1 | 4096 | a kapu- és koherenciazaj közvetlen, a közölt adatoktól független jelzése (E10) |
| 4 | **Koherencia-próba:** egy Hahn-echo-pont és egy T1-pont, mindkét qubiten egyszerre | 2 | 2 × 2048 | hihető-e a közölt T1/T2 a mérés idején (B8) |
| 5 | **Kiolvasási kalibráció a mérés után:** mint az 1. | 4 | 4 × 2048 | változott-e a kiolvasás a job ~30 másodperce alatt |
| | **Összesen** | 17 | **98 304** | ~30 QPU-s (a késleltetések miatt néhány tized másodperccel több) |

- **Beállítások:** twirling (kapu és mérés) és dinamikus szétcsatolás kikapcsolva, enyhítés nincs (E2); explicit, a
  blokkfájlba mentve.
- **Sorrend:** a geometriák sorrendje blokkonként váltakozik (a páratlan blokkok: növekvő R; a párosak: csökkenő); egy
  geometrián belül a Z-bázis az első.
- **A mérőáramkörök:** a Fázis 11 ISA-áramkörére (ugyanaz a transzpilálás, [1, 2] pár) kerül rá a bázisváltás (az ISA
  kapukészletében) és a kiolvasás, így az ansatz kapusorozata a Fázis 11-ével azonos. A kalibráló áramkörök közvetlenül az
  [1, 2] fizikai qubitekre épülnek. A tükör-áramkörben az ansatz és az inverze között határoló (`barrier`) áll, hogy a
  transzpiler ne egyszerűsítse ki a kettőt. A logikai qubit → fizikai qubit → klasszikus bit hozzárendelést a blokkfájl
  rögzíti.
- **Beépített önellenőrzés:** mind a nyolc kalibráló áramkörnél a leggyakoribb bitstringnek az előkészített állapotnak
  kell lennie. Ha nem az, az kódhiba vagy elcserélt hozzárendelés jele: a sorozat megáll, a hibát ki kell vizsgálni; a
  gép − modell eltérésre ez a szabály nem néz rá.
- **Mentés:** minden áramkör nyers bitstring-gyakorisága és lövésenkénti eredménye (a Sampler `BitArray`-je változatlanul;
  hogy a lövések sorrendje az időrend-e, a szolgáltató nem dokumentálja, ezért elemzést nem ígérünk rá), a végrehajtási
  időszakaszok (`execution_spans`), a job időbélyegei és QPU-ideje, a közölt kalibráció pillanatképe a job előtt és után
  (`refresh=True`, az irányonkénti `prob_meas0_prep1` / `prob_meas1_prep0` értékekkel) és az életkora, a futtatott áramkörök
  kivonata (SHA-256) és a job előtt commitolt előrejelzés-fájl commit-azonosítója (8.2). A formátumot az 5.6 írja le.

**Lövésköltségvetés** (előzetes számok; a pontos lövésszámokat a pilot mért költsége alapján a befagyasztás rögzíti, 8.4):

| Elem | A blokk lövéseiből | Mit ad |
|---|---|---|
| Kalibráció a mérés előtt (állapotonként 8192) | 33% | a modell kalibrációs zaja ~1,6 / 0,7 / 0,7 mHa (E6) — a H₂-mérés lövészaja alatt marad |
| H₂-mérés | 50% | a nyers energia lövészaja 2,99 / 2,42 / 1,67 mHa (E4), a Fázis 11-ével azonos |
| Tükör-áramkör | 4% | a visszatérési hiány standard hibája ~0,17 százalékpont; a kétszeres kapuzaj ≥ 4 standard hibányi jel (E10) |
| Koherencia-próba | 4% | egy B8-szerű hibás közölt T2 (22 µs a 120–300 µs helyett) egy 20 µs-os echo-ponton ~0,70-es visszatérést jelentene a ~0,92–0,97 helyett, ~0,01-es standard hiba mellett *(analitikus becslés; a késleltetéseket a 12.A rögzíti)* |
| Kalibráció a mérés után (állapotonként 2048) | 8% | mátrixelemenként ~0,27 százalékpont standard hiba egy blokkban; a 24 blokk átlagában ~0,06 százalékpont |

**Amit megfontoltunk, és nem került be.** A 0,735 Å-es H₂-mérés kétszeres lövésszáma a próba esélyét javítaná (E16), de
~5 s-mal növelné a blokkot, és így a 2 napos ütem nem férne a 80%-os kvótaszabály alá; ugyanezt a javulást négy további
blokk adja (7. fejezet). A változó ellenőrző áramkör és a kalibráló mini-jobok (1.0.0) kimaradtak (4.6).

### 5.3 A modellek

A rövidítésekben **K** = közölt, **S** = saját. Mindegyik ugyanazzal a hardveres számmal áll szemben, blokkonként.

| Modell | Kiolvasás | Jellege |
|---|---|---|
| **MS-előtte** | saját 4 × 4-es mátrix ugyanannak a jobnak a 8192 lövéses (`cal_before`) kalibrációjából | leíró *(a 2.0.0-ban a H12 modellje volt; a pilot után a 8.4 szabálya szerint az MS-együtt lépett a helyére — 5.7)* |
| **MK** | közölt, szimmetrikus (átlagos `readout_error`) — a Fázis 11 modellje | viszonyítási alap, leíró; a job előtt kiszámítható |
| **MKa** | közölt, aszimmetrikus (0→1 és 1→0 külön), a két qubit mátrixának szorzata | leíró: a közölt adat legjobb felhasználása; a job előtt kiszámítható |
| **MS-együtt** | saját mátrix ugyanannak a jobnak a két kalibrációjából (`cal_before` + `cal_after`), az összevont gyakoriságokból | **a H12 modellje** (8. fejezet; a 2.1.0-tól, a 8.4 szabálya szerint) |
| **MSf** | saját, qubitenkénti mátrixok szorzata (korreláció nélkül), a mérés előtti kalibrációból | leíró: számít-e a két qubit kiolvasásának korrelációja |
| **MS-k** | saját mátrix a k-val korábbi blokkból (2k nappal korábbi) | leíró: meddig érvényes egy saját kalibráció (F4) |
| **MS-fix** | mint az MS-előtte, de a kapu- és koherenciarész rögzített (a sorozat előtti napé) | leíró érzékenységi változat (B8, B9) |
| **N-előző, N-átlag** | — | naiv jóslat: a gép előző blokkbeli, ill. eddigi átlagos nyers hibája (E12); leíró |

- **A kapu- és koherenciarész** minden modellben közölt adat: a **beküldés előtti** pillanatkép (`refresh=True`). Ebből a
  job előtt kiszámítható a mérőáramkörök kiolvasás előtti kimeneti eloszlása; ez az előrejelzés-fájlba kerül (8.2). Leíró
  változatként a job futásának kezdetekor (`running`) érvényes közölt kalibrációval is számolunk (a történeti
  lekérdezésből; a Fázis 11-ben ez mind a kilenc blokknál 0,00 mHa eltéréssel adta vissza a modellt, TR-F11 21.1).
- **Számítás:** a modellek **egzakt** (mintavétel nélküli) számítások: a kapuzajt tartalmazó, kiolvasási hiba nélküli
  zajmodellből (`NoiseModel.from_backend(…, readout_error=False)`, sűrűségmátrix-szimuláció) kapott kimeneti
  valószínűségekre alkalmazzuk a kiolvasási mátrixot, és ebből számoljuk az energiát; a bázisváltó kapuk a modellben is
  zajosak. Az MK egzakt változatát a 12.A-ban összevetjük a Fázis 11 mintavételes útvonalával (AC-12.1). A **hardveres
  energia** a mért gyakoriságokból ugyanazzal a képlettel adódik (II, IZ, ZI, ZZ, XX). A saját mátrix inverzével a mérés
  **enyhíthető** is; ez választja szét a gép hibáját kiolvasási és kapu- + koherenciarészre (F3).
- **Miért csak a mérés előtti kalibráció a H12 modelljében:** a kérdés az, mit ér a *futás előtti* saját mérés. A mérés
  utáni kalibráció ellenőrzés (változott-e a kiolvasás a job alatt), nem bemenet. *(2.1.0: ez a megkülönböztetés a
  hardveren nem tartható — a job belső sorrendjét a szolgáltató dönti el, 5.7. A H12 modellje ezért a két kalibráció
  összevont mátrixa; a „változott-e a kiolvasás a job alatt” kérdést a két mátrix összevetése továbbra is megválaszolja, F4.)*

### 5.4 Előtanulmány a történeti kalibrációs adatokból (QPU-idő nélkül, nem feltétele a pilotnak)

Az IBM a korábbi kalibrációkat is visszaadja (`backend.properties(datetime=…)`, csak olvasás — a Fázis 11 életkor-elemzése
már így készült: `scripts/heron_calibration_age.py`). Ebből **0 QPU-s** költséggel elkészíthető az `ibm_kingston` közölt
kiolvasási, T1- és T2-adatainak idősora (például az elmúlt 60–90 napra, minden qubitre):

| Kérdés | Mire használjuk |
|---|---|
| Mennyit változik a **közölt** kiolvasási hiba (irányonként) egyik kalibrációról a másikra, és 2, 4, 8 nap alatt? | előzetes nagyságrend az F4-hez és az E9-hez |
| Milyen gyakran marad el a frissítés (mint 2026-11-12 és 11-22 között), és a gép mely részét érinti? | mire számítsunk a közölt kalibráció életkoránál (9.2) |
| Mennyire tipikus az [1, 2] pár a gép többi párjához képest (kiolvasási hiba, aszimmetria, ingadozás)? | az „egy qubitpár” korlát (R14) pontosabb megfogalmazása; egy későbbi, másik párra kiterjesztő fázis megalapozása |
| Milyen gyakoriak a B8-szerű, irreális közölt T1/T2 értékek? | az MS-fix változat és a koherencia-próba indokoltsága |

A közölt adat a gyártó eljárásának eredménye, nem a gép viselkedése a mi mérésünk alatt — éppen ez a Fázis 11 tanulsága
(B3, B4). Az előtanulmány ezért a saját mérést **nem helyettesíti**, a H12-be nem számít bele, és megerősítő állítás nem
épül rá; leíró eredményként kerül a `TR-F12`-be. Hálózati hozzáférést és az IBM-fiókot igényli, ezért a szerző
jóváhagyásával fut; a pilotot nem tartja fel.

### 5.5 A pilot (P0)

**Tartalma:** egy teljes blokk (5.2) **és a híd-mérés:** a Fázis 11 két jobja (Estimator nyers + TREX) ugyanarra a három
geometriára, közvetlenül a Sampler-job után.

**Mire jó:**

| Kérdés | Mit dönt el |
|---|---|
| Mennyire tér el a saját kiolvasási mátrix az IBM közölt adatától (irányonként)? | a felvetés első közvetlen ellenőrzése — egy blokkból is ~0,1 százalékpont pontossággal |
| Mibe kerül egy lövés a Samplerrel, és a késleltetések mennyit adnak hozzá? | a blokk végleges lövésszámai (8.4) |
| A job belső sorrendje ellenőrizhető-e az `execution_spans` alapján? | valóban a H₂-mérés **előtt** fut-e az 1. tétel (R1) |
| Elfogadja-e a szolgáltató a késleltető utasítást és a tükör-áramkört? | marad-e a 3–4. tétel (R7) |
| Ugyanazt méri-e a Sampler, mint a Fázis 11 „nyers” Estimatora; és a saját mátrixos enyhítés, mint a TREX? | összevethetők-e a Fázis 11 és a Fázis 12 számai (híd-mérés, leíró; a különbség standard hibája ~4 mHa a 0,735 Å-nél) |

**Mire nem jó, és mit nem változtathat.** A pilot egyetlen blokk: a gép − modell eltérése (±~4,5 mHa zajjal) semmit nem
dönt el. A pilot adata a H12 próbájába **nem számít bele**. A pilot után a befagyasztásig csak a 8.4 technikai elemei
véglegesíthetők; a kérdés, a mérce, a modell és a blokkszám nem — akármit mutat a pilot gép − modell eltérése (R11).
*(2.2.0: „a modell” itt a modell felépítését jelenti — kapu- és koherenciarész a közölt adatból, kiolvasás a job saját
méréséből. Azt, hogy a job két saját kalibrációs készlete közül melyikből, a 8.4 már a pilot előtt a pilot technikai
eredményétől tette függővé; ez az egyetlen modellt érintő elem, amely a pilot után rögzült — 5.8.)*
Ha a híd-mérés valamelyik Estimator-jobja a Sampler-job vége után több mint 10 perccel indul, „nem egyidejű” jelöléssel
közöljük, és nem ismételjük meg.

### 5.6 Adatcsomag és feldolgozhatóság

Az adat akkor hasznos tovább, ha a projekt kódja és a magyar jegyzőkönyvek nélkül is érthető és újraelemezhető. A Fázis 11
adatánál ez nem teljesül: a blokkfájlok sémája nincs leírva (a [`04_data_schema.md`](../04_data_schema.md) csak az
SQLite-táblát írja le), a futtatott áramkörök nincsenek mentve, a jegyzőkönyvek csak magyarul vannak. A Fázis 12
adatkönyvtára (`docs/figures/data/f12/`) ezért a következőket kapja:

| Elem | Tartalom | Mire jó |
|---|---|---|
| **Séma** | JSON Schema a blokkfájlokhoz (`schema/block.schema.json`) és angol mezőleírás mértékegységekkel (`SCHEMA.md`); `schema_version` minden fájlban | gépi ellenőrzés; aki a kódot nem ismeri, az is tudja, mi a mező |
| **Lövésenkénti adat** | áramkörönként a Sampler `BitArray`-je tömörítve (`jN_shots.npz`); a gyakoriságok a blokkfájlban is | bármilyen későbbi elemzés |
| **Áramkörök** | a futtatott ISA-áramkörök egyszer, a protokoll mellett (QPY és OpenQASM 3), SHA-256 kivonattal; a blokkfájl a kivonatot rögzíti | más szoftverrel is újraszimulálható; igazolható, hogy minden blokk ugyanazt futtatta |
| **Előrejelzés-fájlok** | blokkonként a job előtt commitolt adatok (8.2) | az időbélyeg a git-történetből ellenőrizhető |
| **Lapos CSV** | `f12_counts.csv` (blokk, áramkör, szerep, geometria, bázis, bitstring, darab), `f12_energies.csv` (blokk, geometria, modell vagy mérés, érték mHa-ben), `f12_calibration.csv` (saját és közölt kiolvasási, T1-, T2- és kapuadatok, időbélyeggel) | táblázatkezelővel, R-rel, bármivel elemezhető; a teszt az energiákat a CSV-ből is visszaszámolja |
| **A Fázis 11 adata** | a `b0.json` és a `c*.json` sémája utólag leírva (angolul), és ugyanilyen CSV-export — a Fázis 11 fájljai nem módosulnak | a kiadott `v1.1.0` adat is feldolgozható lesz |
| **Közzététel** | angol `README` az adatkönyvtárban; a `v1.2.0` kiadással **külön Zenodo-adatrekord** (saját DOI, CC BY 4.0 — a szerző 2026-12-01-i döntése), a szoftverrekordra hivatkozva | az adat önállóan idézhető és megtalálható |

### 5.7 A pilot (P0) eredménye és a befagyasztáskor rögzített technikai elemek (2026-12-09)

A pilot 2026-12-09-én futott le a szerző külön jóváhagyásával: egy Sampler-job (28 QPU-s) és a híd-mérés két
Estimator-jobja (15 + 24 s), összesen **67 s**; a keret 208 → 275 s lett a 600-ból. Az önellenőrzés átment; az
előrejelzés-fájl commitja (13:26:18 UTC) megelőzte a job beküldését (13:26:48 UTC). Az adatok:
[`docs/figures/data/f12/`](../figures/data/f12/README.md); a számok az elemző szkriptből (`scripts/analyze_heron_jit.py`).

**A pilot öt kérdése (5.5) és a válaszok:**

| Kérdés | Eredmény |
|---|---|
| Mennyire tér el a saját kiolvasási mátrix a közölt adattól? | **Jelentősen, és irányonként másképp.** Saját mérés (8192 lövés, hibája ~0,1 százalékpont) ↔ közölt: 1-es qubit 0→1: 0,07% ↔ 0,46%; 1→0: 1,53% ↔ 0,93%. 2-es qubit 0→1: 0,45% ↔ 0,93%; 1→0: 1,50% ↔ 1,98%. A job másik (2048 lövéses) készlete: 0,15% / 1,68%, ill. 0,81% / 1,66% |
| Mibe kerül egy lövés a Samplerrel? | **0,285 ms/lövés** (98 304 lövés, 28 s) — a tervezett 0,305-nél 7%-kal kevesebb. A lövésszámok nem változnak; egy blokk ~28–30 s |
| Ellenőrizhető-e a job belső sorrendje? | **A sorrend látszik, de nem az, amit a terv feltételezett** (lásd lent) |
| Elfogadja-e a szolgáltató a késleltetést és a tükör-áramkört? | **Igen.** Tükör: a visszatérés a saját mátrixszal korrigálva 0,9870, a modell szerint 0,9882. T1-próba (50 µs): 0,865 / 0,861 a modell 0,864 / 0,847 értéke mellett. Visszhang (20 µs): 0,960 / 0,905 a modell 0,979 / 0,924 értéke mellett — mindkét qubiten ~2 százalékponttal a modell alatt |
| Ugyanazt méri-e a Sampler, mint a Fázis 11 Estimatora? | **A nyers értékeknél a zajon belül igen; az enyhítetteknél egyetlen mérésből nem dönthető el.** Sampler nyers 27,7 / 16,9 / 11,4 ↔ Estimator nyers 22,9 / 13,7 / 13,2 mHa (különbség: +4,8 / +3,2 / −1,9 — két geometrián pozitív, a harmadikon negatív); saját mátrixos enyhítés 12,9 / 8,5 / 2,4 ↔ TREX 6,4 / 4,2 / 0,8 mHa (különbség: +6,5 / +4,3 / +1,6 — mindhárom geometrián a saját mátrixos érték a nagyobb). A különbségek standard hibája ~4 mHa, vagyis egyik sem haladja meg a zaj kétszeresét; hogy az enyhített értékek azonos irányú eltérése zaj-e vagy a két enyhítési módszer tartós különbsége, azt egy blokk nem mutatja meg *(2.1.1: pontosítva — a korábbi szöveg csak a nyers értékek irányát írta le)*. A híd-mérés jobjai a Sampler-job vége után ~4, ill. ~43 másodperccel indultak (egyidejűnek számít) |

**A job belső sorrendje.** A szolgáltató három szakaszban futtatta a 17 áramkört, és nem a beküldés sorrendjében:

| Szakasz (UTC) | Áramkörök | Lövés |
|---|---|---|
| 13:28:07,96 – 13:28:12,66 | tükör-áramkör | 4 096 |
| 13:28:32,77 – 13:28:39,41 | visszhang, T1, a 2048 lövéses („utáni”) kalibráció | 12 288 |
| 13:28:39,42 – 13:29:01,89 | a 8192 lövéses („előtti”) kalibráció **és** a hat H₂-áramkör, egy szakaszban | 81 920 |

Az IBM dokumentációja (*Repetition rate execution*,
<https://quantum.cloud.ibm.com/docs/en/guides/repetition-rate-execution>; 2026-12-09-én MI-eszközzel lekérve, ember nem
olvasta) szerint ez nem véletlen: „there is no guarantee on the order the circuits from PUBs are executed”; a végrehajtás
„column-wise over a matrix of circuits and shots” (az áramkörök lövései összefésülve futnak); és „there is also no
guarantee that circuits from the same job would run as a single batch on the QPU”. Az, hogy a szolgáltató lövésszám
szerint csoportosított, megfigyelés, nem dokumentált szabály.

**Mit jelent ez.** A 8192 lövéses kalibráció nem a H₂-mérés *előtt*, hanem azzal **összefésülve, ugyanabban a 22
másodpercben** készült — a kiolvasás pillanatnyi állapotáról ennél közelebbi kép nem készíthető. A 2048 lövéses készlet
közvetlenül ez előtt, 7 másodperc alatt futott le. „Előtte” és „utána” tehát a hardveren nem létezik; ami létezik: *saját
mérés ugyanabban a jobban, a H₂-méréssel egy időben*. A sorrend jobról jobra más lehet, ezért minden blokkfájl rögzíti a
végrehajtási szakaszokat, és az elemzés blokkonként közli, hogy a kalibráció egy szakaszban futott-e a H₂-méréssel.

**A 8.4 szerint véglegesített technikai elemek** (más nem változott):

| Elem | Döntés | Indok |
|---|---|---|
| Lövésszámok | **változatlanok** (5.2) | a mért költség a becslés alatt van; 14 blokk × ~30 s a 28 napos ablakban ~420 s, a 480 s alatt |
| Késleltetések | visszhang 20 µs, T1 50 µs; a tükör-áramkör és a koherencia-próba **marad** | a szolgáltató elfogadta, az értékek a várt tartományban vannak |
| **A H12 modellje** | **MS-együtt** — a job két saját kalibrációjának összevont gyakoriságaiból számolt mátrix | a 8.4 **a pilot előtt** kimondott szabálya (R1; git: `6624872`): ha a „mérés előtti” kalibráció nem igazolható, a H12 az összevont mátrixot használja. Az MS-előtte leíróként megmarad |
| A protokoll három új kulcsa | `h12_model` = MS-együtt; `h12_min_blocks` = 16; `interim_ucl_level` = 0,80 | a fenti szabály, a 7. fejezet 6. pontja és a megállási szabály 80%-os szintje (7. fejezet, 2. pont) kódban rögzítve — a szabályok tartalma nem változott; emiatt a protokoll ujjlenyomata új (a pilot a régivel futott, ez rendben van: a pilot a befagyasztás előtti) |
| Kód | az áramköröket építő kód és a kiértékelő függvény **nem változott** (a pilot kiértékelése a mostani kóddal pontosan újraszámolható; a most felépített áramkörök kivonata a pilotéval egyezik); új: az elemző kód, az adatcsomag, az áramkörök QPY-másolata; a 2.2.0-ban a **futtató** biztonsági kiegészítései (5.8, K11–K14) | kódhibát a pilot nem tárt fel |

**Amit a pilot gép − modell eltérése mutat — és amit nem.** Egyetlen blokk, ±~3,5–4,5 mHa zajjal: **semmit nem dönt
el**, és a próbába nem számít bele (5.5, R11). A teljesség kedvéért (0,735 / 1,5 / 2,0 Å, mHa): MS-együtt +4,7 / +4,7 /
−0,8; MS-előtte +6,4 / +5,5 / −0,1; MSf +5,1 / +4,9 / −0,5; MK +3,6 / +3,6 / −2,2; MKa +5,8 / +4,3 / −1,8; kiolvasás
nélkül +21,3 / +14,0 / +8,8. A hibaköltségvetés (F3) szerint a kiolvasási rész a saját mátrixszal 0,1 mHa-en belül
egyezik a géppel *(2.2.0: ez nem önálló eredmény — a gép és a modell kiolvasási részét ugyanaz a mátrix adja, az egyezés
a számítás módjából következik, 5.8)*; az eltérés a kapu- és koherenciarészben van (+4,7 / +4,8 / −0,9 mHa) — hogy ez
tartós-e, azt a sorozat mondja meg. **Nyíltan kimondva:** a pilotban az MS-együtt eltérése történetesen közelebb esik a nullához, mint az
MS-előtte eltérése. A modellt nem ez alapján választottuk: a szabály a pilot előtt rögzült (8.4), a git-történet
igazolja, és a pilot adata a próbában nem szerepel.

**Egy megfontolt és elvetett változat:** a kalibrációt külön jobban, a mérő job előtt futtatni (valódi „előtte”). Ez túlmenne
azon, amit a 8.4 a pilot után megenged (a blokk szerkezetét változtatná), a két job közé sorban állás kerülne (a Fázis
11-ben percek–órák), és a kérdés szempontjából nem jobb: az egyidejű mérés a kiolvasás állapotát a lehető legközelebbről
mutatja.

**A befagyasztás előtti végső ellenőrzés (2.1.1, 2026-12-09; a szerző kérésére, az MI végezte).** A terv, a kód és a pilot
adata újra összevetve:

| Mit néztünk | Eredmény |
|---|---|
| A pilot mentett kiértékelése újraszámolható-e a nyers gyakoriságokból és a job előtt commitolt előrejelzésből a mostani kóddal? | **Igen, minden értéke egyezik** — a kiértékelő függvény a pilot óta nem változott |
| Az 5.7 táblázatainak számai egyeznek-e az elemző szkript kimenetével? | igen, a híd-mérés fenti pontosításával |
| A megállási szabály számai (1,29; 6,6 és 6,0 mHa) | a kódból újraszámolva egyeznek (6,63, ill. 6,00 mHa) |
| A futáskori (történeti) kalibrációt lekérdező szkript a valódi szolgáltatói felületen (csak olvasás, 0 QPU-s) | a P0-ra lefutott: a most újraépített áramkörök kivonata azonos a pilotban futtatottakéval; a modell a job indulásakor érvényes kalibrációval ugyanazt adja, mint az előrejelzés (0,00 mHa eltérés) |
| **Hiány 1:** a 7. fejezet 3. pontja szerint megállás után az ítélet „nem igazolható”, de az elemző kód az ítéletet a megállástól függetlenül számolta volna | **javítva, teszttel:** megállás után az ítélet a további blokkoktól függetlenül „nem igazolható”; a leíró számok változatlanul közölve |
| **Hiány 2:** az elemzés a blokkfájlba mentett kiértékelésnek hitt, nem számolta újra | **javítva, teszttel:** az elemzés minden blokk kiértékelését újraszámolja a nyers gyakoriságokból, és eltérésnél megáll (8.2/3) |
| A 8.2 és a 11. fejezet szövege | pontosítva (az MS-együtt és az „egy időben” megfogalmazás; a K9 szakirodalmi kiegészítése még hátravan) |

A két javítás az **elemző** kódot érinti; a mérő kód, a kiértékelő függvény és a protokoll (az ujjlenyomata) nem változott.
A döntési szabály tartalma sem: mindkét javítás a tervben már kimondott szabályt érvényesíti a kódban.

### 5.8 A befagyasztás előtti részletes átnézés (2.2.0, 2026-12-09)

A szerző a 2.1.1 ellenőrzése után újabb, részenkénti átnézést kért, azzal, hogy **az eredmény publikálhatósága kiemelten
fontos**. Három, egymástól és a terv írójától független MI-ellenőrző dolgozott (ugyanaz a nyelvi modell, külön
munkamenetben, a korábbi beszélgetés ismerete nélkül — **MI-kimenet, nem emberi szakértői vélemény**): az egyik a mérő és
kiértékelő kódot, a másik a statisztikát és az elemző kódot, a harmadik bírálói szemmel a tervet. A döntést érintő
megállapításaikat a terv írója újraszámolta vagy a kódban ellenőrizte. A szerző a három javítási csoport (a futtató
biztonsága; a szabály kétértelműségeinek lezárása; előre megnevezett érzékenységi vizsgálatok és pontosabb megfogalmazás)
elkészítését 2026-12-09-én jóváhagyta.

**Amit az ellenőrzők rendben találtak.** A pilotban futtatott 17 áramkört a projekt kódjától független programmal
beolvasva: a kalibráló áramkörök a megfelelő fizikai qubiteken a megfelelő állapotot készítik elő; az X-bázisú mérés és a
tükör-áramkör helyes; a felcserélt qubitekkel számolt energia 100–1500 mHa-rel térne el. A nyers gyakoriságokból saját
kóddal újraszámolt mátrixok, energiák, modellértékek és eltérések a mentett kiértékeléssel **pontosan** egyeznek. A H12 és
a megállási szabály kódja a 7–8. fejezetet betű szerint követi; a 3. fejezet esélyszámai (E16) független szimulációval
reprodukálhatók.

**Új tény a pilotból: a job két saját kalibrációs készlete nem egyezik.** A 8192 lövéses és a 2048 lövéses készlet
homogenitás-próbája előkészített állapotonként χ² = 8,67 (2 szabadsági fok), 11,54 (3), 0,50 (2), 0,56 (3); együtt
**21,3 tíz szabadsági fokon, p ≈ 0,02** (néhány várt gyakoriság kicsi, a próba ezért közelítő). A legnagyobb különbség a
2-es fizikai qubit 0→1 tévesztése: 0,45% ↔ 0,81%. A modell erre érzékeny (0,735 / 1,5 / 2,0 Å, mHa):

| A modell kiolvasási mátrixa | A modell értéke | Gép − modell |
|---|---|---|
| csak a 8192 lövéses készlet (MS-előtte) | 21,3 / 11,4 / 11,4 | +6,4 / +5,5 / −0,1 |
| csak a 2048 lövéses készlet | 29,9 / 15,5 / 14,9 | −2,2 / +1,4 / −3,5 |
| a kettő összevonva (**MS-együtt**, a H12 modellje) | 23,1 / 12,2 / 12,1 | +4,7 / +4,7 / −0,8 |

A két készlet tehát a 0,735 Å-nél 8,6 mHa-rel különböző modellt ad, fél percen belül. Egyetlen jobból nem dönthető el,
hogy ez a kiolvasás valódi, gyors ingadozása, a 2048 lövéses készlet nagyobb mintavételi zaja, vagy annak a hatása, hogy
ez a készlet más szakaszban, a koherencia-próbákkal összefésülve futott. Következmények: (1) a modellválasztás nem
közömbös, ezért a H12 az MS-előtte modellel is kiszámítandó, előre megnevezett érzékenységi vizsgálatként (6. fejezet, É1);
(2) a két készlet homogenitás-próbája blokkonként és a sorozatra összesítve közlendő (É7); (3) az összevonás a pilotban
két geometrián a nulla felé tolja az eltérést — ezt az 5.7 már kimondta, itt a mértékével együtt.

**A 8.4 szabályának alkalmazása — pontosan.** A 8.4 szövege szerint a H12 akkor vált az összevont mátrixra, „ha a job belső
sorrendje nem ellenőrizhető”. Ami történt, ennél árnyaltabb: a sorrend *megfigyelhető* volt, de nem az, amit a terv
feltételezett, és jobról jobra nem garantált. A szabály alkalmazását az támasztja alá, hogy a pilot **előtt** commitolt
kód (`4259868`, a job beküldése előtt 19 perccel) `calibration_precedes_measurement` függvényének leírása ezt az esetet —
„egy időszakasz a kalibrációt és a mérést együtt fedi” — kifejezetten az „eldönthetetlen” esethez és az MS-együtt
választásához sorolta, és a pilot blokkfájlja ennek megfelelően az „eldönthetetlen” értéket rögzíti. Nyíltan kimondva: a
8.4 szó szerinti szövege szűkebb annál, ahogyan alkalmaztuk; a választás a pilot előtti kódból következik, nem a pilot
gép − modell eltéréséből. Aki ezt nem fogadja el, az É1 vizsgálatból a másik modell eredményét is látja. A modellt
visszacserélni nem volna helyes: az egy második, a pilot ismeretében hozott döntés lenne.

**A megállapítások és a kezelésük:**

| # | Megállapítás | Kezelés a 2.2.0-ban |
|---|---|---|
| 1 | Ha egy job a szolgáltatónál lefut, de az eredmény letöltése megszakad, a futtató csak újramérni tudott volna — kvóta és egy létező mérés veszne el | a futtató a jobot az azonosítójával utólag lekéri (`--recover`); szabály: lefutott jobot nem mérünk újra (6. fejezet) — K11 |
| 2 | A korai lezárás „külső oka” (7. fejezet, 6. pont) nem volt meghatározva, a kód pedig 16 blokktól bármikor ítéletet írt ki. Független szimuláció szerint, ha a sorozat akkor zárható le, amikor az intervallum éppen belefér, a téves „egyenértékű” esélye geometriánként 5%-ról ~10%-ra nő | a külső okok kimerítő listája, határnap, írásos lezárási nyilatkozat; a befejezetlen sorozatra a kód nem mond ítéletet (7. fejezet, 6. pont) |
| 3 | Bukott önellenőrzésnél a terv egyik helye megállást írt elő, a másik szerint a blokk beleszámít; a futtató a következő blokkot engedte | az „érvényes adat” meghatározása (6. fejezet); a futtató a következő blokkot megtagadja — K12 |
| 4 | A H12 a kapu- és koherenciarészt teszteli; a terv ezt nem mondta ki elég világosan | 0. és 8.1 fejezet; az 5.7 mondata pontosítva |
| 5 | Az 1,5 és a 2,0 Å-nél a ±3,0 mHa küszöb akkora, mint a modell teljes kapurésze (a pilotban 2,9, ill. 2,6 mHa; a 0,735 Å-nél 6,4): ott egy kapuzaj nélküli modell is közel lehet az „egyenértékű”-höz | összehasonlító modell kapuzaj nélkül (MS-ideális, É6): megmutatja, melyik geometrián van a próbának valódi tétje |
| 6 | A blokkok közti összefüggésre (R10) nem volt előre megnevezett vizsgálat. Független szimuláció szerint 0,2 / 0,4 / 0,6 elsőrendű autokorreláció mellett a téves átmenés esélye geometriánként 9 / 14 / 21% az 5% helyett, és 24 blokkból az autokorreláció megbízhatóan nem mutatható ki | É2 (szakaszátlagos intervallum) és É3 (autokorreláció, trend), a közlés előre rögzített megfogalmazásával |
| 7 | A futtató nem rögzítette a tényleges végrehajtási beállításokat (például a mérések közti várakozást, `rep_delay`), a szoftververziókat, és nem ellenőrizte, hogy a sorozat minden blokkja ugyanazokat az áramköröket futtatja-e | rögzítés a blokkfájlban; az áramkörök kivonatjegyzéke, eltérésnél megtagadás — K13, K14 |
| 8 | A beküldés időzítése kutatói szabadság: a szárazfutás megmutatja a közölt kalibrációt és a modell előrejelzését, mielőtt a szerző dönt | időzítési szabály (8.2, 5. pont) |
| 9 | Az elemzés elfogadott volna ismétlődő vagy álnevű blokkfájlt, két geometriából is ítéletet mondott volna, és a mentett kiértékelésnek csak egy részét számolta újra | az elemző kód szigorítva, teszttel (K6 kiegészítése) |
| 10 | A megállási szabály indoklása pontatlan volt („elvileg sem férhet bele”) | 7. fejezet, 3. pont javítva; a szabály változatlan |
| 11 | Az esélybecslés (E16) feltételes szám; ha a pilot egyetlen blokkjának +4,7 mHa-es eltérése a valódi érték volna, az „egyenértékű” ítélet gyakorlatilag kizárt | R3 kiegészítve |
| 12 | A visszhang-próba a két csatolt qubiten egyszerre fut, ezért a qubitek közti (ZZ) kölcsönhatást nem oltja ki: a pilot ~2 százalékpontos hiánya nem bizonyítja, hogy a közölt T2 hibás | R6 kiegészítve; a tényleges késleltetések 19,968 és 49,984 µs (a 16 dt-s rácsra kerekítve) |

**Amit az ellenőrzők javasoltak, és nem került be** (a szerző dönthet másként a befagyasztásig): további áramkör a
blokkban (optimumtól eltérő paraméterű mérés a koherens hibák kimutatására, ~1,2 s/blokk; kiolvasási linearitás-próba,
~0,6 s/blokk) — a 8.4 a blokk tartalmának bővítését a pilot után nem engedi meg, ezért korlátként közöljük (R19); a
modell kapurészének skálázása egy paraméterrel; a kapurész újraépítése a saját koherencia-próbából (a 12. megállapítás
miatt nem megalapozott); a job címkéjébe írt előrejelzés-kivonat (a szolgáltatói oldali időbélyeghez — hasznos volna, de
beküldés nélkül nem próbálható ki); külső időbélyeg és emberi szakértő bevonása (13. fejezet — a szerző döntése).

---

## 6. Előre megnevezett leíró eredmények

A H12-n (8. fejezet) kívül megerősítő állítás nem születik. A fishing-veszély ellen a közlendő leíró eredmények **előre
felsorolva** — mind a `TR-F12`-be kerül, akármit mutat:

| # | Előre megnevezett leíró eredmény | Mit tudunk meg belőle |
|---|---|---|
| F1 | A **saját és a közölt** kiolvasási hiba összevetése, irányonként, a közölt adat életkorának függvényében | mennyire tér el a „műszerlap” attól, amit a gép a mi mérésünk alatt csinál |
| F2 | A **modell-létra:** a gép − modell eltérés (átlag, 90%-os intervallum, szórás, négyzetes középhiba, a ±3,0 mHa-en belüli blokkok aránya) az MK, MKa, MSf, MS-előtte, MS-együtt, MS-fix modellre és a naiv jóslatokra — a Fázis 11 számai mellett | mennyit javít a saját mérés a közölt adathoz képest; megveri-e a modell a naiv jóslatot (B13) |
| F3 | **Hibaköltségvetés a hardveren**, geometriánként és Pauli-tagonként: nyers hiba = kiolvasási rész (nyers − saját mátrixszal enyhített) + kapu- és koherenciarész (enyhített − ideális); mindkettő a modell megfelelő részével összevetve | hol tér el a gép a modelltől (B3, B11); és mennyire viszi közel a pontos értékhez a hardvert önmagában a saját mátrixos enyhítés |
| F4 | **Meddig érvényes egy saját kalibráció:** a kiolvasási mátrix változása a jobon belül (előtte ↔ utána) és 2, 4, … 46 nap távolságban (minden blokkpárból); az MS-k modellek eltérése a géptől a mátrix korának függvényében, mHa-ben | elég-e naponta, hetente kalibrálni, vagy minden jobba kell — az 1.0.0 megerősítő kérdése, itt leíróként |
| F5 | **Tükör-áramkör:** a mért visszatérési hiány (saját mátrixszal korrigálva) a modell jóslata mellett; a **koherencia-próba** a közölt T1/T2 mellett | hihető-e a modell kapu- és koherenciarésze a mérés idején (B8) |
| F6 | **Szórás-felbontás és időbeli lefutás:** lövészaj ↔ kalibrációs zaj ↔ blokkok közti valódi eltérés; sorozatábra, elsőrendű autokorreláció | mi korlátozza a pontosságot; függetlenek-e a blokkok (a Fázis 11 nem vizsgálta, TR-F11 18.12) |
| F7 | **Híd-mérés** (csak a pilotban): Sampler nyers ↔ Estimator nyers; saját mátrixos enyhítés ↔ TREX | összevethetők-e a Fázis 11 és a Fázis 12 számai |
| F8 | A H12 eredménye a legfeljebb 48 órás közölt kalibrációjú blokkokra külön (a Fázis 11 2026-11-19-i életkor-definíciójával), és a `running` időpontbeli kalibrációval számolva | érzékeny-e az eredmény a közölt kapuadatok korára |

- **Nincs kizárás:** minden blokk, amelynek a jobja lefutott és az adata mentve van, szerepel az eredményekben és a H12
  próbájában. Blokk csak akkor ismételhető, ha **nincs adata** (megszakadt, lemondott vagy hibás job; a naplóját megőrizzük,
  mint a C6-nál).
- **Mi számít érvényes adatnak (2.2.0, pontosítás).** Egy blokknak akkor van érvényes adata, ha (a) a szolgáltató a
  jobot lefutottnak jelzi, és mind a 17 áramkör gyakorisága megvan a tervezett lövésszámmal; és (b) az önellenőrzés (5.2)
  átment. Minden ilyen blokk beleszámít — akármit mutat, és akárhány szakaszban, akármilyen sorrendben futtatta a
  szolgáltató (a szakaszokat és a köztük eltelt időt közöljük).
- **Lefutott jobot nem mérünk újra (2.2.0).** Ha a job a szolgáltatónál lefutott, de az eredmény letöltése vagy mentése
  megszakadt, az eredményt a job azonosítójával utólag kérjük le, és az a blokk adata. Blokk csak akkor ismételhető, ha
  nincs érvényes adata: a szolgáltató a jobot sikertelennek vagy lemondottnak jelzi, az eredményből áramkör vagy lövés
  hiányzik, vagy az önellenőrzés elbukott. A meghiúsult kísérlet fájlja más néven megmarad, a jobazonosítója a végleges
  blokkfájlba kerül, a `TR-F12` felsorolja.
- **Bukott önellenőrzés (2.2.0).** A sorozat megáll — a futtató a következő blokkot megtagadja —, amíg az ok ki nem derül
  és a repóban rögzítve nincs; ezután a blokkot ugyanazzal a sorszámmal megismételjük. Az önellenőrzés csak a kalibráló
  áramkörökre néz, a gép − modell eltérésre nem, ezért a blokk érvénytelensége nem függhet az eredménytől.
- A blokkok 2 naponként követik egymást, így a sorozat sok IBM-kalibrációs ciklust fog át.

**Előre megnevezett érzékenységi vizsgálatok (2.2.0).** Mind **leíró**: a H12 ítéletét egyik sem változtatja meg, és
mind a `TR-F12`-be kerül, akármit mutat. Arra valók, hogy az olvasó lássa, mennyire függ az eredmény a feltevésektől.

| # | Vizsgálat | Mire válaszol |
|---|---|---|
| É1 | **A H12 az MS-előtte modellel** (csak a 8192 lövéses készlet), ugyanazzal a szabállyal | függ-e az ítélet attól, melyik saját kalibrációs készletet használjuk (5.8) |
| É2 | **Szakaszátlagos intervallum:** az egymást követő négy-négy blokk átlagaiból (24 blokknál hat átlag) számolt 90%-os t-intervallum, geometriánként | megmarad-e az eredmény, ha a blokkok nem függetlenek (R10) |
| É3 | Az elsőrendű autokorreláció, és az eltérés **időbeli trendje** (meredekség blokkonként, 90%-os intervallummal) | sodródik-e az eltérés a hét hét alatt |
| É4 | **Kiugró értékekre érzéketlen becslés:** a Hodges–Lehmann-becslő a hozzá tartozó, eloszlásfeltevés nélküli 90%-os intervallummal | egy-két rendkívüli blokk dönti-e el az eredményt (a Fázis 11 első blokkja +31,8 mHa volt) |
| É5 | **Egy blokk elhagyása:** megváltozik-e az ítélet, ha bármelyik blokkot kihagyjuk (a blokkok megnevezésével) | ugyanaz, közvetlenül |
| É6 | **Összehasonlító modell kapuzaj nélkül (MS-ideális):** a saját mátrix a zajmentes eloszlásra alkalmazva; és a páros összevetés: blokkonként az eltérés nagysága az MS-együtt, illetve az MK, az MKa és az MS-ideális modellel | van-e tétje a próbának az adott geometrián; javít-e a saját mátrix a közölt adathoz képest (a pilotban az MK két geometrián közelebb volt a géphez — hibák kioltásával) |
| É7 | **A két saját kalibrációs készlet homogenitás-próbája** blokkonként és a sorozatra összesítve; a modell értéke külön-külön a két készlettel; az eltérés aszerint bontva, hogy a kalibráció egy szakaszban futott-e a H₂-méréssel | stabil-e a kiolvasás a job fél perce alatt (5.8) |
| É8 | A páratlan és a páros sorszámú blokkok eltérésének különbsége; és a ±3,0 mHa-en belüli blokkok aránya mellé az az arány, amelyet egy **tökéletes** modell adna a lövés- és kalibrációs zaj mellett (a pilot zajával ~62 / 71 / 88%) | a geometriák váltakozó sorrendjének hatása; a blokkonkénti arány helyes olvasata |

**A közlés előre rögzített megfogalmazása.** A H12 ítélete az, amit a 8.1 szabálya ad. Ha az É1 más ítéletet ad, az
eredmény mellé ez kerül: *„az ítélet függ a kalibrációs készlet megválasztásától”*. Ha az É2 intervalluma nem fér a
±3,0 mHa-be ott, ahol az elsődleges intervallum belefér: *„az ítélet a blokkok függetlenségének feltevésén múlik”*. Ha az
É4 vagy az É5 más ítéletet ad: *„az ítélet egyes blokkokon múlik”*. „Egyenértékű” eredményt a közlés csak ezekkel a
megjegyzésekkel együtt nevezhet annak.

**Mit várhatunk az É2-től (2.2.0, a közös főpróba tanulsága).** Az É2 szándékosan óvatos: hat szakaszátlagból, öt
szabadsági fokkal számol, ezért az intervalluma szélesebb az elsődlegesnél. Szimuláció szerint (400 000 sorozat; hibátlan
modell, **független** blokkok, a Fázis 11 szórásai) azokban az esetekben, amikor mindhárom elsődleges intervallum belefér
a sávba, az É2 intervalluma legalább egy geometrián az esetek ~23%-ában nem fér bele (a 0,735 Å-nél ~15%, az 1,5 Å-nél
~10%, a 2,0 Å-nél ~0%). A főpróba (1) menetében is ez történt a 0,735 Å-nél, pedig ott a blokkok függetlenek voltak. A
megjegyzés ezért **figyelmeztetés, nem cáfolat**: azt mondja, hogy az eredmény a függetlenség feltevése nélkül nem
igazolható, nem azt, hogy a blokkok összefüggnek. A megfogalmazás és a szabály ettől nem változik.

---

## 7. A sorozat mérete és a megállási szabály

1. **A blokkszám rögzített: N = 24.** *(A szerző döntése, 2026-12-09; az iránydöntéskor még 20 blokk szerepelt. A szimuláció szerint 24
   blokkal ~76%, 20 blokkal ~63% az „egyenértékű” ítélet esélye, ha a Fázis 11 becslései igazak; a négy további blokk 8 nap
   és ~120 QPU-s. Lásd 14. fejezet, 2. kérdés.)* A blokkszám köztes eredmény alapján **nem nő**.
2. **Egyetlen közbenső pillantás a 10. blokk után, csak a szórásra.** Geometriánként s a gép − modell eltérések *(a H12
   modelljével; a 2.1.0-tól MS-együtt, 5.7)*
   korrigált tapasztalati szórása az első 10 blokkban; s_U = 1,29 · s a 80%-os egyoldali felső konfidenciahatára
   (s · √(9 / χ²), ahol χ² a 9 szabadsági fokú khi-négyzet-eloszlás 20%-os kvantilise).
3. **Megállás:** ha **bármelyik** geometrián t(0,95; N − 1) · s_U / √N > 3,0 mHa — azaz a végső 90%-os intervallum fél
   szélessége a szórás felső határával számolva nagyobb volna a küszöbnél, tehát az intervallum a ±3,0 mHa-be elvileg sem
   férhet bele *(2.2.0: ez az indoklás pontatlan volt — a szórás felső határával számolva az intervallum nem férne bele,
   vagyis a siker **valószínűtlen**, nem lehetetlen; a szabály maga változatlan)*. N = 24-nél ez s_U > 8,6 mHa, vagyis s > 6,6 mHa (N = 20-nál s > 6,0 mHa). Ekkor a sorozat megáll, a H12
   ítélete „nem igazolható”, az eredmények leíróként közölve; a folytatásról a szerző új döntést hoz (további blokk csak
   kiegészítő lehet, mint a C9). *(2.1.1: az elemző kód ezt betű szerint érvényesíti — megállás után az ítélet a
   későbbi blokkoktól függetlenül „nem igazolható”.)*
   *(2.2.0, a szabály viselkedése számokban: ha a valódi szórás 4,4 / 4,0 / 2,3 mHa, a megállás esélye ~1,8%; 5,0 mHa-nél
   egy geometrián ~7%; 6,6 mHa-nél ~44%. A szabály kötelező: egyetlen rendkívüli blokk az első tízben megállíthatja a
   sorozatot, és akkor az ítélet „nem igazolható”. A képletek az irányadók; az 1,29, a 6,6 és a 6,0 kerekített értékek —
   a kód 1,2934-gyel, 6,630-cal, ill. 5,999-cel számol.)*
4. **Mi nem számít a megállásba:** az eltérések átlaga és előjele. A sorozat sem kedvező, sem kedvezőtlen átlag miatt nem
   áll meg és nem rövidül.
5. **Miért szabályos ez:** a blokkszám előre rögzített, a megállás pedig csak *meghiúsulást* mondhat ki, „egyenértékű”
   ítéletet nem — ezért a téves „egyenértékű” ítélet esélye nem nőhet (szemben azzal, amikor a blokkszámot a köztes
   szórásból választjuk, E15). *(2.2.0: ez a közbenső pillantásra igaz. A 6. pont korai lezárása csak akkor nem növeli a
   téves ítélet esélyét, ha a lezárás oka független az addigi eredményektől — ezért kell a 6. pont pontos listája.)*
6. **Ha a sorozat külső okból N blokk előtt véget ér** (az eszköz megszűnik vagy tartósan áll): legalább 16 blokkal a H12
   a meglévő blokkokon kiértékelendő; kevesebbel csak leíró közlés.
   **A 6. pont pontosítása (2.2.0).** „Külső ok” kizárólag a következők egyike: (a) az IBM az `ibm_kingston` eszközt
   megszünteti vagy kiveszi a díjmentes csomagból; (b) a díjmentes hozzáférés megszűnik, vagy úgy változik, hogy egy blokk
   nem fér a keretbe; (c) az eszköz szolgáltatói okból **21 egymást követő napon át** nem használható (legalább öt különböző
   napon naplózott, sikertelen szárazfutással igazolva); (d) a **határnap: 2027-04-30** — ha addig nincs meg a 24 blokk, a
   sorozat lezárul. **Nem külső ok:** az addigi eredmények; a szerző ideje vagy elérhetősége (az csak csúsztat); a saját
   használat miatt betelt keret. A lezárást a szerző írásban rögzíti a repóban (`SERIES_ENDED.json`: az ok a fenti négy
   közül, a dátum, az utolsó blokk), **mielőtt** a végső elemzés lefut. A határnapra hivatkozó lezárást a kód a határnap
   előtt nem fogadja el, és azt a nyilatkozatot sem, amelynek a kelte nem későbbi az utolsó blokk jobjánál. Lezárási nyilatkozat nélkül, 24 blokknál
   kevesebbre az elemző kód nem mond ítéletet („folyamatban”), csak a leíró számokat közli.

**Mire számítunk.** A Fázis 11 alapján a várható szórás ~4,4 / 4,0 / 2,3 mHa (0,735 / 1,5 / 2,0 Å); a megállási küszöb
a legnagyobbnak is kb. másfélszerese. A szabály tehát csak akkor lép életbe, ha a gép a Fázis 11-nél lényegesen szeszélyesebb.

---

## 8. A megerősítő kérdés

### 8.1 H12

| | |
|---|---|
| **H12** | A kalibrációból épített modell, ha a kiolvasási mátrixát **ugyanannak a jobnak a saját kalibrációjából** kapja — a két készlet összevont gyakoriságaiból (**MS-együtt**) —, megjósolja a gép **nyers** H₂-energiahibáját *(a 2.0.0-ban: a mérés előtti készletből, MS-előtte; a váltás oka lent és az 5.7–5.8-ban)* |
| **Végpont** | geometriánként Δ_g = ⟨gép_nyers − MS-együtt⟩ a sorozat érvényes adatú blokkjain át (6. fejezet), 90%-os t-intervallummal (TOST) *(a 2.0.0-ban: MS-előtte)* |
| **Döntési szabály** | **Egyenértékű**, ha mindhárom geometriára a 90%-os intervallum ⊂ [−3,0; +3,0] mHa. **Részben:** ha kettőre. **Elutasítva:** egyébként. *(Szó szerint a Fázis 11 H1 szabálya, `phase_11.md` 3. fejezet.)* *(2.2.0, pontosítások — a szabály nem változik: az intervallumnak a küszöbön **belül** kell lennie, a pontosan ±3,0 mHa-re eső határ nem elég [a Fázis 11 kódja is így számolt]; mindhárom geometria kell, kettőből ítélet nem mondható. Hibaszint csak az „egyenértékű” ítéletre van biztosítva [5% geometriánként; mivel mindháromnak át kell mennie, többszörös összehasonlítás miatti korrekció nem kell]; a **„részben” leíró minősítés**, hibaszint nélkül. Az „elutasítva” két esetet takar, ezeket geometriánként külön jelöljük: **nem egyenértékű** [az intervallum teljesen a küszöbön kívül van] és **nem eldönthető** [az intervallum átnyúlik a küszöbön].)* |
| **Blokkszám** | rögzített (7. fejezet) |
| **A pilot utáni véglegesítés (8.4)** | A szolgáltató nem a beküldés sorrendjében futtat, ezért a „mérés előtti” kalibráció nem igazolható. **A H12 modellje az MS-együtt:** a job két saját kalibrációjának összevont gyakoriságaiból számolt mátrix. A fenti két sor a 2.2.0-tól már így szól; a 8.1–8.2 további szövegében és a 12. fejezet R17 pontjában az „MS-előtte” helyére ugyanez lép; a végpont, a döntési szabály és a blokkszám változatlan (5.7) |
| **Mellette közölve** | az eltérés szórása, négyzetes középhibája, a ±3,0 mHa-en belüli blokkok aránya és a legnagyobb blokkonkénti eltérés — mert az ítélet az *átlagos* eltérésről szól, egyetlen blokk ennél jóval többet tévedhet |

- **Miért ez a mérce:** ugyanaz, amelyen a Fázis 11 modellje megbukott; így a két fázis közvetlenül összevethető, és a
  küszöböt nem most választjuk.
- **Miért nem magától értetődő:** az egyenértékűséghez nem elég, hogy a kiolvasási rész jó legyen — a közölt adatból
  épített kapu- és koherenciarésznek is el kell találnia a gépet. A Fázis 11 erre csak felső becslést adott (B7), és a
  0,735 Å-nél az sem fért bele a küszöbbe.
- **Ami nem megerősítő kérdés:** az, hogy az MS-előtte *jobb-e* az MK-nál vagy az MKa-nál (ez várható, 4.1/1), és hogy
  megveri-e a naiv jóslatot. Mindkettő leíróként szerepel (F2). *(2.2.0: a „várható” a pilotban nem teljesült — az MK
  két geometrián közelebb volt a géphez, mint a saját mátrixos modell, mert a hibái kioltották egymást. A Fázis 11 és a
  Fázis 12 összevetésének alapja ezért a blokkonkénti páros összevetés [É6], nem a két fázis főszámának egymás mellé
  tétele: a Sampler és az Estimator összemérhetőségét egyetlen híd-mérés igazolja, ~4 mHa bizonytalansággal.)*
- **Mit tesztel a H12, és mit nem (2.2.0):** a közölt adatból épített kapu- és koherenciarészt, valamint azt, hogy a
  kiolvasás egyetlen tévesztési mátrixszal leírható-e — a saját kiolvasási mérést nem (0. fejezet, 5.8). A H₂-energia az
  optimális paramétereknél az áramkör kis, koherens (szisztematikus forgatási) hibáira csak másodrendben érzékeny; a
  Pauli-tagonkénti eltérések (F3) elsőrendben érzékenyek, ezért azokat intervallummal közöljük (R19).

### 8.2 Mi rögzül a job előtt

Az MS-előtte kiolvasási bemenete a jobon belül keletkezik, ezért az előrejelzés nem egyetlen, előre leírható szám. A
kutatói szabadságot ehelyett ez zárja ki:

1. A szárazfutás (0 QPU-s) a beküldés előtti közölt kalibrációból (`refresh=True`) kiszámítja minden mérőáramkör
   **kiolvasás előtti kimeneti eloszlását**, és az MK, az MKa és a naiv jóslatok előrejelzését.
2. Ez az **előrejelzés-fájlba** kerül, és **commitolva van a beküldés előtt**; a futtató a commit azonosítóját a
   blokkfájlba írja, és megtagadja a beküldést, ha a fájl nincs commitolva vagy módosult.
3. Az MS-előtte értéke ezután a commitolt eloszlás és a jobban mért kalibrációs gyakoriságok **rögzített, szabad paraméter
   nélküli függvénye**; a számító kód a befagyasztott protokoll része (`protocol-f12-frozen`). *(2.1.1: az elemzés a
   blokkba mentett értéket a nyers gyakoriságokból újraszámolja, és eltérésnél megáll.)*
4. A szerző jóváhagyása után indul a job. Ha a job órákig sorban áll, a kapu- és koherenciarész nem frissül (ez a valóság
   része; a várakozási idő rögzítve). A saját kiolvasási kalibráció ettől független: az mindig a H₂-mérés előtti
   másodpercekben készül. *(2.1.1: a pilot szerint nem „előtte”, hanem a H₂-méréssel egy időben, ugyanabban a jobban —
   5.7.)*
5. **A beküldés időzítése nem függhet attól, amit a szárazfutás mutat (2.2.0).** A szárazfutás a döntés előtt megmutatja
   a közölt kalibrációt és a modellek előrejelzését; ez kutatói szabadság volna, ezért: blokkonként egy szárazfutás készül,
   a soron következő tervezett napon; az előrejelzés-fájlja azonnal commitolva és feltöltve. A beküldés ezután csak a
   következő okokból maradhat el vagy csúszhat: a kvótakapu megtagadja; az eszköz nem elérhető vagy a szolgáltató hibát
   jelez; a szerző nem elérhető a jóváhagyáshoz; kódhiba; az előrejelzés 6 óránál régebbi lett. **A szárazfutás tartalma —
   a közölt kalibráció értékei vagy kora, a modellek előrejelzése — nem ok a halasztásra**, és a napszak megválasztása sem
   igazodhat a közölt kalibráció frissüléséhez. Új szárazfutás ugyanarra a blokkra csak a fenti okok után készülhet; a
   korábbi előrejelzés-fájl a git-történetben marad, és a `TR-F12` minden elvetett előrejelzést felsorol az okával. Az
   időzítés hatásának tárgyilagos ellenőrzése az F8 (a modell a job indulásakor érvényes kalibrációval).

### 8.3 A döntés következménye (előre kimondva)

| Eredmény | Jelentés | Következő lépés |
|---|---|---|
| **Egyenértékű** | ezen az eszközön, qubitpáron és időszakban a kalibrációból épített modell, futás előtti *(2.1.0: ugyanabban a jobban, a méréssel egy időben végzett)* saját kiolvasási méréssel, ±3,0 mHa-en belül megjósolja a gép nyers H₂-energiahibáját | külön protokollal: kiterjesztés korábban nem futtatott áramkörre, másik qubitpárra, majd nagyobb áramkörre (4.2 D, G) |
| **Részben** | két geometrián igen, egyen nem | közölve; az F3 és az F5 megmutatja, melyik hibaforrás marad |
| **Elutasítva / nem igazolható** | a kiolvasás saját mérése nem elég: a modell kapu- és koherenciarésze (vagy a kiolvasás nem klasszikus viselkedése, R4) is eltér a géptől, vagy a gép túl szeszélyes | **negatív eredmény, közlendő**; a hibaköltségvetés (F3) megmondja, merre érdemes továbbmenni |

A küszöb, a végpont, a modell és a blokkszám a mérés ismeretében nem módosítható; bármely további blokk csak kiegészítő
(mint a C9). A Fázis 11 eredménye változatlanul közölve marad.

### 8.4 Amit a pilot után, a befagyasztáskor kell véglegesíteni — és csak ezt

- a blokk elemeinek pontos lövésszámai a mért költség alapján (például a mérés utáni kalibráció 2048 vagy 4096 lövéssel),
  úgy, hogy a 2 napos ütem a 80%-os szabály alatt maradjon;
- a koherencia-próba késleltetései; ha a szolgáltató a késleltetést vagy a tükör-áramkört nem fogadja el, a tétel kimarad;
- **ha a job belső sorrendje nem ellenőrizhető** (R1): a H12 modellje a mérés előtti és utáni kalibráció összegéből számolt
  mátrixot használja (MS-együtt) — ezt a befagyasztás rögzíti, a sorozat előtt;
- kódhiba javítása (például ha az önellenőrzés elbukik, vagy a mentés hiányos).

**Véglegesítve a pilot után (2.1.0; a részletek az 5.7 fejezetben):** a lövésszámok változatlanok; a késleltetések 20 µs
(visszhang) és 50 µs (T1); a tükör-áramkör és a koherencia-próba marad; **a H12 modellje az MS-együtt**; a mérő kód nem
változott, a protokoll három új kulcsa (`h12_model`, `h12_min_blocks`, `interim_ucl_level`) a fenti szabályt és a 7. fejezet
2. és 6. pontját rögzíti.

---

## 9. Hardveres terv és kvóta

### 9.1 Költség (becslés az E3-ból; a pilot méri újra)

| Egység | Tartalom | Költség (becslés) |
|---|---|---|
| **Pilot (P0)** | egy blokk (5.2) + híd-mérés (Estimator nyers 15 s + TREX 24 s) | 30 + 39 = **~69 s** |
| **Sorozatblokk (J1…J24)** | egy blokk (5.2) | 98 304 × 0,305 ms = **~30 s** |

A kapu a becslés 1,25-szörösével számol (mint a Fázis 11-ben). Ha a pilot a lövésenkénti költséget > 20%-kal eltérőnek
méri, a lövésszámokat a befagyasztás előtt újraszámoljuk (8.4).

### 9.2 Ütemezés

| Lépés | Mikor (javaslat) | QPU |
|---|---|---|
| 12.A-min: a pilothoz szükséges kód és tesztek (10. fejezet) | 2026 december | 0 s |
| **P0** (pilot + híd-mérés) | amint a 12.A-min kész; a pontos nap a szerző döntése | ~69 s |
| 12.A-teljes: elemző kód, adatcsomag; a pilot kiértékelése; `protocol-f12-frozen` | a pilot után | 0 s |
| **J1 … J24**, 2 naponként | 2027 január első hetétől (például 01-05 → 02-20); a 2026-12-24 és 2027-01-01 közötti ünnepi időszakban nem indul blokk | 24 × ~30 s |
| közbenső pillantás a szórásra (7. fejezet) | a J10 után (például 01-23) | 0 s |
| `TR-F12`, `v1.2.0`, adatrekord | a sorozat után | 0 s |

- **A keret.** Ma (2026-12-09) a Fázis 11 használatából becsülve ~195 s van a gördülő keretben, és 12-24-re teljesen
  kifut (E17). A sorozat állandósult állapotában 14 blokk esik egy 28 napos ablakba: 14 × 30 = 420 s (70%); a blokkonkénti
  kapu a legszorosabb ponton 13 × 30 + 1,25 × 30 ≈ 428 s-mal számol — a 480 s alatt. **A tényleges kapu mindig az élő
  `service.usage()`**, nem ez a számítás.
- **A közölt kalibrációra nem várunk** (a Fázis 11-ben a C7 négy napot várt, mert a pár adatait tíz napig nem mérték
  újra): az életkort rögzítjük, és az eredményt a legfeljebb 48 órás közölt kalibrációjú blokkokra külön is közöljük (F8).
- A Fázis 11 többi szabálya változatlan: minden blokk előtt friss `--dry-run` és a szerző külön jóváhagyása; nincs
  automatikus futtatás (ADR-0008); megszakadt blokkot nem „fejezünk be”, hanem újra futtatjuk; kimaradt blokkot aznap
  nem pótolunk, az ütem tolódik; ha az `ibm_kingston` megszűnik, másik eszközre nem váltunk; a QPU-optimalizálót nem
  használjuk.

---

## 10. Szükséges kódváltozások (kvóta nélkül)

A Fázis 11 kódja, adatai és befagyasztott protokollja **nem módosul**; a Fázis 12 külön modulokat, protokollt és
adatkönyvtárat (`docs/figures/data/f12/`) kap.

**12.A-min — a pilot előtt:**

| # | Változás | Megjegyzés |
|---|---|---|
| K1 | `vqebd.heron_jit` — a protokoll (ujjlenyomat a meglévő `protocol_fingerprint`-tel); a kalibráló, a mérő-, a tükör- és a koherencia-áramkörök; a kiolvasási mátrix becslése a gyakoriságokból | tiszta függvények, hardver nélkül tesztelhetők |
| K2 | Energia a bitstring-gyakoriságokból (Z- és X-bázisú tagcsoportok, a fizikai qubitekre leképezve), Pauli-tagonkénti értékek, a saját mátrixszal enyhített energia | **konvenció-teszt:** a teljes Sampler-út egy olyan Aer-szimulátoron, amelynek a két qubitje eltérő és aszimmetrikus kiolvasási hibát kap az Aer saját `ReadoutError`-jával — a qubitek felcserélése vagy a mátrix megfordítása (0→1 ↔ 1→0) néhány mHa-t tolna a modellen, és egy közös konvenciójú zárt hurok nem venné észre |
| K3 | Az egzakt modellszámítás és a modellek (5.3) | teszt: az egzakt MK mintavételi hibán belül egyezik a Fázis 11 mintavételes MK-jával |
| K4 | `scripts/run_heron_jit_blocks.py` — blokkfuttató a `run_heron_blocks.py` mintájára: egyetlen Sampler-job, `--dry-run`, kvótakapu, felülírás-tilalom, azonnali és atomi mentés (a lövésenkénti `BitArray` is), a végleges QPU-idő megvárása, az önellenőrzés (5.2), a pilot híd-mérése; az előrejelzés-fájl megírása és a commit ellenőrzése (8.2); a sorozathoz a `FROZEN`-ellenőrzés | a Fázis 11-ben megtanult védelmek (TR-F11 14.3, 22.) öröklődnek |
| K5 | Zárt hurkú teszt „virtuális eszközzel” (ismert kiolvasási mátrix, ismert kapuzaj a tükör-áramkörhöz) | az E5 és az E10 tesztelt változata |

**12.A-teljes — a pilot után, a sorozat előtt:**

| # | Változás | Megjegyzés |
|---|---|---|
| K6 | `vqebd.heron_jit_analysis` + `scripts/analyze_heron_jit.py` — a H12 (a meglévő `tost_equivalence`-szel), a megállási szabály (7. fejezet), az F1–F8 táblázatai | **a sorozat előtt megírva, szintetikus adaton tesztelve** |
| K7 | `scripts/heron_jit_power.py` — a 3. fejezet számításai (köztük az E12–E17) reprodukálható, tesztelt formában | a befagyasztás előtt újrafuttatva; az eltéréseket a terv javítja |
| K8 | Az adatcsomag (5.6): JSON Schema és angol `SCHEMA.md`; a futtatott ISA-áramkörök mentése; `scripts/export_f12_tidy.py`; angol adat-`README`; a Fázis 11 adatának sémája és CSV-exportja | teszt: minden blokkfájl megfelel a sémának; az energiák a CSV-ből is visszaszámolhatók; a Fázis 11 fájljai bájtra változatlanok |
| K9 | `TP-F12`; README / CHANGELOG / mesterterv; a szakirodalmi pozicionálás kiegészítése (a 4.4 művei a `gen_references.py`-on át) | az irodalmi rész továbbra sem szisztematikus áttekintés |
| K10 | *(nem feltétel)* A történeti kalibrációs idősor lekérdezése és leíró elemzése (5.4) | csak olvasás, 0 QPU-s; hamis (fake) backenddel tesztelve; a valódi lekérdezés a szerző jóváhagyásával |

**12.A-javítás (2.2.0) — a részletes átnézés után, a befagyasztás előtt** (5.8; mind kvóta nélkül, tesztekkel):

| # | Változás | Megjegyzés |
|---|---|---|
| K11 | A futtató **helyreállító módja** (`--recover`): a szolgáltatónál lefutott jobot az azonosítójával kéri le, vagy a már mentett gyakoriságokból fejezi be a blokkot — beküldés ebben a módban nem lehetséges. A beküldéskor írt részleges fájl rögzíti az előrejelzés-fájl kivonatát és commitját | lefutott jobot nem mérünk újra (6. fejezet) |
| K12 | A futtató a következő blokkot megtagadja, ha az előző önellenőrzése elbukott; ha a kiértékelés a job után hibára fut, a mért adat megmarad, és a blokk helyreállító módban befejezhető | a kiértékelő függvény nem változik |
| K13 | A blokkfájl rögzíti a tényleges végrehajtási beállításokat (a Sampler beállításai, `rep_delay`), a szoftververziókat és a kód commitját; a közölt kalibráció pillanatképe a qubitpár minden kapujának hibáját és időtartamát tartalmazza | a zajmodell az adatcsomagból újraépíthető; a pilot fájljai nem változnak (az új mezők nem kötelezők) |
| K14 | **Az áramkörök kivonatjegyzéke** (`circuits/MANIFEST.json`, a pilot áramköreiből): sorozatblokk csak akkor fut — szárazfutásban sem —, ha a most felépített áramkörök kivonata egyezik a jegyzékkel | „minden blokk ugyanazt futtatta” (5.6) előre biztosítva, nem utólag ellenőrizve; ha a szolgáltató úgy változtat az eszközön, hogy az áramkörök nem építhetők újra, az R12 szerinti dokumentált eltérés, a szerző döntésével |
| K6 kiegészítése | Az elemző kód: befejezetlen sorozatra nincs ítélet; lezárási nyilatkozat; csak szabályos nevű, egyedi jobazonosítójú, időrendben álló, átment önellenőrzésű blokk; pontosan a három geometria; a mentett kiértékelés teljes újraszámolása; az É1–É8 vizsgálatok | a 7–8. fejezet szabálya nem változik |

**A K11–K14 részletei** (a kódban és a tesztekben rögzítve; [`TP-F12`](../testing/TP-F12_heron_jit.md) TC-1221–1229):

- **A futtató kilépési kódjai:** 0 — a blokk kész; 2 — a kvótakapu megtagadta; 3 — az önellenőrzés elbukott (a fájl
  megvan, a sorozat áll); 4 — a kiértékelés a job után hibára futott (a mért gyakoriságok a részleges fájlban vannak);
  5 — az eredmény nem érkezett meg. A 4-es és az 5-ös után a teendő mindig a `--recover`, nem az újramérés.
- **A megőrzött kísérletek neve** pontosan `jN_megszakadt_K.partial.json` (a szolgáltatónál eredmény nélkül véget ért
  job részleges fájlja) és `jN_onellenorzes_K.json` a hozzá tartozó `jN_onellenorzes_K_shots.npz` fájllal (bukott
  önellenőrzés); K = 1, 2, … A futtató más néven nem ismeri fel őket, az elemző más, blokkfájlnak látszó névre megáll.
  Amíg egy blokknak `jN.partial.json` fájlja van (befejezetlen blokk), sem új futás, sem elemzés nem indul.
- **A naiv jóslatok kötése:** sorozatblokk csak olyan előrejelzés-fájllal küldhető be, amelynek naiv jóslata (8.3)
  minden korábbi blokk kimenetéből készült; ha egy korábbi blokk az előrejelzés megírása után változott (például
  megismételtük), friss szárazfutás kell.
- **A blokkok csak a projekt rögzített konténerképében futnak.** Az áramkörök kivonata a kép `PYTHONHASHSEED=0`
  beállítása mellett reprodukálható; más környezetben a jegyzék-ellenőrzés (K14) megtagadja a futást — ez szándékos.
- **A lezárási nyilatkozatból a kód ennyit ellenőriz:** az ok a négy felsorolt egyike; az utolsó mentett blokkra szól;
  a kelte későbbi az utolsó blokk jobjánál; a határnapra hivatkozó lezárás a határnap (2027-04-30) előtt nem
  fogadható el. A másik három ok valódiságát a nyilatkozat szövege és a szárazfutások naplója igazolja, nem a kód.

**Ellenőrizve (2026-12-09, kvóta nélkül).** A futtató és az elemző valódi kódja együtt, virtuális eszközön, szimulált naptárral (blokk kétnaponként 2027-01-04-től), két teljes, 24 blokkos menetben futott le. Mindkettőben: elveszett eredmény → `--recover` 60 órával később (J3); bukott önellenőrzés → megőrzés → ismétlés (J7); a szolgáltatónál hibára futott job → megőrzés → új futás (J12); kiértékelési hiba → `--recover` a mentett gyakoriságokból (J15). A 26 beküldés a 24 blokk, a J7 ismétlése és a J12 új futása: lefutott jobot egyszer sem kellett újramérni. **(1) A valódi gép nagyságrendjének megfelelő kiolvasási hibával** (0,6–1,5%): a 10. blokk utáni pillantás nem állít meg (szórás 4,1 / 2,6 / 2,3 mHa, a küszöb 6,63); 15 blokknál lezárva nincs ítélet, 16-nál van; 23 blokknál „folyamatban”; 24-nél az ítélet „egyenértékű” (eltérés +1,0 / −0,3 / −0,3 mHa, szórás 4,2 / 2,7 / 2,2 mHa) — ahogy kell, mert itt a „gép” zaja maga a modell. Mind a 62 ellenőrző lépés a várt eredményt adta. **(2) A valódinál kb. tízszer nagyobb kiolvasási hibával** a 0,735 Å szórása 10 blokk után 8,0 mHa lett, a pillantás megállított, és az ítélet a 24. blokkig „nem igazolható” maradt. Hat ellenpróba a kész könyvtár másolatán (átírt gyakoriság, átírt kiértékelés, átírt előrejelzés, álnevű fájl, hézag, másolt blokk) mindkét menetben megállította az elemzőt; minden fájl megfelel a sémának és a jegyzéknek; az exportáló lefut. A (2) menetben egy szárazfutás egyszer átmeneti fájlzárolási hibával megtagadta a futást (a kémiai könyvtár ideiglenes fájlja; közben két másik konténer tesztet futtatott); ez a beküldés előtt történik, a szárazfutás megismétlendő, adat nem veszhet el; az (1) menetben, egyedül futva nem fordult elő. **A helyreállítás útja a valódi felületen**, csak olvasással (0 QPU-s): a pilot kész jobja új folyamatból, az azonosítójával lekérve `DONE` állapotú; a 17 gyakoriságtábla és a három végrehajtási szakasz egyezik a mentettel. **Amit nem lehet előre ellenőrizni:** meddig őrzi a szolgáltató egy lefutott job eredményét — a helyreállítást ezért a megszakadás után haladéktalanul el kell végezni. A virtuális eszköz nem az `ibm_kingston`: a főpróba a kód és az eljárás együttműködését igazolja, nem a gép viselkedését.

---

## 11. Lépések és elfogadási kritériumok

| Lépés | Tartalom | Kvóta | Jóváhagyás |
|---|---|---|---|
| **12.0** | Ennek a tervnek a jóváhagyása (14. fejezet) — **megtörtént 2026-12-09-én** | 0 s | **szerző** |
| **12.A-min** | K1–K5, tesztek; szárazfutás — **kész (2026-12-09)** | 0 s | a terv jóváhagyása után |
| **12.B0** | a pilot (P0, híd-méréssel); kiértékelés — **megtörtént 2026-12-09-én (67 s; 5.7)** | ~69 s | **szerző** (friss szárazfutás után) |
| **12.A-teljes** | K6–K9 (K10 nem feltétel); a 8.4 technikai elemeinek véglegesítése — **kész (2026-12-09), két kivétellel:** a K9-ből a szakirodalmi kiegészítés még hátravan (nem feltétele a befagyasztásnak), a K10 nem készült el | 0 s | — |
| **12.A-javítás** | a részletes átnézés (5.8) megállapításainak lezárása: K11–K14, a K6 kiegészítése, a terv 2.2.0 pontosításai — **a szerző 2026-12-09-én jóváhagyta az elkészítését; a kész változat a szerző átnézésére vár** | 0 s | **szerző** |
| **12.A-fagyasztás** | git-címke `protocol-f12-frozen`, `docs/figures/data/f12/FROZEN`: a blokk tartalma, a H12, a 7. fejezet szabálya, az F1–F8 lista | 0 s | **szerző** |
| **12.B** | a sorozat: J1 … J24; a J10 után a közbenső pillantás | 24 × ~30 s | **szerző, blokkonként** |
| **12.C** | a végleges `TR-F12`; README / CHANGELOG; `v1.2.0`; az adatrekord | 0 s | szerző |

| AC | Kritérium |
|---|---|
| AC-12.1 | A bitstringekből számolt energia a szimulátoron ugyanabból a gyakoriságból megegyezik az Estimator-út értékével; az egzakt MK mintavételi hibán belül egyezik a Fázis 11 MK-jával |
| AC-12.2 | Zárt hurkú teszt: ismert kiolvasási mátrix mellett az MS-előtte eltérése statisztikailag nulla; egy elrontott „közölt” mátrix torzítását az elemzés kimutatja. A konvenció-teszt zöld: a felcserélt qubitekkel vagy megfordított mátrixszal számoló változat **elbukik** |
| AC-12.3 | Az elemző szkript szintetikus adaton: ismert egyenértékűséget kimutat, ismert eltérést elutasít; a megállási szabály pontosan a 7. fejezet küszöbénél lép életbe |
| AC-12.4 | Egyetlen blokk sem lépi át a 80%-os használatot; a kapu tesztelt (`--dry-run`, kimerült kvóta, hiányzó engedély, hiányzó `FROZEN`, létező kimenet) |
| AC-12.5 | A `protocol-f12-frozen` címke megelőzi a J1-et; minden sorozatblokk előrejelzés-fájljának commitja megelőzi a saját jobját (a commit-időbélyeg és a job `created` időbélyege igazolja) |
| AC-12.6 | Minden blokkhoz mentve: a nyers bitstring-gyakoriságok és a lövésenkénti adat, a két saját kalibráció, a közölt kalibráció pillanatképe és életkora, a végrehajtási időszakaszok, az áramkörök kivonata, az előrejelzés commitja |
| AC-12.7 | A H12 a 8.1 szabálya szerint, betű szerint kiértékelve; a megállási szabály betű szerint alkalmazva; az F1–F8 mind közölve; a pilot adata a próbában nem szerepel |
| AC-12.8 | A `TR-F12` minden korlátot kimond (12. fejezet) |
| AC-12.9 | A Fázis 11 befagyasztott elemei változatlanok: a `PROTOCOL` ujjlenyomata, a `FROZEN` és az `analysis.json` elsődleges része bájtra azonos |
| AC-12.10 | Az adatcsomag (5.6) teljes: minden blokkfájl megfelel a sémának; a lapos CSV-ből a projekt kódja nélkül visszaszámolt energiák egyeznek a blokkfájlokéval; az áramkörök kivonata minden blokkban egyezik; a Fázis 11 adata is le van írva és exportálva |

---

## 12. Kockázatok és korlátok

| # | Kockázat / korlát | Kezelés |
|---|---|---|
| R1 | A job belső sorrendje vagy időzítése nem az, amit feltételezünk: a „mérés előtti” kalibráció nem biztosan a H₂-mérés előtt fut | a pilot az `execution_spans` alapján ellenőrzi; ha nem ellenőrizhető, a H12 modellje az összevont mátrixot használja (8.4), és ezt korlátként közöljük (az egész job ~30 másodperc) **(2.1.0: bekövetkezett — a pilotban a 8192 lövéses kalibráció a H₂-méréssel összefésülve futott, a 2048 lövéses „utáni” készlet pedig egy korábbi szakaszban; a 8.4 szabálya életbe lépett, 5.7.)** |
| R2 | A Sampler lövésenkénti költsége eltér az Estimatorétól | a pilot újraméri; 20% fölött újraszámolás a befagyasztás előtt; a kapu az élő használatot nézi |
| R3 | **Az „egyenértékű” ítélet akkor is elmaradhat, ha a hipotézis igaz** (a szimuláció szerint 24 blokkal ~24% eséllyel, E16) | előre kimondva; a fő szám és az intervalluma az ítélettől függetlenül közölve; a megállási szabály a reménytelen esetet korán jelzi **(2.2.0: az esély feltételes szám — akkor érvényes, ha a Fázis 11 becslései pontosan igazak, a blokkok függetlenek és a geometriák eltérései nem függnek össze [a Fázis 11-ben erősen összefüggtek]. Ha a pilot egyetlen blokkjában mért +4,7 mHa a valódi átlag volna akár egy geometrián is, az „egyenértékű” ítélet esélye gyakorlatilag nulla: 24 blokknál a 90%-os intervallum fél szélessége ~1,5 mHa, tehát az ítélethez az átlagnak kb. ±1,5 mHa-n belül kell lennie; ±4,5 mHa-n kívül „nem egyenértékű”, a kettő között „nem eldönthető”. A legvalószínűbb kimenet ezért nem az „egyenértékű”; a közlést úgy kell felépíteni, hogy negatív vagy nem eldönthető eredménnyel is hasznos legyen — hibaköltségvetés, F1, F4, adat.)** |
| R4 | A kiolvasás nem írható le klasszikus tévesztési mátrixszal (állapotfüggő hatások) | a kísérlet ezt teszteli; a maradékot a Pauli-tagonkénti bontás (F3) mutatja; az F3 értelmezésénél kimondva |
| R5 | A kalibráló áramkörök előkészítési hibája (az X kapu hibája ~0,02%) beleszámít a „kiolvasási” mátrixba | elhanyagolható az ~1%-os kiolvasási hibához képest; kimondva |
| R6 | A tükör-áramkör a koherens hibák egy részét kioltja, a koherencia-próba két pontból áll | mindkettő **diagnosztika**, nem végpont és nem modellbemenet **(2.2.0: a visszhang-próba a két csatolt qubiten egyszerre fut, ezért a qubitek közti [ZZ] kölcsönhatást nem oltja ki — a közölt T2 durva hibáját jelzi, de egy néhány százalékpontos, mindkét qubiten hasonló hiány nem bizonyítja, hogy a közölt T2 hibás. A tényleges késleltetések a 16 dt-s rács miatt 19,968 µs és 49,984 µs.)** |
| R7 | A koherencia-próba késleltető utasítását vagy a tükör-áramkört a szolgáltató nem fogadja el | a szárazfutás és a pilot kideríti; ha nem megy, a tétel kimarad (8.4), a többi változatlan |
| R8 | A kapu- és koherenciarész közölt adat marad; egy hibás közölt érték (B8) a modellt elviheti, és növeli a szórást | MS-fix változat és F8; a koherencia-próba jelzi; az életkor rögzítve. A H12 a közölt kapuadatokkal együtt teszteli a modellt — ez a kérdés része, nem hiba |
| R9 | Sok leíró összevetés készül — a véletlenből is adódhat „érdekes” minta | a közlendő eredmények előre felsorolva (F1–F8); szignifikanciát csak a H12-re állítunk |
| R10 | A blokkok nem függetlenek (lassú sodródás): az intervallum a valóságosnál szűkebb lehet | 2 napos távolság; F6 (autokorreláció) közölve, és ha jelentős, korlátként kimondva **(2.2.0: előre megnevezett vizsgálatok: É2, É3; a „jelentős” helyett rögzített megfogalmazás — 6. fejezet. Független szimuláció szerint 0,4-es autokorrelációnál a téves átmenés esélye geometriánként ~14% az 5% helyett, és 24 blokkból ez megbízhatóan nem mutatható ki: ez a vizsgálat legfontosabb statisztikai korlátja.)** |
| R11 | A befagyasztás a pilot **után** történik: a pilot eredménye befolyásolhatná a tervet | a kérdés, a mérce, a modell és a blokkszám **most** rögzül (7–8. fejezet), a szerző jóváhagyásával; a pilot után csak a 8.4 négy technikai eleme véglegesíthető; a pilot adata a próbában nem szerepel **(2.2.0: egyetlen modellt érintő elem rögzült a pilot után — hogy a job melyik saját kalibrációs készletéből számol a H12 —, a 8.4 pilot előtti szabálya szerint; a részletek, a szabály szó szerinti szövegének és alkalmazásának különbsége és a pilot ide vágó számai az 5.8-ban, a másik választás eredménye az É1-ben.)** |
| R12 | Az eszköz megszűnik, hosszan áll, vagy a szolgáltató felülete változik (a rögzített qiskit-ibm-runtime 0.41.1 mellett) | minden blokk előtt szárazfutás; eszközt nem váltunk; a 7. fejezet 6. pontja; környezetváltás csak dokumentált eltérésként |
| R13 | A terv, a kód és az elemzés MI-munka; a bírálat is MI-től származik; **nem lektorált**; külső előregisztráció nincs | `AI_DISCLOSURE.md`; a szerző dönt; emberi visszajelzés kérése (13. fejezet) **(2.2.0: a befagyasztott terv külső, harmadik fél által őrzött időbélyege [például Zenodo- vagy OSF-rekord az első sorozatblokk előtt] és legalább egy hozzáértő ember átnézése a publikálhatóságot érdemben javítaná — mindkettő a szerző döntése, 13. fejezet.)** |
| R14 | Egy eszköz, egy qubitpár, 2 qubit, H₂, egy időszak; két qubiten a modell nem takarít meg QPU-időt | a közlés nem állíthat általános érvényt; az érték diagnosztikai és módszertani |
| R15 | A 3. fejezet számai előzetesek; a szimulációk paraméterei feltevések (a Fázis 11 kilenc blokkjából) | K7: tesztelt szkript, a befagyasztás előtt újraszámolva |
| R16 | Az újdonság szűk: a futás előtti saját mérés haszna a qubit-leképezésnél ismert (4.4); a keresés nem szisztematikus, a műveket ember nem olvasta | a közlés nem állít új módszert: benchmark- és validálási tanulmány; szisztematikus keresés és emberi megerősítés a publikálás előtt |
| R17 | Az MS-előtte bemenete a jobon belül keletkezik, tehát nem a job előtt leírt szám | a 8.2 kezeli: a kapu-rész a job előtt commitolva, a számítás szabad paraméter nélküli, a kód befagyasztva |
| R18 | **A terv fő kérdése négy átnézés alatt többször változott** (0.1.0 → 0.2.0 → 0.4.0 → 2.0.0), mindig MI-javaslatra; a túltervezés maga is kockázat | a 2.0.0 a legegyszerűbb, a szerző eredeti ötletéhez és a Fázis 11 mércéjéhez legközelebbi változat; a jóváhagyás után a kérdés csak új *mérési* tény (a pilot technikai eredménye, 8.4) alapján módosul, újabb MI-átnézés alapján nem |
| R19 | A H₂-energia az optimális paramétereknél az áramkör kis koherens hibáira csak másodrendben érzékeny, és a tükör-áramkör is kioltja egy részüket: egy „egyenértékű” eredmény a modellnek csak az inkoherens és kiolvasási részét igazolná ezen a mennyiségen | kimondva; a Pauli-tagonkénti eltérések (F3) intervallummal közölve; optimumtól eltérő paraméterű mérés a blokkba nem került (a 8.4 nem engedi a blokk bővítését a pilot után) — későbbi vizsgálat tárgya |
| R20 | Az 1,5 és a 2,0 Å-nél a ±3,0 mHa küszöb akkora, mint a modell teljes kapu- és koherenciarésze; ott a próba keveset mond a kapumodellről | az MS-ideális összehasonlító modell (É6) megmutatja; a küszöb a Fázis 11-ből örökölt, nem módosítjuk; a közlés geometriánként külön értelmezi az eredményt |
| R21 | A beküldés időzítése és a sorozat korai lezárása a szerző kezében van, aki minden blokk után látja az eredményt | 8.2/5 (időzítési szabály), 7. fejezet 6. pont (kimerítő lista, határnap, írásos nyilatkozat); a blokkszám rögzített; a `TR-F12` minden szárazfutást, elvetett előrejelzést és megismételt blokkot felsorol |

---

## 13. Párhuzamos sáv QPU-idő nélkül

A korábbi megvitatások egyik megállapítása: a projekt legszűkösebb erőforrása nem a QPU-idő, hanem a **külső, emberi
visszajelzés** (a Fázis 11 R6 javaslata — emberi statisztikus bevonása — nem teljesült, és ezt a tervet is csak MI-k
bírálták). A kódolással és a mérésekkel párhuzamosan:

1. a Fázis 11 negatív eredményének rövid (1–2 oldalas), angol nyelvű összefoglalója a már kiadott `v1.1.0` anyagból, és
   a Fázis 11 adatának angol leírása (K8) — a jegyzőkönyvek csak magyarul vannak, enélkül emberi visszajelzés nem kérhető;
2. ezzel és a jelen terv 7–8. fejezetével **egy-két hozzáértő ember megkeresése** (kísérleti kvantumszámítás, ill.
   statisztika), lehetőleg a befagyasztás előtt;
3. a visszajelzés rögzítése és a terv ennek megfelelő javítása — a befagyasztásig.

**Állapot (2.2.0, 2026-12-09):** emberi szakértő a tervet eddig nem látta; az 1. pont angol összefoglalója nem készült
el (a Fázis 11 adatának angol leírása igen). A bírálói szemű MI-átnézés (5.8) szerint a publikálhatóság legnagyobb
kockázata nem az MI-használat közlése, hanem az, hogy a fizikát és a statisztikát hozzáértő ember nem ellenőrizte. Két
további, a szerző döntésére váró lépés: (4) a befagyasztott terv **külső időbélyege** az első sorozatblokk előtt (például
Zenodo-rekord a `protocol-f12-frozen` címkéről); (5) a befagyasztott protokoll és az elemzési terv 2–4 oldalas, önálló
**angol** változata.

A mérés a visszajelzésre nem vár: ha a befagyasztásig nem érkezik, a sorozat elindul. Ez a mesterterv 10. fázisához
(közösségi visszacsatolás) kapcsolódik; hogy megtörténik-e és hogyan, a szerző döntése.

---

## 14. A szerző döntései

**A szerző 2026-12-09-én az alábbi hét kérdés mindegyikében döntött:** a javaslatokat elfogadta, a 2. kérdésnél a két
felkínált lehetőség közül a 24 blokkot választotta. A táblázat a döntést és az elvetett alternatívát mutatja.

**Az irányról korábban, ugyanazon a napon:** a munka a meglévő repóban folytatódik, `v1.2.0` kiadásként; a menet az egyszerűsített terv
(4.6). **Korábbról érvényes (2026-12-01):** az adatcsomag és a külön Zenodo-adatrekord CC BY 4.0 licenccel; az emberi
visszajelzés kérése; eszköz, qubitpár, geometriák, kvótaszabály és blokkonkénti jóváhagyás a Fázis 11 szerint.

| # | Kérdés | Döntés (2026-12-09) | Elvetett alternatíva |
|---|---|---|---|
| 1 | A megerősítő kérdés: H12 (8.1) — a futás előtti saját kiolvasási méréssel a modell megfelel-e a Fázis 11 mércéjének (mindhárom geometrián a 90%-os intervallum ±3,0 mHa-en belül) | **igen** | csak a 0,735 Å legyen a mérce (nagyobb esély, de eltér a Fázis 11 szabályától) |
| 2 | A sorozat mérete | **24 blokk** (~76% esély az „egyenértékű” ítéletre, ha a hipotézis igaz; vége ~02-20) | 20 blokk (~63%; vége ~02-12) — az iránydöntéskor ez szerepelt |
| 3 | Megállási szabály a 10. blokk után, csak a szórás alapján (7. fejezet) | **igen** | nincs közbenső pillantás (a sorozat mindenképp végigmegy) |
| 4 | A blokk tartalma (5.2): kalibráció előtte és utána, H₂-mérés, egy tükör-áramkör, kétpontos koherencia-próba; a változó ellenőrző áramkör és a kalibráló mini-jobok nélkül | **igen** | a diagnosztika (3–4. tétel) nélkül (~27 s/blokk), vagy a változó ellenőrző áramkörrel (+~2,5 s) |
| 5 | Pilot híd-méréssel (Estimator nyers + TREX, +39 s) | **igen** | híd-mérés nélkül (~30 s) |
| 6 | Időzítés: a pilot, amint a hozzá szükséges kód kész (december); a sorozat 2027 január első hetétől | **igen** | a sorozat is azonnal a pilot után (az ünnepekre is esnének blokkok) |
| 7 | QPU-idő nélküli előtanulmány a történeti kalibrációs adatokból (5.4) | **igen, de nem feltétele a pilotnak** | nem |

**A jóváhagyás a tervre vonatkozik, nem egyetlen hardveres blokk beküldésére sem:** minden blokk előtt külön `--dry-run` és
a szerző külön igenje kell, ahogy a Fázis 11-ben.

---

## 15. A dokumentum változásai

| Verzió | Dátum | Változás |
|---|---|---|
| 0.1.0 | 2026-11-27 | Első tervezet: saját kiolvasási mátrix ugyanabban a jobban; két megerősítő kérdés; 1 pilot + 20 blokk. Egy független MI-ellenőrző újraszámolta a számait (öt kisebb pontatlanság, hét tervezési gyengeség — javítva). |
| 0.2.0 | 2026-11-27 | A szerző kérésére az AiaszAI-vel megvitatva (két kör) és átdolgozva: kétszakaszos felépítés; a megerősítő kérdés időbeli előrejelzés lett; tükör-áramkör, koherencia-próba, kalibráló mini-jobok; előre rögzített döntési szabály a blokkszámra; párhuzamos, QPU nélküli sáv. A megfontolt és elvetett irányok: 4.2. |
| 0.3.0 | 2026-11-28 | A szerző kérésére második iránykeresés az AiaszAI-vel, ezúttal a terv ismerete nélkül, majd visszaegyeztető kör (4.3) és célzott irodalmi ellenőrzés (4.4). A fő irány nem változott. Új: az újdonság szűkebb megfogalmazása; QPU-idő nélküli előtanulmány a történeti kalibrációs adatokból (5.4, K9); lövés- és bizonytalansági költségvetés (5.2); a döntési szabály pontos számítása és a hiányzó blokk esete (7. fejezet, 7–8. pont); a kezdés időpontja mint külön döntés (9.2); új megfontolt irányok (4.2 I–K); R16–R17; a 14. fejezet 9–11. kérdése. |
| 0.4.0 | 2026-12-01 | A szerző kérésére az MI (Claude, a terv írója, új munkamenetben — nem független) újra átnézte a tervet; a döntési szabályt a Fázis 11 adataiból vett paraméterekkel szimulálta (E12–E15), majd a szerző kérésére a javaslatok alapján átdolgoztuk (4.5). Fő változások: pontossági döntési szabály (7.); elsődleges végpont a kiolvasás szintjén (5.5), az energiaszintű kérdés rögzített sorrendben második (8.1, H12a → H12b); viszonyítási alap az MKa; naiv jóslatok (B13, 5.3) és változó ellenőrző áramkör (5.2, F10); előrejelzés-commit már az 1. szakaszban; adatcsomag (5.6, K10–K11, AC-12.10); külön pilot decemberben, 10 blokkos sorozat 2027 januárjában (9.2); R18–R20; a 14. fejezet 2., 3., 6., 9. kérdése módosult, a 12. új. |
| 1.0.0 | 2026-12-01 | A szerző jóváhagyta a 0.4.0 tervet: a 14. fejezet minden javaslatát elfogadta. Tartalmi változás nincs; a státusz és a 14. fejezet döntési sora frissült. |
| 2.0.0 | 2026-12-09 | A szerző kérésére negyedik átnézés (hibakeresés; a leghasznosabb, legkézzelfoghatóbb irány), majd a szerző döntése alapján egyszerűsítés (4.6). **A fő kérdés változott:** H12 — a futás előtt, ugyanabban a jobban mért saját kiolvasási mátrixszal a modell megfelel-e a Fázis 11 mércéjének (±3,0 mHa, mindhárom geometria). Két szakasz helyett egy rögzített méretű sorozat (javaslat: 24 blokk), megállási szabály a 10. blokk után; a pilot minimális kóddal megelőzi a kód nagy részét és a befagyasztást; egyszerűbb blokk (~30 s; a változó ellenőrző áramkör és a mini-jobok nélkül); a modell bemenete csak a mérés előtti kalibráció. A korábbi megerősítő kérdés (a kalibráció érvényességi ideje) leíró lett (F4). Az 5–14. fejezet újraírva; új: 4.6, E16–E17, R17–R18. A státusz ekkor újra TERVEZET. A terv verziószáma azért 2.0.0, mert a fő kérdés változott; a projekt célverziója változatlanul `v1.2.0`. |
| 2.0.0 (jóváhagyás) | 2026-12-09 | A szerző jóváhagyta a 2.0.0 tervet: a 14. fejezet mind a hét kérdésében döntött, a sorozat méretének a 24 blokkot választotta. Tartalmi változás nincs; a státusz, a 0. és a 7. fejezet blokkszámra vonatkozó megjegyzése, a 12.0 lépés és a 14. fejezet frissült. |
| 2.1.0 | 2026-12-09 | **A pilot utáni technikai véglegesítés (8.4), a befagyasztás előtt.** A pilot (P0) lefutott (67 s). Új 5.7 fejezet: a pilot öt kérdésének eredménye; a szolgáltató nem a beküldés sorrendjében futtat (az IBM dokumentációja megerősíti), ezért a 8.4 előre kimondott szabálya szerint **a H12 modellje az MS-együtt**; a lövésszámok és a késleltetések változatlanok. A kérdés, a mérce, a blokkszám, a megállási szabály és az F1–F8 lista nem változott. A 3. fejezet számai tesztelt kóddal újraszámolva (K7): egyeznek. A fejléc, az 5.3, a 7., a 8.1, a 8.4, a 11. és a 12. fejezet (R1) ennek megfelelően jelölve; a korábbi szöveg olvasható maradt. |
| 2.1.1 | 2026-12-09 | **A befagyasztás előtti végső ellenőrzés** (a szerző kérésére; 5.7 fejezet vége). A terv, a kód és a pilot adata újra összevetve: a számok egyeznek. Két hiányt az elemző kódban javítottunk, teszttel: megállás után a H12 ítélete a további blokkoktól függetlenül „nem igazolható” (7/3); az elemzés a mentett kiértékelést a nyers gyakoriságokból újraszámolja (8.2/3). Pontosítva: a híd-mérés leírása (5.7), a 8.1–8.2 szövege, a 11. fejezet lépéstáblája (a K9 szakirodalmi kiegészítése még hátravan). A kérdés, a mérce, a modell, a blokkszám, a megállási szabály, a mérő kód és a protokoll ujjlenyomata nem változott. |
| 2.2.0 | 2026-12-09 | **A befagyasztás előtti részletes átnézés** (a szerző kérésére, a publikálhatóságot szem előtt tartva; új 5.8 fejezet). Három független MI-ellenőrző a mérő kódot, a statisztikát és a tervet nézte át; számítási vagy mérési hibát nem találtak. Lezárva: a korai lezárás „külső oka” és a befejezetlen sorozat ítélete (7/6); az érvényes adat, a lefutott job és a bukott önellenőrzés szabálya (6.); a beküldés időzítése (8.2/5); a H12 táblázata az MS-együtt modellel, a „részben” leíró jellege, a geometriánkénti hármas jelölés (8.1). Kimondva: a H12 a modell kapu- és koherenciarészét teszteli (0., 8.1); a pilot két saját kalibrációs készlete nem egyezik (5.8). Új, előre megnevezett **leíró** érzékenységi vizsgálatok: É1–É8 (6.). A futtató biztonsági kiegészítései: K11–K14 (10.). Új korlátok: R19–R21; kiegészítve: R3, R6, R10, R11, R13. A futtató és az elemző együtt, 24 blokkos főpróbán ellenőrizve virtuális eszközön, a helyreállítás útja a pilot kész jobján, csak olvasással (10. fejezet vége). A cím „futás előtti” helyett „a méréssel egy időben végzett” kalibrációt mond. **A kérdés, a mérce, a modell, a blokkszám, a megállási szabály, az áramkörök, a kiértékelő függvény és a protokoll ujjlenyomata nem változott.** |

*Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc*
