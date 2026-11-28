;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;                                                              ;;
;; Copyright (C) KolibriOS team 2024. All rights reserved.      ;;
;; Distributed under terms of the GNU General Public License    ;;
;;                                                              ;;
;; Rendering of UTF-8 text that contains CJK characters.       ;;
;;                                                              ;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

;-----------------------------------------------------------------------
; draw_text_utf8
;   in:  esi -> UTF-8 string, zero terminated
;         edi -> destination buffer, 32 bit per pixel
;         ebx = width of the destination in pixels
;         ecx = colour of the text
;         edx = maximum number of characters, 0 means no limit
;   out: eax = number of characters that have been drawn
;         edi = pointer behind the last drawn glyph
;-----------------------------------------------------------------------
draw_text_utf8:
        push    ebx ecx edx esi edi ebp
        mov     [draw_text_colour], ecx
        mov     [draw_text_buffer], edi
        mov     [draw_text_width], ebx
        mov     dword [draw_text_offset], 0
        mov     dword [draw_text_count], 0
        mov     ebp, edx                 ; limit
.loop:
        test    ebp, ebp
        jz      .next
        cmp     [draw_text_count], ebp
        jae     .done
.next:
        push    ecx
        mov     ecx, 0xFFFF
        call    utf8_decode
        pop     ecx
        test    eax, eax
        jz      .done
        inc     dword [draw_text_count]
        cmp     eax, 1419
        jb      .ascii
        call    cjk_glyph_find
        test    eax, eax
        jz      .tofu
        call    draw_cjk_glyph
        jmp     .loop
.ascii:
        shl     eax, 4
        add     eax, fontUni
        call    draw_ascii_glyph
        jmp     .loop
.tofu:
        call    draw_cjk_tofu
        jmp     .loop
.done:
        mov     eax, [draw_text_count]
        mov     edi, [draw_text_buffer]
        add     edi, [draw_text_offset]
        pop     ebp edi esi edx ecx ebx
        ret

;-----------------------------------------------------------------------
; draw_ascii_glyph
;   in:  eax -> 16 bytes of an 8x16 glyph, bit 0 is the leftmost pixel
;-----------------------------------------------------------------------
draw_ascii_glyph:
        push    ebx ecx edx
        mov     ebx, eax
        xor     ecx, ecx
.row:
        mov     dl, [ebx+ecx]
        test    dl, dl
        jz      .next_row
        xor     edx, edx
        mov     eax, 1
.bit:
        test    dl, al
        jz      .next_bit
        push    eax
        push    ecx
        call    draw_text_pixel
        pop     ecx
        pop     eax
.next_bit:
        shl     eax, 1
        inc     edx
        cmp     edx, 8
        jb      .bit
.next_row:
        inc     ecx
        cmp     ecx, 16
        jb      .row
        add     dword [draw_text_offset], 8*4
        pop     edx ecx ebx
        ret

;-----------------------------------------------------------------------
; draw_cjk_glyph
;   in:  eax -> 32 bytes of a 12x16 glyph, the most significant bit of a
;        row is the leftmost pixel
;-----------------------------------------------------------------------
draw_cjk_glyph:
        push    ebx ecx edx
        mov     ebx, eax
        xor     ecx, ecx
.row:
        movzx   edx, word [ebx+ecx*2]
        xor     eax, eax
        mov     al, 0x80
.bit:
        test    dl, al
        jz      .next_bit
        push    eax
        push    ecx
        call    draw_text_pixel
        pop     ecx
        pop     eax
.next_bit:
        shr     eax, 1
        inc     edx
        cmp     edx, 12
        jb      .bit
.next_row:
        inc     ecx
        cmp     ecx, 16
        jb      .row
        add     dword [draw_text_offset], 12*4
        pop     edx ecx ebx
        ret

;-----------------------------------------------------------------------
; draw_cjk_tofu
;   draws the box that replaces a character that is not in the font
;-----------------------------------------------------------------------
draw_cjk_tofu:
        push    ebx ecx edx
        xor     ecx, ecx
.row:
        mov     dl, [cjk_tofu+ecx]
        test    dl, dl
        jz      .next_row
        xor     edx, edx
        mov     eax, 1
.bit:
        test    dl, al
        jz      .next_bit
        push    eax
        push    ecx
        call    draw_text_pixel
        pop     ecx
        pop     eax
.next_bit:
        shl     eax, 1
        inc     edx
        cmp     edx, 8
        jb      .bit
.next_row:
        inc     ecx
        cmp     ecx, 16
        jb      .row
        add     dword [draw_text_offset], 12*4
        pop     edx ecx ebx
        ret

;-----------------------------------------------------------------------
; draw_text_pixel
;   in:  eax = column, ecx = row
;-----------------------------------------------------------------------
draw_text_pixel:
        push    eax ebx edx
        mov     ebx, [draw_text_width]
        shl     ebx, 2                   ; bytes per row
        mov     eax, [draw_text_buffer]
        add     eax, [draw_text_offset]
        mov     edx, ebx
        imul    edx, ecx
        add     eax, edx
        shl     ecx, 2
        mov     edx, [draw_text_colour]
        mov     [eax+ecx], edx
        pop     edx ebx eax
        ret

uglobal
draw_text_colour   dd 0
draw_text_buffer   dd 0
draw_text_width    dd 0
draw_text_count    dd 0
draw_text_offset   dd 0
endg
