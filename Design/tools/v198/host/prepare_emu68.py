#!/usr/bin/env python3
"""Prepare the exact-source V198 experimental target. No hardware approval."""
from pathlib import Path
import argparse,shutil,json,hashlib,difflib,re

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();stage=Path(__file__).resolve().parents[3]
    src=stage/'host/integration/upstream_cf4b8f9';out=args.output.resolve()
    manifest=json.loads((stage/'host/integration/UPSTREAM_FULL_MANIFEST.json').read_text())
    for rel,v in manifest['files'].items():
        assert hashlib.sha256((src/rel).read_bytes()).hexdigest()==v['sha256'],rel
    if out.exists():shutil.rmtree(out)
    shutil.copytree(src,out)
    changes=[]
    def edit(rel,fn):
        p=out/rel;a=p.read_text();b=fn(a);assert a!=b,rel;p.write_text(b)
        changes.append(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/'+rel,tofile='b/'+rel)))
    def once(s,a,b):
        assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
    def cmake(s):
        s=once(s,'set(PROJECT_VERSION 1.0.4)','set(PROJECT_VERSION 1.0.4)\nif(P4000_HOST_DIR)\n    include_directories(${P4000_HOST_DIR}/integration/freestanding)\n    add_compile_options(-ffile-prefix-map=${CMAKE_SOURCE_DIR}=Emu68 -ffile-prefix-map=${P4000_HOST_DIR}=P4000host)\nendif()')
        s=once(s,'set(SUPPORTED_VARIANTS "none" "pistorm" "pistorm32lite")','set(SUPPORTED_VARIANTS "none" "pistorm" "pistorm32lite" "pistorm4000")')
        s=s.replace('if(${VARIANT} STREQUAL "pistorm" OR ${VARIANT} STREQUAL "pistorm32lite")','if(${VARIANT} STREQUAL "pistorm" OR ${VARIANT} STREQUAL "pistorm32lite" OR ${VARIANT} STREQUAL "pistorm4000")')
        s=once(s,'        download_raspi_firmware()','''        option(P4000_DOWNLOAD_BOOT_FILES "Fetch unpinned Pi boot files (not needed to compile)" OFF)
        if(P4000_DOWNLOAD_BOOT_FILES)
            download_raspi_firmware()
        endif()''')
        s=once(s,'            if(${VARIANT} STREQUAL "pistorm32lite")','''            if(${VARIANT} STREQUAL "pistorm4000")
                add_compile_definitions(PISTORM4000 PISTORM32)
                if(NOT P4000_HOST_DIR)
                    message(FATAL_ERROR "Set P4000_HOST_DIR to the V198 host directory")
                endif()
                include_directories(${P4000_HOST_DIR} ${P4000_HOST_DIR}/integration)
                list(APPEND BASE_FILES
                    ${P4000_HOST_DIR}/p4000_transport.c
                    ${P4000_HOST_DIR}/p4000_emu_boundary.c
                    ${P4000_HOST_DIR}/p4000_gpio_backend.c
                    ${P4000_HOST_DIR}/p4000_gpio_bcm2837.c
                    ${P4000_HOST_DIR}/p4000_gpio_reset.c
                    ${P4000_HOST_DIR}/p4000_fpga_boot.c
                    ${P4000_HOST_DIR}/p4000_irq_frame.c
                    ${P4000_HOST_DIR}/p4000_tas_trap.c
                    ${P4000_HOST_DIR}/p4000_a4000_profile.c
                    ${P4000_HOST_DIR}/p4000_mmu_unmap.c
                    ${P4000_HOST_DIR}/integration/p4000_upstream_protocol.c)
                set(VERSTRING "$VER: Pistorm4000 V205 ENGINEERING HOLD")
            elseif(${VARIANT} STREQUAL "pistorm32lite")''')
        s=s.replace('-mtune=cortex-a72','-mtune=cortex-a53')
        return s
    edit('CMakeLists.txt',cmake)
    # GCC 14 no longer supplies ptrdiff_t incidentally through these includes.
    edit('external/tiny-stl/include/tinystl/allocator',lambda s:once(s,'#include <tinystl/bits/support.h>','#include <tinystl/bits/support.h>\n#include <stddef.h>'))
    edit('external/tiny-stl/lib/memory.cpp',lambda s:once(s,'#include <tinystl/bits/support.h>','#include <tinystl/bits/support.h>\n/* Freestanding allocator is provided by Emu68, not hosted libstdc++. */\nextern \"C\" void *malloc(size_t);\nextern \"C\" void free(void *);'))
    edit('external/tiny-stl/verstring.cmake',lambda s:re.sub(r'    execute_process\(COMMAND \$\{GIT_EXECUTABLE\} rev-parse --short HEAD[^\n]+','    set(GIT_HASH \"6772983\")',s).replace('    execute_process(COMMAND ${GIT_EXECUTABLE} status --porcelain WORKING_DIRECTORY ${PROJECT_SOURCE_DIR} OUTPUT_VARIABLE GIT_PORCELAIN OUTPUT_STRIP_TRAILING_WHITESPACE)','    set(GIT_PORCELAIN \"V198 compiler compatibility\")'))
    edit('cmake/verstring.cmake',lambda s:s.replace('execute_process(COMMAND ${GIT_EXECUTABLE} rev-parse --short HEAD WORKING_DIRECTORY ${PROJECT_SOURCE_DIR} OUTPUT_VARIABLE GIT_HASH OUTPUT_STRIP_TRAILING_WHITESPACE)','set(GIT_HASH "cf4b8f9+P4000V205")').replace('execute_process(COMMAND ${GIT_EXECUTABLE} status --porcelain WORKING_DIRECTORY ${PROJECT_SOURCE_DIR} OUTPUT_VARIABLE GIT_PORCELAIN OUTPUT_STRIP_TRAILING_WHITESPACE)','set(GIT_PORCELAIN "V198 overlay")').replace('execute_process(COMMAND ${GIT_EXECUTABLE} rev-parse HEAD WORKING_DIRECTORY ${PROJECT_SOURCE_DIR} OUTPUT_VARIABLE GIT_HASH OUTPUT_STRIP_TRAILING_WHITESPACE)','set(GIT_HASH "cf4b8f9f4b5349b499abf80d1bec1082139e9bca+P4000V205")'))
    edit('include/M68k.h',lambda s:once(s,'    uint32_t JIT_CONTROL2;','''    uint32_t JIT_CONTROL2;
#ifdef PISTORM4000
    uint32_t P4000_pc;
    uint32_t P4000_kind;
#endif'''))
    def include(s):return '#ifdef PISTORM4000\n#include "p4000_upstream_api.h"\n#endif\n'+s
    def translator(s):
        s=include(s)
        return once(s,'    uint8_t group = opcode >> 12;','''    uint8_t group = opcode >> 12;
#ifdef PISTORM4000
    /* Publish live SR and the ORIGINAL 68k operation before generated code.
     * In particular CAS_UNSAFE cannot become an unclassified ordinary store. */
    RA_FlushCC(&ptr);
    uint8_t pctx = RA_GetCTX(&ptr);
    uint8_t ptmp = RA_AllocARMRegister(&ptr);
    uint32_t ppc = (uint32_t)(uintptr_t)*m68k_ptr;
    *ptr++ = mov_immed_u16(ptmp, ppc & 0xffffu, 0);
    *ptr++ = movk_immed_u16(ptmp, ppc >> 16, 1);
    *ptr++ = str_offset(pctx, ptmp, __builtin_offsetof(struct M68KState, P4000_pc));
    *ptr++ = mov_immed_u16(ptmp, p4000_classify_m68k(opcode), 0);
    *ptr++ = str_offset(pctx, ptmp, __builtin_offsetof(struct M68KState, P4000_kind));
    RA_FreeARMRegister(&ptr, ptmp);
#endif''')
    def reset_jit(s):
        return translator(s)+'''
#ifdef PISTORM4000
/* Called only after the RESET JIT unit returned to the dispatcher. */
void p4000_flush_jit_after_reset(void)
{
    struct Node *node;
    while((node=REMHEAD(&LRU))) {
        struct M68KTranslationUnit *unit=(void *)((uintptr_t)node-
            __builtin_offsetof(struct M68KTranslationUnit,mt_LRUNode));
        REMOVE(&unit->mt_HashNode);tlsf_free(jit_tlsf,unit);
    }
    __m68k_state->JIT_UNIT_COUNT=0;
    __m68k_state->JIT_CACHE_FREE=tlsf_get_free_size(jit_tlsf);
    cache_invalidate_all(ICACHE);M68K_ResetReturnStack();
    __asm__ volatile("msr tpidr_el1,%0"::"r"(UINT64_MAX):"memory");
}
#endif
'''
    edit('src/M68k_Translator.c',reset_jit)
    edit('src/M68k_LINE4.c',lambda s:include(once(s,'''    struct Size sz = get_display_size();
    init_display(sz, NULL, NULL);

    ps_pulse_reset();''','''#ifdef PISTORM4000
    p4000_request_reset(); /* Return from this JIT unit before freeing code. */
#else
    struct Size sz = get_display_size();
    init_display(sz, NULL, NULL);
    ps_pulse_reset();
#endif''')))

    def vectors(s):
        s=include(s)
        s=once(s,'int board_idx;','''int board_idx;
#ifdef PISTORM4000
static uint16_t config_base;
static bool config_low_seen;
void p4000_config_reset(void) { config_base=0;config_low_seen=false; }
#endif''')
        a='''    if (far >= 0x1000000) {
        return 1; // Unmapped Z3 address
    }'''
        s=once(s,a,'#ifndef PISTORM4000\n'+a+'\n#endif')
        start=s.index('    if (far >= 0x1000000) {\n        // Unmapped Z3 address')
        end=s.index('    if ((far >= 0xc00000',start)
        block=s[start:end];s=s[:start]+'#ifndef PISTORM4000\n'+block+'#endif\n'+s[end:]
        # The normal upstream local-MMU/virtual-board dispatch remains intact.
        for marker in ['    if (far == INTENA) {','    if ((far >= 0xc00000 && far <= 0xc7ffff) && block_c0)']:
            # First read check belongs after the existing canonical wrap.
            i=s.index(marker,s.index('int SYSReadValFromAddr') if 'block_c0' in marker else s.index('int SYSWriteValToAddr'))
            s=s[:i]+'#ifdef PISTORM4000\n    if (far > UINT32_MAX) p4000_unsupported("non-canonical physical address");\n#endif\n'+s[i:]
        a='        handled = writeFault ? SYSPageFaultWriteHandler(vector, ctx, elr, spsr, esr, far) : SYSPageFaultReadHandler(vector, ctx, elr, spsr, esr, far);'
        s=once(s,a,'#ifdef PISTORM4000\n        if(p4000_try_tas_fault(ctx,elr,spsr,esr,far)) handled=1;\n        else {\n        p4000_fault_enter(spsr,elr);\n#endif\n'+a+'\n#ifdef PISTORM4000\n        p4000_fault_leave();\n        }\n#endif')
        old='    if (!zorro_disable && far >= 0xe80000 && far <= 0xe8ffff && board[board_idx])'
        s=once(s,old,'''#ifdef PISTORM4000
    while(board[board_idx] && !board[board_idx]->enabled) board_idx++;
    if(!zorro_disable && board[board_idx] &&
       p4000_a4000_virtual_config((uint32_t)far,board[board_idx]->is_z3))
#else
'''+old+'\n#endif')
        a=s.index('        if (board[board_idx]->is_z3)',s.index('int SYSWriteValToAddr'))
        b=s.index('        return 1;',a)
        legacy=s[a:b]
        s=s[:a]+'''#ifdef PISTORM4000
        int action=p4000_a4000_config_write((uint32_t)far,(unsigned)size,value,
                                             &config_base,&config_low_seen);
        if(action<0) p4000_unsupported("unsupported Z3 configuration write sequence");
        if(action==P4000_CONFIG_MAP) {
            struct ExpansionBoard candidate=*board[board_idx];
            candidate.map_base=(uint32_t)config_base<<16;
            candidate.map(&candidate);
            board[board_idx]->map_base=candidate.map_base;board_idx++;
        } else if(action==P4000_CONFIG_SHUTUP) board_idx++;
#else
'''+legacy+'#endif\n'+s[b:]
        a=s.index('    if (!zorro_disable && far >= 0xe80000 && far <= 0xe8ffff && size == 1)')
        b=s.index('    if (rom_mapped && overlay)',a)
        legacy=s[a:b]
        s=s[:a]+'''#ifdef PISTORM4000
    while(board[board_idx] && !board[board_idx]->enabled) board_idx++;
    if(!zorro_disable && board[board_idx] &&
       p4000_a4000_virtual_config((uint32_t)far,board[board_idx]->is_z3)) {
        if(p4000_a4000_config_read(board[board_idx]->rom_file,board[board_idx]->rom_size,
            (uint32_t)far,(unsigned)size,value,value2))
            p4000_unsupported("virtual Z3 config read span");
        return 1;
    }
#else
'''+legacy+'#endif\n'+s[b:]
        sig='int SYSWriteValToAddr(uint64_t value, uint64_t value2, int size, uint64_t far)'
        pos=s.index(sig)
        s=s[:pos]+'''#ifdef PISTORM4000
/* Side-effect-free route test. These ranges/options have virtual/shadow
 * semantics above the physical protocol; TAS must not bypass those effects. */
int p4000_tas_physical_address(uint32_t far)
{
    if(move_slow_to_chip || far==0xdeadbeef) return 0;
    if(block_c0 && far>=0xc00000 && far<=0xc7ffff) return 0;
    if(rom_mapped && overlay && far<0x80000) return 0;
    if(far>=0xe80000 && far<=0xe8ffff) return 0;
    if(far>=0xff000000u && far<=0xff00ffffu) return 0;
    if(far>=0xbfd000 && far<=0xbfffff) return 0;
    if(far>=0xdff000 && far<=0xdfffff) return 0;
    return 1;
}
#endif
'''+s[pos:]
        return s
    edit('src/aarch64/vectors.c',vectors)
    def cache(s):
        s=include(s);wrappers=[]
        for bits in [8,16,32,64,128]:
            typ=f'uint{bits}_t';sig=f'{typ} cache_read_{bits}(enum CacheType type, uint32_t address)'
            s=once(s,sig,'static '+sig.replace(f'cache_read_{bits}',f'p4000_impl_cache_read_{bits}'))
            wrappers.append(f'''{sig}
{{
#ifdef PISTORM4000
    int old=p4000_cache_context_enter(type==ICACHE);
#endif
    {typ} value=p4000_impl_cache_read_{bits}(type,address);
#ifdef PISTORM4000
    p4000_cache_context_leave(old);
#endif
    return value;
}}
''')
        return s+'\n'+'\n'.join(wrappers)
    edit('src/cache.c',cache)
    def start(s):
        s=include(s)
        old=s[s.index('    e = dt_find_node("/chosen");',s.index('attempt to copy initrd')):s.index('    /* Prepare MMU */',s.index('attempt to copy initrd'))]
        new='''    e = dt_find_node("/chosen");
    if (e) {
        of_property_t *first = dt_find_property(e, "linux,initrd-start");
        of_property_t *last = dt_find_property(e, "linux,initrd-end");
        if (first && last && first->op_length == last->op_length &&
            (first->op_length == 4 || first->op_length == 8)) {
            unsigned index = first->op_length / 4u - 1u;
            const uint32_t *a = first->op_value, *b = last->op_value;
            uintptr_t start = BE32(a[index]), end = BE32(b[index]);
            if ((!index || (!a[0] && !b[0])) && start && end > start &&
                end <= 0x20000000u && end - start <= P4000_BOOT_MAX) {
                initramfs_size = end - start;
                initramfs_loc = tlsf_malloc(tlsf, initramfs_size);
                if (initramfs_loc)
                    memcpy(initramfs_loc, (void *)(0xffffff9000000000ull + start), initramfs_size);
                else initramfs_size = 0;
            }
        }
    }
    /* An absent or invalid bundle leaves the descriptor zero. The GPIO
       binder holds the physical FPGA in reset before reporting the error. */
    p4000_boot_decode(initramfs_loc, initramfs_size, &p4000_cold_image);
'''
        s=once(s,old,'#ifdef PISTORM4000\n'+new+'#else\n'+old+'#endif\n')
        a='    /* Test if the image begins with gzip header.'
        s=once(s,a,'''#ifdef PISTORM4000
    /* platform_init has already configured and qualified the T8. Preserve
       only the optional user ROM for the existing upstream Kickstart path. */
    initramfs_size = p4000_cold_image.rom_bytes;
    if (initramfs_size)
        memmove(initramfs_loc, p4000_cold_image.rom, initramfs_size);
    else if (initramfs_loc) {
        tlsf_free(tlsf, initramfs_loc);
        initramfs_loc = NULL;
    }
    p4000_cold_image = (struct p4000_boot_image){0};
#else
'''+a)
        s=once(s,'    /* Setup debug console on serial port */','#endif\n    /* Setup debug console on serial port */')
        s=once(s,'    vid_memory = 16;','''#ifdef PISTORM4000
    vid_memory = 0; /* Guest RTG is unqualified; host HDMI uses a high alias. */
#else
    vid_memory = 16;
#endif''')
        s=once(s,'            fast_page0 = !!find_token(prop->op_value, "fast_page_zero");','''#ifdef PISTORM4000
            if(!p4000_a4000_bootargs(prop->op_value))
                p4000_unsupported("A4000 profile rejects legacy RAM/RTG aliases");
#endif
            fast_page0 = !!find_token(prop->op_value, "fast_page_zero");''')
        a='''                mmu_map(sys_memory[block].mb_Base, sys_memory[block].mb_Base, size,
                        MMU_ACCESS | MMU_ISHARE | MMU_ATTR_CACHED, 0);'''
        s=once(s,a,'''#ifdef PISTORM4000
                p4000_map_cpu_ram(&sys_memory[block]);
#else
'''+a+'\n#endif')
        s=once(s,'                if (sys_memory[block].mb_Base + size > top_of_ram)', '''#ifdef PISTORM4000
                size=sys_memory[block].mb_Size;
#endif
                if (sys_memory[block].mb_Base + size > top_of_ram)''')
        s=once(s,'        mmu_map(kernel_new_loc + (KERNEL_SYS_PAGES << 21), 0xffffffe000000000,','''#ifdef PISTORM4000
        p4000_require_cpu_ram();
#endif
        mmu_map(kernel_new_loc + (KERNEL_SYS_PAGES << 21), 0xffffffe000000000,''')

        s=once(s,'"       ldr     w10, [x0, #%[intreq]]       \\n"','''#ifdef PISTORM4000
"       adrp    x10, p4000_reset_pending     \\n"
"       ldr     w10, [x10, :lo12:p4000_reset_pending] \\n"
"       cbz     w10, 98f                    \\n"
"       bl      M68K_SaveContext            \\n"
"       bl      p4000_finish_reset          \\n"
"       mrs     x0, TPIDRRO_EL0              \\n"
"       bl      M68K_LoadContext            \\n"
"       b       1b                          \\n"
"98:                                        \\n"
#endif
"       ldr     w10, [x0, #%[intreq]]       \\n"''')
        s=once(s,'"9:                                         \\n"','''"9:                                         \\n"
#ifdef PISTORM4000
"       bl      M68K_SaveContext             \\n"
"       mrs     x0, TPIDRRO_EL0              \\n"
"       bl      p4000_dispatch_pending      \\n"
"       mrs     x0, TPIDRRO_EL0              \\n"
"       bl      M68K_LoadContext             \\n"
"       mov     x2, #-1                      \\n"
"       b       99b                          \\n"
#endif''')
        s=once(s,'    /* Start M68k now */\n    MainLoop();','''    /* Start M68k now */
#ifdef PISTORM4000
    p4000_guest_start();
#endif
    MainLoop();''')
        return s
    edit('src/aarch64/start.c',start)
    def mmu(s):
        s=include(s)
        s=once(s,'        sys_memory = tlsf_malloc(tlsf, (1 + block_count) * block_size);','''#ifdef PISTORM4000
        if(block_count!=1) p4000_unsupported("Pi3A+ requires one contiguous RAM bank");
        sys_memory = tlsf_malloc(tlsf, (1 + block_count) * sizeof(*sys_memory));
        if(!sys_memory) p4000_unsupported("RAM bank table allocation failed");
#else
        sys_memory = tlsf_malloc(tlsf, (1 + block_count) * block_size);
#endif''')
        a='''            sys_memory[block_top].mb_Size -= (1 << 21);
            uintptr_t mmu_ploc = sys_memory[block_top].mb_Base + sys_memory[block_top].mb_Size;'''
        s=once(s,a,'''#ifdef PISTORM4000
            uintptr_t mmu_ploc=p4000_take_mmu_pool(&sys_memory[block_top]);
#else
'''+a+'\n#endif')
        return s
    edit('src/aarch64/mmu.c',mmu)

    def execution(s):
        s=include(s)
        s=once(s,'        LastPC = getLastPC();','''#ifdef PISTORM4000
        if(p4000_reset_pending) {
            M68K_SaveContext(ctx);p4000_finish_reset();
            M68K_LoadContext(getCTX());continue;
        }
#endif
        LastPC = getLastPC();''')
        marker='        if (unlikely(ctx->INT32 != 0))\n        {'
        start=s.index(marker)+len(marker)
        end=s.index('            /* All interrupts masked or new PC loaded',start)
        end=s.index('\n        }',end)
        old=s[start:end]
        return s[:start]+'''\n#ifdef PISTORM4000
            M68K_SaveContext(ctx);
            p4000_dispatch_pending(ctx);
            M68K_LoadContext(getCTX());
            LastPC=(void *)(uintptr_t)~0u;
#else'''+old+'\n#endif'+s[end:]
    edit('src/ExecutionLoop.c',execution)
    # A4000D has no A1200 Gayle probing requirement; avoid this inherited write.
    def platform(s):
        start=s.index('    ps_write_8(0xde1000, 0);');end=s.index('\n#endif',start)
        s=include(s[:start]+'#ifndef PISTORM4000\n'+s[start:end]+'\n#endif'+s[end:])
        a='''        mmu_map((uintptr_t)base_vcmem, (uintptr_t)base_vcmem, size_vcmem,
                MMU_ACCESS | MMU_OSHARE | MMU_ALLOW_EL0 | MMU_ATTR_WRITETHROUGH, 0);'''
        s=once(s,a,'''#ifdef PISTORM4000
        mmu_map((uintptr_t)base_vcmem,P4000_KERNEL_PHYSICAL_ALIAS+(uintptr_t)base_vcmem,
                size_vcmem,MMU_ACCESS|MMU_OSHARE|MMU_ATTR_WRITETHROUGH,0);
#else
'''+a+'\n#endif')
        return s
    edit('src/raspi/start_rpi64.c',platform)
    edit('src/raspi/support_rpi.c',lambda s:include(once(s,'        *framebuffer = (void*)(intptr_t)_base;','''#ifdef PISTORM4000
        *framebuffer=(void *)(P4000_KERNEL_PHYSICAL_ALIAS+(uintptr_t)_base);
#else
        *framebuffer = (void*)(intptr_t)_base;
#endif''')))
    edit('src/boards/z2ram.c',lambda s:include(once(s,'static void init()\n{','''static void init()
{
#ifdef PISTORM4000
    board.enabled=0;return; /* Pi-private memory is not ZorroII DMA RAM. */
#endif''')))
    def virtual_board(s):
        s=include(s)
        marker='    mmu_map(mmu_virt2phys((uintptr_t)board->rom_file),'
        pos=s.index(marker)
        check='    p4000_require_virtual_map(board,board->rom_size);'
        if 'build_fdt();' in s:
            check='    p4000_require_virtual_map(board,board->rom_size+((fdt_base->totalsize+4095)&~4095u));'
        s=s[:pos]+'#ifdef PISTORM4000\n'+check+'\n#endif\n'+s[pos:]
        return s
    for board in ['sdcard','emmc','68040','unicam']:
        edit('src/boards/'+board+'.c',virtual_board)
    def fdt(s):
        s=virtual_board(s)
        s=once(s,'struct fdt_header *fdt_base;','''struct fdt_header *fdt_base;
#ifdef PISTORM4000
void p4000_release_fdt_after_reset(void)
{
    if(fdt_base) { tlsf_free(tlsf,fdt_base);fdt_base=NULL; }
}
#endif''')
        s=s.replace('        memcpy(new_data, data, allocated_len);','''#ifdef PISTORM4000
        if(!new_data) p4000_unsupported("FDT growth allocation failed");
#endif
        memcpy(new_data, data, allocated_len);''')
        s=once(s,'        memcpy(&strings[strings_len], str, str_len);','''#ifdef PISTORM4000
        if(!strings) p4000_unsupported("FDT strings allocation failed");
#endif
        memcpy(&strings[strings_len], str, str_len);''')
        s=once(s,'    allocated_len = 262144;','''#ifdef PISTORM4000
    if(!data) p4000_unsupported("FDT initial allocation failed");
#endif
    allocated_len = 262144;''')
        s=once(s,'    *fdt_base = fdt;','''#ifdef PISTORM4000
    if(!fdt_base) p4000_unsupported("FDT aligned allocation failed");
#endif
    *fdt_base = fdt;''')
        a='''        put_word(FDT_PROP);
        put_word(prop->op_length);
        put_word(idx);
        put_words((uint32_t *)prop->op_value, (prop->op_length + 3) >> 2);'''
        b='''#ifdef PISTORM4000
        if(node==dt_find_node("/memory") && !strcmp(prop->op_name,"reg")) {
            uint32_t cells[4];unsigned count;
            unsigned ac=dt_get_property_value_u32(node,"#address-cells",1,TRUE);
            unsigned sc=dt_get_property_value_u32(node,"#size-cells",1,TRUE);
            if(p4000_a4000_fdt_ram(ac,sc,cells,&count))
                p4000_unsupported("unsupported FDT memory cell format");
            for(unsigned i=0;i<count;i++) cells[i]=BE32(cells[i]);
            put_word(FDT_PROP);put_word(count*4);put_word(idx);put_words(cells,count);
        } else
#endif
        {
'''+a+'''
        }'''
        return once(s,a,b)
    edit('src/boards/devicetree.c',fdt)
    evidence=stage/'evidence/v198/host';evidence.mkdir(parents=True,exist_ok=True)
    (stage/'host/integration/emu68_cf4b8f9_v198.patch').write_text(''.join(changes))
    (evidence/'PREPARED_SOURCE.json').write_text(json.dumps({'source_commit':manifest['upstream_commit'],'source_verified':True,'changed_files':len(changes),'working_source':str(out),'scope':'experimental target with IACK/TAS/profile software tests; no hardware/boot qualification'},indent=2)+'\n')
    print(out)
if __name__=='__main__':main()
