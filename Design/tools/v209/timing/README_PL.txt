V209 — poprawna faza zegarów w testach i sprawdzenie późnych odpowiedzi

WYKRYTA I POPRAWIONA LUKA
Pięć pełnych testbenchów używało rising edge clk100 5 ns po rising edge
cpu25. Manifest rzeczywistej PLL oraz SDC określają +90 stopni dla 100 MHz,
czyli +2,5 ns. Dotyczyło to resetu całego FPGA, IACK, TAS, GPIO/KEL i DMA.
Poprawiono generatory testowe. Konfiguracja PLL, SDC, RTL urządzenia, host,
Emu68, ABI i pinmapa nie zostały zmienione.

REGRESJA APERTURY
run.py odczytuje manifest, SDC i bieżący kontrakt PCB, a następnie uruchamia
rzeczywiste p4000_v198_clock_reset oraz p4000_v198_response_capture razem.
Najwęższe warunkowe okno V208: 1,516339634..4,222926074 ns względem
referencji U1.124, przy założeniach zapisanych w kontrakcie. Próbka +2,5 ns
je obejmuje, stary model +5 ns nie. Oba narożniki U30 przechodzą po 9
scenariuszy i 256 sprawdzeń. Dwie obowiązkowe mutacje +5 ns kończą się
oczekiwanym błędem accepted_valid_conditional_window. Test obejmuje również
impulsy poza aperturą, preasserted STERM, granicę epok, reset PLL i utratę
znacznika CPU przy pracującym zegarze fabric.

LEGALNE PÓŹNE BERR/HALT
Drugi test łączy rzeczywisty clock_reset, collector i cycle engine. Sprawdza
240 scenariuszy / 2520 asercji: odczyt/zapis, DSACK asynchroniczny, DSACK
synchroniczny i STERM, brak błędu, BERR, HALT oraz BERR+HALT. Obejmuje
DSACK→BERR/HALT po 25 ns oraz alternatywę synchroniczną: DSACK spełnia
setup do pierwszego falling edge, BERR setup 5 ns do następnego falling
edge; w modelu błąd może nadejść 37..46 ns po DSACK. Nie potwierdzono błędu
RTL w badanych legalnych oknach. Dowolnie późny BERR po ACK nie jest
uprawnieniem wynikającym z protokołu MC68030.

WYNIKI PEŁNYCH TESTÓW Z +2,5 ns (BAZA V208)
Board reset: PASS.
IACK: engine 86 scenariuszy / 4294 asercje; top 45 / 4279, PASS.
TAS: engine 405 / 61092; top 53 / 17583, PASS.
GPIO/KEL: 26 żądań hosta, 40 subcykli (31 read, 9 write), BERR zachowuje
szczegóły; 54 dodatkowe wstrzyknięcia błędów rejestrów, PASS.
DMA: pełne 15 przypadków, 0 konfliktów wyjść, PASS.
Wyniki i logi: evidence/v209/timing/.

ODTWORZENIE
Z katalogu głównego workspace; zastąpić Design i netlist ścieżkami
odpowiadającymi sprawdzanej wersji. Poniższe polecenia zostały wykonane:

python v209/timing/Design/tools/v209/timing/run.py --design v209/timing/Design --runtime work/hdl --out v209/timing/Design/evidence/v209/timing/pll_response
python v209/timing/Design/tools/v198/validation/run_board_reset_acceptance.py --stage v209/timing/Design --runtime work/hdl --out v209/timing/Design/evidence/v209/timing/board_reset
python v209/timing/Design/tools/v198/validation/run_iack_acceptance.py --stage v209/timing/Design --runtime work/hdl --netlist stage/V208/CAM_REVIEW/SIGNAL_PATHS/schematic-netlist.xml --out v209/timing/Design/evidence/v209/timing/iack
python v209/timing/Design/tools/v198/validation/run_tas_acceptance.py --stage v209/timing/Design --runtime work/hdl --netlist stage/V208/CAM_REVIEW/SIGNAL_PATHS/schematic-netlist.xml --out v209/timing/Design/evidence/v209/timing/tas
python v209/timing/Design/tools/v203/gpio_kel/run.py --design v209/timing/Design --runtime work/hdl --netlist stage/V208/CAM_REVIEW/SIGNAL_PATHS/schematic-netlist.xml --output v209/timing/Design/evidence/v209/timing/gpio_kel.json
python v209/timing/Design/tools/v204/dma/run.py --design v209/timing/Design --runtime work/hdl --netlist stage/V208/CAM_REVIEW/SIGNAL_PATHS/schematic-netlist.xml --pcb stage/V208/KiCad/Pistorm4000_V208_HOLD.kicad_pcb --output v209/timing/Design/evidence/v209/timing/dma.json

GRANICE WNIOSKÓW
Okno STERM pozostaje warunkowe: wymagania odbiornika MC68030 2/8 ns nie
stanowią same w sobie gwarancji nadajnika A4000D Rev.B. Symulacja pomija
analogowe opóźnienia padów/buforów, setup/hold FPGA, metastabilność, jitter,
insertion delay i PVT. Nie wykonano Efinity/ISE fit/STA ani cold boot PCB.
Nie podnosimy statusu produkcyjnego. Po zmianie PCB należy odtworzyć
manifest i kontrakt z aktualnej miedzi, a następnie uruchomić regresję.

ŹRÓDŁA PIERWOTNE
https://www.nxp.com/docs/en/data-sheet/MC68030EC.pdf
Tabela AC, 25 MHz: #48 (25 ns), #47A (2 ns), #27A (5 ns), uwagi 2 i 4;
#60/#61 i uwaga 13 dotyczą wymagań odbiornika STERM.
https://www.nxp.com/docs/en/reference-manual/MC68030UM.pdf
7.5.1 Bus Errors: priorytet BERR i dopuszczalne późne odpowiedzi.
https://www.ti.com/lit/ds/symlink/sn74lvc2g34.pdf
6.6/Figure 2: warunki opóźnienia U30 używane w odziedziczonym kontrakcie.
Dokładne ustawienia PLL/SDC i suma kontrolna użytego kontraktu są zapisane
w evidence/v209/timing/pll_response/RESULT.json.
