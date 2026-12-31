Pistorm4000 V200 — wykonywalna integracja FPGA/CPLD dla A4000 Desktop Rev.B

Bieżąca implementacja ma prawdziwe moduły najwyższego poziomu:
• p4000_v198_fpga_top: transport GPIO, kolejka dwóch slotów, silnik cykli,
  mapowanie DA/adres/dane, kontrola zasilania, kwalifikacja faz zegara,
  przekazanie IPL i niezależne żądanie resetu z GPIO5.
• p4000_v198_cpld_top: jawnie włączony arbiter i banki wyjściowe, przypisane
  do rzeczywistych 24 pinów U20; sprzętowy COMMISSION_ARM to U20.39.
Parametry ENABLE są jawnie włączone w tych modułach, a osłony nadal działają.

Stan wykonania
Icarus wykonuje elaborację rzeczywistych źródeł; Yosys wykonuje proc/opt/check
obu modułów oraz mapowanie FPGA do prymitywów Efinix. Wyniki i sumy źródeł
są w evidence/v198/firmware/GENERIC_BUILD_RESULT.json. Mapowanie prymitywów
nie jest rozmieszczeniem, trasowaniem ani analizą czasową układu.

Nie powstał plik programujący FPGA ani JEDEC CPLD. Faktyczne uruchomienia
build_vendor.py zakończyły się BLOCKED: brak Efinity/EFXPT_HOME oraz ISE
(xst/ngdbuild/cpldfit/taengine/hprep6). Nie zastąpiono ich atrapami. Generator
oficjalnego API Efinity, projekt XML, projekt XST i UCF są przygotowane;
sprawdzenie przez API, fitter, STA i test po programowaniu nadal są potrzebne.

Zegar i konfiguracja płyty
Obsługiwana konfiguracja: wyłącznie A4000 Desktop Rev.B, oscylator U104 50 MHz,
J104 1–2 (INT) oraz J100 1–2 (INT). Oryginalny schemat Commodore 364836 Rev.B,
arkusz 3/17, pokazuje U104→U106 74F74 z Qbar zawróconym do D (dzielenie przez2),
U102, J104, U103/R105 i CPUCLK_EXP. KEL pin135 jest wejściem naszej karty,
przez U21 trafia na U1.124 oraz U20.22. EXTCPU/EXT90 nie są przez kartę
wytwarzane. Ustawienie EXT nie daje tej karcie działającego źródła zegara.
16 MHz, Rev.D, Tower i podkręcone warianty nie są tą konfiguracją.

Oficjalna tabela T8Q144 przypisuje pin124 do GPIOR_76_PLLIN0/PLL_TR0.
Plan PLL: feedback LOCAL/CLK0, FIN25 MHz, M1/N1/O2, C0=16 (cpu25/0°),
C1=4 (clk100/+90°). Z wzoru dla LOCAL w T8 datasheet wynika VCO800 MHz,
FPLL400 MHz i wyjścia25/100 MHz. Ustawienie90° z C1=4 jest dopuszczone.
To plan do zatwierdzenia przez API/fitter i pomiar, nie pomiar fazy na PCB.
clk100 próbkuje powiązany marker cpu25 nominalnie2,5 ns po jego zboczu.
Nie dodano dwustopniowej synchronizacji, która przesuwałaby fazę magistrali.

Układ kwalifikuje odstęp2 taktów fabric między zboczami znacznika. Zanik
PLL_LOCKED asynchronicznie kasuje stan; nieprawidłowy znacznik przy pracującym
fabric zatrzymuje backend. Dokumentacja Trion ostrzega, że LOCKED może pozostać
wysoki po nagłym zaniku wejściowego zegara. T8Q144 nie dostarcza użytego tutaj
niezależnego oscylatora. Nie ma gwarancji wykrywania całkowitego zatrzymania
zegarów. Wymaga to osobnego rozwiązania sprzętowego lub potwierdzonego założenia
systemowego; nie wolno przedstawiać monitora faz jako niezależnego watchdog.

GPIO i reset
BCM24..26=PI_A0..2; BCM8..23=PI_D0..15; BCM6=/RD; BCM7=/WR.
BCM0..2 przekazuje /IPL0..2, BCM4 odczyt /RESETsense, BCM5 żąda resetu aktywnie1.
BCM5 musi najpierw być zaobserwowane nisko. Zbocze w górę jest przyjmowane tylko
po DISARM, przy nieaktywnym silniku i potwierdzonym zwolnieniu wyjść. Niebezpieczne
żądanie jest odrzucane, bez późniejszego automatycznego wykonania. Host zapewnia
minimum150 ms i kontroluje odczyt GPIO4. Po opuszczeniu GPIO5 trzeba ponownie ARM.

Frontend i kontroler żądania nie są kasowane przez własny reset magistrali.
U20.42 IFACE_ENABLE pozostaje aktywny przy HW_PG/COMMISSION_ARM/FPGA_READY,
również podczas CPURST, aby szereg Q40/Q41/Q42 mógł utrzymać /RESET.
CPURST nadal wyłącza BG oraz wszystkie banki adres/dane/sterowanie. Utrata PG
lub READY uniemożliwia sterowanie resetem; wyjście Q42 nigdy nie wymusza stanu1
na 5-woltowej linii, tylko żąda jej zwarcia do masy przez istniejącą osłonę.

Przerwania — nowy dedykowany IACK
ID=0x5034, ABI=1 i CAPS=0x077F. Bit 8 wskazuje IACK, bit 9 TAS, a bit 10 mapę fizyczną V200 (U1.136 QUIESCENT_ACK i U1.137 NEW_CYCLE_PERMIT). Bit 7 ATOMIC jest zerowy.
COMMIT bit14=1 oznacza IACK; bit15 musi być wtedy0. Wymagane: FC7, READ=1,
SIZE=byte(00), adres0xfffffff1|(level<<1), level1..7. Inne CPU-space i zwykłe
FC7, także z takim adresem bez bitu14, nie uzyskują sterowania magistralą.
Powodzenie zwraca8-bitowy numer wektora w rdata[7:0], reszta0:
• /AVEC bez DSACK/STERM:24+level, bez pobierania danych.
• /BERR bez HALT:24 (spurious); BERR+HALT jest błędem nieobsługiwanego retry.
• DSACK8/16/32 lub STERM32: odpowiednio D31:24, D23:16, D7:0.
  To wyjątek IACK: wybór nie zależy od A1:A0. Wektor0 pozostaje0.
• równoczesne AVEC i DSACK/STERM: jawny błąd; nie udajemy autovector.
Podstawa: MC68030UM-P1§7.4.1/Fig.7-42..45 oraz opis /AVEC w A4000
Hardware Developer Notes. IACK nie dodaje bus-retry.

TAS — zamknięta operacja read/modify/write
COMMIT bit15=1, bit14=0, READ=1, SIZE=byte(00), FC1 lub FC5 oznacza TAS.
Silnik wykonuje jeden odczyt bajtu, następnie zapisuje old|0x80 na ten sam adres.
Po udanym zapisie zwraca pierwotny bajt. Jeden deskryptor ma dwa fizyczne cykle,
jedno zakończenie i completed_bytes=1. Błąd któregokolwiek cyklu nie publikuje
poprawnego wyniku i nie uruchamia automatycznego ponowienia zapisu. CAS/CAS2
oraz ogólny dostęp CPU-space/MOVES pozostają poza tą implementacją.

/RMC jest aktywne od pierwszego S0 przez całą operację do końca ostatniego
półokresu podtrzymania. Adapter utrzymuje fizyczne banki adresu i sterowania,
zamyka latch adresowy i odłącza jedynie dane między odczytem a zapisem.
HOLD blokuje nowe przyjęcia, lecz przyjęty TAS kończy się przed QUIESCENT_ACK
i przekazaniem magistrali. Reset/utrata PG wyłącza sterowanie przez osłony.
Utrzymywanie samego wewnętrznego bitu RMC bez połączenia banku nie wystarcza.

ECO sprzętowe wykorzystuje istniejące wolne kanały, bez zmiany obrysu:
U1.140 → U7.2↔3 → KEL108 /RMC;
U1.141 → U7.5↔4 → KEL101 /CIOUT;
KEL132 /CIIN → U23.17→3 → U1.142.
EXT6..8 są jawnie NC. Ich dawne długie, otwarte odgałęzienia usunięto
z planu połączeń, aby nie obciążały RMC/CIOUT/CIIN; mechanika złącza zostaje.
U7 ma wspólną istniejącą osłonę CTRL, U23 ma wejście tolerujące5 V.
Usunięto tylko dawną bezpośrednią ścieżkę GND od nieużywanego U23.17.
/CIOUT jest aktywne dla każdego zewnętrznego cyklu (brak zewnętrznego cache
lub burst); /CIIN jest doprowadzone jako wejście. Żaden poziom /CIIN nie
uruchamia spekulacyjnego cache w tej implementacji. Datasheety TI potwierdzają
kanały i tolerancję wejść; cała geometria ECO jest odrębnie sprawdzana w CAD.

Ograniczenia przed produkcją
SDC określa wewnętrzną relację zegarów; UCF blokuje piny i okres40 ns.
Nie ustawiono zmyślonych opóźnień wejściowych/wyjściowych. Trzeba zamknąć
min/max dla rzeczywistego motherboard bus, U21/U22, CBTD, latchów, PG/osłon,
ładunku i nowych długości PCB oraz jitter/skew PLL. W szczególności terminale
DSACK/STERM/BERR i dane są wejściami kontraktu fazowego silnika; sam zestaw
ASYNC_REG na GPIO/arbitracji nie dowodzi ich poprawności czasowej.
Ścieżki reset/recovery/removal, wielobitowy bundled-data GPIO i synchronizatory
trzeba zweryfikować w vendor STA/CDC. Nie ma blanket false-path/TIG ukrywających
te ścieżki. Timing analogowy, IBIS i próby A4000 nie zostały zastąpione symulacją.
