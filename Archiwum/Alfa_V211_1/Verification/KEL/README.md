# KEL a gniazdo CN651 Amigi 4000 Desktop Rev.B

W rewizji źródeł **V211.1** poprawiono przypisania bitów adresu, zapisu i odczytu w FPGA. Płytka bazowa ma rewizję V211. Styk 37 prowadzi fizycznie do A9, a 36 do A0. Na KEL 149 znajduje się D28, a na 141 D30. Poprzedni raport i RTL brały nazwy bitów z tej samej błędnej tabeli. Różnice dotyczyły 30 spośród 32 bitów adresu i 30 spośród 32 bitów danych.

Tabela wyprowadzeń uwzględnia schemat CN651 płyty A4000D Rev.B oraz pinout z dokumentacji Commodore. Przypisania fizycznych kanałów złącze–układ pośredni–FPGA sprawdzono na netliście karty. Niezależny test wymusza pojedynczy bit dla 32 adresów, 32 zapisów i 32 odczytów. W pierwotnym RTL V211 było 90 rozbieżności, po poprawce wszystkie 96 prób przeszło. Odrębny test adaptera obejmuje pełne cykle z zatrzaskami, przełącznikami magistrali i modelem GPIO. Końcowej implementacji czasowej i rozruchu sprzętu nadal brakuje.

[Wszystkie 64 bity](V211_kolejnosc_64_bitow.csv) · [Test pierwotnego RTL V211](V211_test_RTL.json) · [Test poprawionego RTL](test_RTL_CN651.json) · [Test pełnych cykli](test_adaptera.json)

## 17 tras na płytce V211

Wszystkie 97 badanych styków KEL jest podłączonych. Dla 17 długość miedzi do pierwszego bezpośrednio podłączonego układu przekracza 101,6 mm. Dodatkowa gałąź sygnału /RESET przekracza tę długość na drodze do Q42.3, chociaż pierwszy układ tej sieci leży bliżej. W 16 z 17 przypadków trasa przekracza próg nawet po odjęciu odcinków pionowych w przelotkach. Najdłuższy odcinek prowadzi od J400.37 (A9) do U10.13 i ma 135,812 mm. Najkrótszy spośród tych 17 prowadzi od J400.172 (D0) do U5.4 i ma 106,121 mm.

| Grupa | Sygnały według CN651 | Liczba |
| --- | --- | ---: |
| Adres | A8–A11, A24–A27 | 8 |
| Dane | D0, D23, D24, D27, D28, D30 | 6 |
| Sterowanie i kod funkcji | R/W, FC0, FC1 | 3 |

Odległość w linii prostej pomiędzy środkami padów jest poniżej progu dla każdego z tych sygnałów. Przy prowadzeniu ścieżek poziomo, pionowo i pod kątem 45° dolna granica pomiędzy środkami padów przekracza próg dla A8, A9, A10 i A24 już bez omijania przeszkód i bez przelotek. Największa różnica dotyczy A8, gdzie samo to minimum ma 107,56 mm. Ma to znaczenie dla dalszego rozmieszczenia U10 i U11.

W pomiarach droga kończy się na pierwszym padzie układu. Dla przełączników CBTD długość dalszego odcinka również ma znaczenie dla jakości sygnału. Sprawdzenie odległości od KEL nie zastępuje testu elektrycznego całej magistrali. Starsza tabela porównawcza V210/V211 zachowuje nazwy z chwili jej wykonania. Fizyczne styki i skorygowane nazwy zestawiono poniżej.

[17 tras z długościami i minimum geometrycznym](V211_17_tras_CN651.csv) · [97 dróg od KEL](../../Fabrication/SIGNAL_PATHS/KEL_FIRST_ACTIVE_PATHS.csv) · [Wszystkie odgałęzienia](../../Fabrication/SIGNAL_PATHS/KEL_ALL_DEVICE_BRANCHES.csv)

## Odtworzenie testu

W katalogu głównym repozytorium z zainstalowanymi Icarus Verilog i Pythonem 3 uruchom polecenie poniżej.

```sh
python3 Verification/tools/check_cn651_rtl.py --out /tmp/kel-cn651.json
```

[Schemat A4000D Rev.B, arkusz CN651](https://www.amigawiki.org/dnl/schematics/A4000_Rb.pdf#page=12) · [Commodore Hardware Developer Notes, §11.4 i §12.9](https://amiga.net.au/files/Tech_Amiga/Commodore_A4000-A3000_Hardware_Developer_Notes_v1.11_ocr.pdf)
