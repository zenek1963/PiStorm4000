# PiStorm4000 Beta 1.0 · CAM R1

**PCB prototypu po kontroli reguł i zgodności ze schematem.** KiCad potwierdza pełną ciągłość połączeń. [Wykaz otwartych połączeń](Weryfikacja/Otwarte_polaczenia.csv) · [Raport DRC](Weryfikacja/DRC.json)

**[Pliki produkcyjne CAM R1 / Fabrication files](Produkcja)** · [ZIP do JLCPCB / Gerbers and drills](Produkcja/JLCPCB/PiStorm4000_Beta_1_0_CAM_R1_JLCPCB.zip) · [PCB Remark (EN)](Produkcja/JLCPCB/Uwagi_CAM_EN.txt)

W CAM R1 otwory dla 200 styków lutowniczych KEL J400 mają nominalnie Ø0,90 mm. / CAM R1 specifies a 0.90 mm nominal finished hole for each of the 200 KEL J400 solder contacts. [KiCad i raporty / KiCad and verification](Produkcja/PiStorm4000_Beta_1_0_CAM_R1_KiCad_i_kontrola.zip)

[Projekt KiCad](Hardware) · [Podgląd sześciu warstw](Warstwy.pdf) · [Wydanie Alfa V211.1](https://github.com/zenek1963/PiStorm4000/releases/tag/v211.1)

### Płytka

Jednopłytowa karta dla Amigi 4000 Desktop Rev.B z Raspberry Pi 3 Model A+. Zasilanie +5 V pochodzi ze złącza KEL. Trasowanie rozpoczęto od usunięcia całej miedzi trasowanej i pól V211.1. Na nowo rozmieszczono U2–U11 i C401–C410. Rezystor R370 przeniesiono bliżej wejścia FPGA, a C23 do węzła resetu. Zatrzaski adresowe U6–U9 znajdują się od spodu, po stronie gniazda KEL. W górnym gnieździe fabrycznej maliny pin 1 wypada na dole po prawej.

| Pomiar | Alfa V211.1 | Beta 1.0 |
|---|---:|---:|
| Odcinki miedzi trasowanej | 12438 | 10696 |
| Odcinki poza poziomem, pionem i 45° | 5373 | 0 |
| Przelotki | 2573 | 2058 |
| Zmierzone trasy KEL do pierwszego układu | 97 | 97 |
| Mediana długości tras KEL | 87,72 mm | 46,14 mm |
| Najdłuższa trasa KEL | 135,81 mm | 96,61 mm |
| Trasy KEL ponad 101,6 mm | 17 | 0 |

Długości obejmują miedź i pionowe odcinki między warstwami według założonego stosu V211. Najdłuższa zmierzona trasa Bety łączy J400.17 z U23.2 (P4000_KEL__BOSS). Pomiar kąta pojedynczego odcinka ma tolerancję 2 nm w projekcjach X i Y. Kierunki kolejnych odcinków oraz złącza rozgałęzień można sprawdzić w PDF i zestawieniu geometrii. [Tabela wszystkich pomiarów KEL](Weryfikacja/KEL_trasy.csv) · [Geometria miedzi](Weryfikacja/Beta_geometria.json)

### Warstwy i masa

| Warstwa | Przeznaczenie |
|---|---|
| F.Cu | Elementy, sygnały i lokalne doprowadzenia zasilania |
| In1.Cu | Główna płaszczyzna GND z lokalnymi przejściami GPIO3 i GPIO14, 1 spójny obszar |
| In2.Cu | Pole 3,3 V i sygnały |
| In3.Cu | Pole +5 V i sygnały |
| In4.Cu | Dodatkowa masa i trasy sygnałowe, 1631,88 mm ścieżek |
| B.Cu | KEL, elementy, sygnały i lokalne pole 1,2 V |

Na In1.Cu odcinek GPIO3 ma 19,53 mm, a GPIO14 ma 19,19 mm. Przy tych przejściach rozmieszczono przelotki masy. W raporcie podano odległość do najbliższego styku GND wzdłuż obu tras. Pomiar geometrii nie zastępuje pomiarów elektrycznych prototypu.

Weryfikacja łączności obejmuje każdy pad GND, +5 V, 3,3 V i 1,2 V. [Szczegóły zasilania i masy](Weryfikacja/Zasilanie_i_masa.json)

### Weryfikacja

| Kontrola | Wynik |
|---|---|
| Schemat względem V211.1 | Identyczna zawartość pliku i przypisania sieci do padów |
| Obrys i położenie złączy oraz otworów montażowych | Zgodne z V211.1. CAM R1 ma otwory stykowe J400 Ø0,90 mm i pola 1,40 mm |
| GPIO Raspberry Pi | 40/40 zgodnych styków |
| Mapowanie RTL względem CN651 A4000D Rev.B | 96/96 prób adresu, zapisu i odczytu |
| Niezgodności PCB ze schematem | 0 |
| Otwarte połączenia w KiCadzie | 0 |
| Pozostałe wpisy DRC | brak |
| ERC odziedziczonego schematu | Błędy 0, ostrzeżenia 17 |

Do przeglądu użyto KiCad 10.0.8. Test RTL obejmuje kolejność bitów. Integralność sygnałów, czasy po implementacji FPGA/CPLD, dobór gniazda Pi i uruchomienie sprzętu wymagają dalszej weryfikacji. Końcowe wsady Efinity i Xilinx ISE pozostają do wygenerowania. [Test RTL](Weryfikacja/CN651_RTL.json) · [Mapa GPIO](Weryfikacja/JGPIO_40.csv) · [Mechanika i porównanie schematu](Weryfikacja/Mechanika_i_schemat.json) · [ERC](Weryfikacja/ERC.json)

### Płytka bez Raspberry Pi

**Góra** · Po prawej przy górnej krawędzi widać puste gniazdo GPIO 2×20. Cztery otwory wokół niego pokazują miejsce montażu Pi 3A+.

![Górna strona PiStorm4000 Beta 1.0 z elementami i pustym gniazdem GPIO](PiStorm4000_Beta_1_0_3D_gora.png)

**Spód** · Długie, 200-stykowe złącze J400 łączy kartę ze złączem procesora Amigi 4000 Desktop Rev.B.

![Dolna strona PiStorm4000 Beta 1.0 ze złączem KEL i układami SMD](PiStorm4000_Beta_1_0_3D_dol.png)

Oba widoki pochodzą z KiCada. W kopii do wizualizacji dodano uproszczone bryły złącza KEL 8817-200-170S-F (J400), gniazda GPIO (JGPIO) i dławika Coilcraft XFL4020 (L1). Kształt KEL oparto na rysunku producenta. Wysokość gniazda GPIO przyjęto taką jak we wcześniejszym złożeniu z Pi. [Rysunek KEL P3D796](https://kelconnectors.com/wp-content/uploads/assets/product/drawing/pdf/w_P3D796_8817-xxx-170Sx-F.pdf) · [Dławik Coilcraft XFL4020-222](https://www.coilcraft.com/en-us/products/power/high-voltage-inductors/xfl/xfl4020/xfl4020-222/)

### Widok z maliną 3A+

![PiStorm4000 Beta z Raspberry Pi 3 Model A+ na czterech dystansach](PiStorm4000_Beta_Pi3Aplus.png)

Widok KiCad pokazuje fabryczny moduł Pi pinami w dół w górnym gnieździe. Model mechaniczny upraszcza złącza modułu i dystanse. W modelu bazowej płytki brakuje brył J400 i L1.
