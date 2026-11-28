;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;                                                              ;;
;; Copyright (C) KolibriOS team 2024. All rights reserved.      ;;
;; Distributed under terms of the GNU General Public License    ;;
;;                                                              ;;
;; Manager of the 12x16 CJK point matrix fonts.                ;;
;;                                                              ;;
;; A font file has the following layout:                       ;;
;;   0   4  magic "KOF1"                                      ;;
;;   4   2  version                                           ;;
;;   6   2  cell width in pixels (12)                          ;;
;;   8   2  cell height in pixels (16)                         ;;
;;  10   2  bytes per glyph row (2)                            ;;
;;  12   4  number of glyphs                                   ;;
;;  16   4  offset of the code point index                     ;;
;;  20   4  offset of the glyph data                           ;;
;;  32   .. code point index, one dword per glyph, ascending   ;;
;;  ..   .. glyph data, 32 bytes per glyph:                    ;;
;;            16 rows, two bytes per row, the most significant ;;
;;            bit of a row is the leftmost pixel                ;;
;;                                                              ;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

include "font_sub.inc"

;-----------------------------------------------------------------------
; state of the currently active font
;-----------------------------------------------------------------------
; the state of the font manager has to be writable, the font data itself
; is read only and stays in the initialized global data section
uglobal
cjk_font_external   dd 0
cjk_font_ext_index  dd 0
cjk_font_ext_count  dd 0
cjk_font_ext_data   dd 0
; the box that is drawn when a character is not present in the font
cjk_tofu:
        db 0x18,0x18,0x18,0x18,0x18,0x18,0x18,0x18
        db 0x18,0x18,0x18,0x18,0x18,0x18,0x18,0x18
endg

;-----------------------------------------------------------------------
; cjk_glyph_find
;   in:  eax = code point
;   out: eax = pointer to the 32 bytes of the glyph, 0 when not found
;        the registers esi and edi are preserved
;   The font that is built into the kernel is used, its address is taken
;   from a label at runtime, so that it stays valid no matter where the
;   kernel image is loaded.
;-----------------------------------------------------------------------
cjk_glyph_find:
;   in:  eax = code point
;   out: eax = pointer to the 32 bytes of the glyph, 0 when not found
;        the registers esi and edi are preserved
;   The code point index of the built in font is located at runtime, so that
;   the font is found no matter how the kernel image is loaded.
        push    ebx ecx edx esi
        push    eax                     ; the code point
        call    .get_index
.get_index:
        pop     ebx
        add     ebx, cjk_font_sub_index - .get_index
        mov     ecx, cjk_font_sub_count
        test    ecx, ecx
        jz      .none
        xor     edx, edx                 ; the low bound
        mov     esi, ecx                 ; the high bound (exclusive)
.loop:
        cmp     edx, esi
        jae     .none
        mov     eax, edx
        add     eax, esi
        shr     eax, 1                   ; the middle
        push    eax
        mov     eax, [ebx+eax*4]
        cmp     eax, [esp+4]             ; compare with the code point
        jb      .left
        ja      .right
        pop     eax
        shl     eax, 5                   ; 32 bytes per glyph
; the glyph data directly follows the code point index
        mov     ecx, cjk_font_sub_count
        shl     ecx, 2
        add     ebx, ecx
        add     eax, ebx
        jmp     .done
.left:
        pop     eax
        mov     esi, eax
        jmp     .loop
.right:
        pop     eax
        mov     edx, eax
        inc     edx
        jmp     .loop
.none:
        xor     eax, eax
.done:
        add     esp, 4                   ; drop the code point
        pop     esi edx ecx ebx
        ret

;-----------------------------------------------------------------------
; cjk_reverse8
;   in:  al = byte
;   out: al = byte with the bit order reversed
;   The registers ecx and edx are preserved.
;-----------------------------------------------------------------------
cjk_reverse8:
        push    ecx edx
        mov     ecx, eax
        shr     ecx, 1
        and     ecx, 0x55555555
        sub     eax, ecx
        mov     ecx, eax
        shr     ecx, 2
        and     ecx, 0x33333333
        sub     eax, ecx
        mov     ecx, eax
        shr     ecx, 4
        and     ecx, 0x0F0F0F0F
        sub     eax, ecx
        bswap   eax
        shr     eax, 24
        pop     edx ecx
        ret

;-----------------------------------------------------------------------
; cjk_reverse4
;   in:  al = nibble
;   out: al = nibble with the bit order reversed
;   The registers ecx and edx are preserved.
;-----------------------------------------------------------------------
cjk_reverse4:
        push    ecx edx
        mov     ecx, eax
        and     eax, 1
        shl     eax, 3
        mov     edx, ecx
        and     edx, 2
        shl     edx, 1
        or      eax, edx
        mov     edx, ecx
        and     edx, 4
        shr     edx, 1
        or      eax, edx
        mov     edx, ecx
        and     edx, 8
        shr     edx, 3
        or      eax, edx
        pop     edx ecx
        ret

;-----------------------------------------------------------------------
; cjk_font_install
;   in:  esi = pointer to a font file image
;         ecx = size of the font file image
;   out: eax = 0 when the font has been installed
;-----------------------------------------------------------------------
cjk_font_install:
        push    ebx ecx edx esi edi
        cmp     ecx, 32
        jb      .error
        cmp     dword [esi], 'KOF1'
        jne     .error
        mov     eax, [esi+12]            ; number of glyphs
        test    eax, eax
        jz      .error
        mov     ebx, [esi+16]            ; offset of the code point index
        mov     edx, [esi+20]            ; offset of the glyph data
        test    ebx, ebx
        jz      .error
        test    edx, edx
        jz      .error
        mov     edi, eax
        shl     edi, 2
        add     edi, ebx
        cmp     edi, ecx
        ja      .error
        mov     edi, eax
        shl     edi, 5
        add     edi, edx
        cmp     edi, ecx
        ja      .error
        ; copy the font into the kernel heap
        stdcall kernel_alloc, ecx
        test    eax, eax
        jz      .error
        mov     edi, eax                 ; destination
        mov     ebx, eax                 ; keep the address of the copy
        push    ecx
        push    esi
        rep     movsb
        pop     esi
        pop     ecx
        ; release the font that was installed before
        mov     esi, [cjk_font_external]
        test    esi, esi
        jz      .no_free
        stdcall kernel_free, esi
.no_free:
        mov     [cjk_font_external], ebx
        mov     eax, [ebx+12]            ; number of glyphs
        mov     [cjk_font_ext_count], eax
        mov     eax, [ebx+16]            ; offset of the code point index
        add     eax, ebx
        mov     [cjk_font_ext_index], eax
        mov     eax, [ebx+20]            ; offset of the glyph data
        add     eax, ebx
        mov     [cjk_font_ext_data], eax
        xor     eax, eax
        jmp     .done
.error:
        mov     eax, 1
.done:
        pop     edi esi edx ecx ebx
        ret
