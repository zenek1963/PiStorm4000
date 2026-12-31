# A4000 Desktop Rev.B — profil pamięci V198

Status: implementacja i testy programowe, **ENGINEERING HOLD**. Ten profil zastępuje odziedziczone założenie szerokiego mapowania RAM Raspberry Pi w przestrzeń adresową Amigi. Jedynym celem jest A4000 Desktop Rev.B z Pi3A+ 512 MiB. Nie jest to potwierdzenie bootu, zgodności każdego sterownika ani DMA kart Zorro.

## Kierowanie adresów CPU

| Przestrzeń 68k | Obsługa w V198 | Granica kwalifikacji |
|---|---|---|
| `$00000000–001FFFFF` | Fizyczna Chip RAM przez KEL, z odziedziczoną obsługą ROM overlay podczas startu | Nie jest mapowana na Pi RAM; shadow/overlay wymaga dalszych testów sprzętu |
| `$00200000–009FFFFF` | Fizyczne Zorro II RAM | Syntetyczny Z2 RAM upstream jest wyłączony |
| `$00A00000–00FFFFFF` | Fizyczne I/O, CIA/custom/IDE/ROM po istniejącym dispatch; lokalne mechanizmy shadow zachowane | Brak mapowania tej przestrzeni jako Pi RAM; pełne wyjątki BERR nadal nie są gotowe |
| `$01000000–07FFFFFF` | Cała przestrzeń płyty głównej kierowana fizycznie | Obejmuje motherboard Fast RAM; nie opieramy rezerwacji jedynie na oczekiwanym `$07000000` |
| `$08000000–0FFFFFFF` | Dokładnie 128 MiB lokalnej RAM CPU, fizyczna tożsamość adresów Pi | CPU-only z punktu widzenia Amigi; brak sprzętowego slave RAM dla innych masterów |
| `$10000000–7FFFFFFF` | Fizyczna przestrzeń Zorro III, poza konkretnymi wirtualnymi ROM przydzielonymi przez AutoConfig | Wirtualny ROM może mapować się tylko wewnątrz tego zakresu; poprawność przydziałów systemu wymaga testu Kickstart |
| `$00E80000–00E8FFFF` | Fizyczny łańcuch AutoConfig | Wirtualne karty nie przechwytują tego okna |
| `$FF000000–FF00FFFF` | Najpierw lokalny łańcuch wirtualnych kart Z3, potem fizyczny łańcuch | Po wyczerpaniu lokalnych kart wszystkie dalsze dostępy trafiają na magistralę; brak podwójnej rejestracji w E8 |
| Pozostałe adresy A32 | Fizyczny dostęp po jawnych lokalnych mapach/urządzeniach upstream | Brak dawnych atrap odczytu wysokich adresów i ignorowania zapisu; BERR może zatrzymać sondowanie |

Podstawa to oryginalne Commodore *A4000/A3000 Developer Notes*: Figure1-1 (PDF16 / druk4), §2.1.2 (PDF20 / druk8), §8.1–8.2 (PDF69–74 / druk57–62) i §11.1 (PDF81 / druk68). Ostatnia sekcja wymienia jawnie A4000 i stały obszar lokalnej pamięci slotu CPU `$08000000–0FFFFFFF`, automatycznie rozpoznawany przez system. Dokument zbiorczy nie zmienia celu na A3000; nie stosujemy jego przykładów timingu jako dowodu dla Rev.B.

## Pi RAM, MMU i FDT

`p4000_a4000_ram_plan()` wymaga jednego ciągłego banku Pi3A+, pokrycia pełnego obszaru 128 MiB, wyrównania 2 MiB, końca nieprzekraczającego 512 MiB oraz co najmniej jednego dalszego bloku 2 MiB na tablice stron. Upstream rezerwuje kernel i JIT na górze RAM przed wywołaniem tego planu. Wrapper odcina allocator od wszystkich adresów poniżej `$10000000` **przed** utworzeniem mapy gościa. Każde późniejsze pobranie puli MMU 2 MiB jest sprawdzane; wyczerpanie zatrzymuje wykonanie przed underflow i przed wejściem w RAM gościa. Poprawiono też rozmiar tablicy banków na `sizeof(struct MemoryBlock)`, niezależnie od liczby komórek FDT.

Guest RAM jest fizyczną tożsamością `$08000000–0FFFFFFF` po stronie Pi. Pozostała RAM Pi, kernel, JIT i pule stron nie są ogłaszane jako pamięć Amigi. Kernelowy framebuffer HDMI używa wysokiego aliasu fizycznego `0xFFFFFF9000000000 + adres_Pi`; nie zajmuje niskich adresów Zorro III. Dokładne granice górnych rezerw zależą od przypiętego firmware Pi i jego FDT; startup odrzuca bank, który nie spełnia planu.

Serializowany FDT udostępniony przez wirtualną kartę `devicetree.resource` opisuje w `/memory/reg` tylko 128 MiB CPU-local; obsługiwane są formaty 1/2 komórki adresu i rozmiaru. Wewnętrzny FDT kernela nadal służy jego allocatorowi. Opublikowany kod `Add_DT_Memory()` z commitu `4739a6c` używa `TypeOfMem()` przed `AddMemList()`, zatem nie dodaje ponownie obszaru już rozpoznanego przez Exec. Nie ustawia `MEMF_24BITDMA`. Oryginalny ROM w przypiętym Emu68 ma jednak napis `4739a6c,dirty`; dostarczony kod referencyjny nie jest dowodem odtworzenia nieopublikowanych zmian tego ROM-u. Wymagane pozostają sprawdzenie rzeczywistej listy MemHeader po starcie i odtworzenie narzędzi 68k z dokładnych źródeł.

## AutoConfig

Wirtualne ROM-y zawarte w upstream mają zapis nibble w odstępie Z2 `+2`. Odczyt konfiguracji Z3 w oknie FF przenosi dolny nibble do `+0x100`; górne rejestry `00,04,…,7C` pozostają na miejscu. Nieaktywne linie bajtowe zwracają FF. Właściwy obraz ROM i DiagArea po przydzieleniu adresu nie jest przestawiany. Test obejmuje wszystkie16 logicznych pól rzeczywistego wbudowanego ROM-u devicetree.

Adres jest przyjmowany jako słowo pod FF000044 lub sekwencja bajtu FF000048 → bajtu FF000044. Niekompletna sekwencja byte44 jest odrzucona, zanim powstanie mapa. Shut-up usuwa bieżącą wirtualną kartę. Kolejne lokalne karty są obsługiwane w istniejącej kolejności upstream, a wyłączone są pomijane. Wirtualny przydział poza przestrzenią Z3, przepełnienie lub niedozwolone wyrównanie powoduje zatrzymanie. Pełny span ROM+zaokrąglony FDT musi mieścić się w rozmiarze reklamowanym przez ExpansionRom; rejestr przydziałów odrzuca nakładanie całych aperture, nawet jeśli zmapowano jedynie ich mały fragment.

Staging adresu zeruje się po udanym własnym resecie. `RESET` nie zwalnia kodu, z którego jest wywoływany: żądanie zostaje obsłużone po powrocie całej jednostki JIT, przed IRQ i skrótem LastPC w obu pętlach wykonania. Pod kontrolą rdzenia0 i zablokowanych lokalnych przerwań powstaje plan wszystkich własnych stron L3. Preflight nie zmienia tablic; przed zapisem porównuje ponownie deskryptory liści i obu poziomów rodziców. Wykryta zmiana kończy się odmową bez częściowego czyszczenia.

Po potwierdzonym resecie GPIO usuwa się tylko zarejestrowane strony ROM/FDT. Kontenery L1/L2/L3 nie są zwalniane, a pamięć CPU-local, kernel i wysokie aliasy fizyczne pozostają nietknięte. Wspólne lustra adresów gościa tracą te same liście. Wykonywane są bariery i `TLBI VMALLE1IS`, czyszczenie odpowiednich linii emulowanego D-cache, unieważnienie I-cache oraz usunięcie jednostek JIT z LRU i tablic hash dopiero w dispatcherze. Po unmap i TLBI zwalniany jest poprzedni bufor FDT, więc powtórne AutoConfig nie powiększa wycieku pamięci; błędy resetu zachowują stary bufor. Zerowane są ReturnStack, TPIDR_EL1/LastPC, rejestr przydziałów i AutoConfig. Plan ma jawny limit512 stron; przekroczenie lub uszkodzony deskryptor odrzuca reset przed GPIO. Testy obejmują granice, obce regiony, block descriptors, zmianę parent/leaf między preflight i commit oraz brak częściowych zapisów. Pełny test ponownego AutoConfig i resetu na sprzęcie pozostaje bramką wydania.

## DMA i nośniki

Lokalna RAM CPU na Pi nie odpowiada na odczyty/zapisy innego mastera Amigi. Zorro III DMA do `$08000000–0FFFFFFF` jest zatem **nieobsługiwane**. Samo wyłączenie cache ani `CachePreDMA()` nie tworzy ścieżki sprzętowej. Referencyjna `68040.library` wykonuje flush cache i zwraca ten sam adres; nie implementuje bufora pośredniego.

DMA pozostaje możliwe wyłącznie do fizycznej pamięci osiągalnej przez dany master, zgodnie z możliwościami płyty głównej i sterownika. Chip RAM oraz rzeczywista RAM płyty/Zorro nie są tutaj przechwytywane przez Pi, ale zgodność konkretnej karty i jej sterownika nie jest potwierdzona. Nie wolno uznać całej pamięci `MEMF_FAST` za dostępną dla Zorro DMA.

Dalsza obsługa wymaga jednej z rzeczywistych implementacji: sprzętowego slave RAM i spójności między Pi a masterem Zorro albo sterownika z pulą fizycznie osiągalnych buforów, kopiowaniem w poprawnym kierunku przed/po DMA, podziałem transferów i obsługą przerwań/błędów. Potrzebne są testy granic, cache, wyrównania oraz równoległych transferów. Nie ma uniwersalnej łatki bounce w tym wydaniu.

Natywne Amiga IDE/PIO jest ścieżką CPU do fizycznych rejestrów i nie staje się przez to Zorro DMA. Pi-side `sdcard.device`/`emmc.device` to osobne urządzenia i magistrala Pi; tożsamość adresów lokalnej RAM pomaga zachować ich założenia, lecz ich rzeczywiste działanie, cache i obsługa buforów spoza Pi wymagają testu. Przykład startowy ustawia SD unit0 read-only.

## Wideo i elementy jeszcze nieukończone

Ten profil zachowuje natywne wyjście wideo Amigi; guest Pi HDMI RTG/VideoCore.card jest **wyłączone i niezakwalifikowane**. Diagnostyka kernela na HDMI nie oznacza działającego RTG Amigi. `vc4.mem` może mieć tylko0; nie publikujemy `/emu68/vc4-mem` i nie tworzymy kolidującej niskiej mapy framebuffer. Wyłączono też `fast_page_zero`, aliasy C0/C8/D0, `move_slow_to_chip` i zamiany DF0 przewidziane dla innych Amig.

Referencyjny VideoCore.card czyta bazę/rozmiar z `vc4-mem`, traktuje je jako adresy CPU i tworzy adresy GPU przez `0xC0000000 | adres`. Sama zmiana FDT na dowolny wirtualny adres nie wystarczy. Przywrócenie wymaga wydzielenia niekolidującego aperture, odjęcia rezerwy od RAM ogłaszanej Exec, jawnej translacji CPU↔Pi↔GPU w całym sterowniku, poprawnych atrybutów cache i testów framebuffer, sprite, mailbox i DMA. Alternatywą jest rezerwa z tożsamością fizyczną wewnątrz lokalnego obszaru CPU, ale wymaga przebudowy automatycznego rozpoznawania tego obszaru. Żadna z tych alternatyw nie jest oznaczona jako gotowa w V198.
