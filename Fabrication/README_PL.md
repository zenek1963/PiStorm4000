# Pistorm4000 V210 HOLD — przegląd wykonawczy

Pliki pochodzą z jednej wersji PCB o sumie SHA-256 `b14c461b286232e243e56e56783ee3065c9f4ba42e237094ea45fd6ec52d6d6f` i dotyczą karty dla Amigi 4000 Desktop Rev.B.

## Płytka i montaż

W `PCB_CAM_REVIEW/Gerber` znajduje się 11 warstw pojedynczej płytki, w tym sześć warstw miedzi, dwie maski, dwa nadruki i obrys. Katalog `Drill` zawiera oddzielne wiertła PTH i NPTH w milimetrach. Plik `continuity.ipc` służy do porównania połączeń. Katalog `ASSEMBLY_REVIEW/Stencil` zawiera obie warstwy pasty do przeglądu szablonu.

Lista materiałowa obejmuje 224 oznaczeń elektrycznych. Wariant pierwszego montażu przewiduje 223 wlutowanych elementów. R345 pozostaje DNP. Lista CPL obejmuje 220 pozycji SMT. Złącza EXT, J400 i JTAG1 mają odrębną listę montażu przewlekanego. Położenie JGPIO w CPL wykorzystuje środek korpusu. Montażysta musi potwierdzić orientację pinu 1 z wybranym numerem katalogowym.

Producent musi potwierdzić grubość gotowej płytki 1,50–1,76 mm, średnicę gotowych otworów stykowych J400 co najmniej 0,80 mm oraz wypełnienie, miedziowanie i wyrównanie 11 przelotek w padach. Współrzędne do CAM podaje `VIPPO_MANIFEST_DUAL_COORDINATES.csv`. Projekt zakłada laminat nominalnie 1,6 mm i wykończenie ENIG. Akceptacja stosu i tolerancji wykonawczych należy do producenta.

Dobór pełnej wysokości gniazda JGPIO i dystansów Pi 3A+ wymaga przymiarki w obudowie. Katalog projektu wskazuje konieczność potwierdzenia dopasowania złącza KEL oraz pochodzenia partii U20, Q1 i Q30–Q42. Bieżąca dostępność części i obroty biblioteki montażowej wymagają potwierdzenia u wykonawcy.

## Długość linii od złącza KEL

Zalecenie Commodore dla niebuforowanych linii slotu wynosi 4 cale (101,6 mm) do pierwszego nadajnika lub odbiornika. W tej wersji 17 z 97 użytych styków sygnałowych przekracza tę wartość na trasie miedzianej z przelotkami. Sam rzut trasy na płaszczyznę przekracza limit w 16 przypadkach. Najdłuższy jest A0, od J400.37 do U10.13, o długości 135.81 mm. Dla 0 sygnałów już prosta między środkami najbliższych padów przekracza 101,6 mm. Te połączenia wymagają zmiany rozmieszczenia elementów lub architektury buforowania. Zestawienia dla wszystkich styków i wszystkich bezpośrednich odbiorników znajdują się w plikach zaczynających się od `KEL_`.

Na tej samej stronie producent zaleca maksymalnie 2 A przy 5 V dla całej karty slotu. Wymagany pomiar obciążenia obejmuje także Raspberry Pi i podłączone peryferia. [Commodore, A4000/A3000 Hardware Developer Notes, §11.4, s. 73](https://amiga.net.au/files/Tech_Amiga/Commodore_A4000-A3000_Hardware_Developer_Notes_v1.11_ocr.pdf)

## Weryfikacja sygnałów

W `SIGNAL_PATHS/ROUTED_LENGTHS_MM.csv` znajduje się 155 odcinków zmierzonych między wymienionymi padami, w tym 128 z 128 połączonych odcinków adresu i danych. Drogi CPUCLK i STERM rozdzielono na odcinki po obu stronach U30. Kolumny z długością w płaszczyźnie i długością pionową pozwalają sprawdzić udział przelotek. Oszacowania czasu lotu dotyczą geometrii PCB i modelu stosu. Kwalifikacja czasowa i rozruch wymagają własnych raportów sprzętowych.
