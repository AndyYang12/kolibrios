;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;                                                              ;;
;; Copyright (C) KolibriOS team 2024. All rights reserved.      ;;
;; Distributed under terms of the GNU General Public License    ;;
;;                                                              ;;
;; UTF-8 decoder used by the CJK text renderer.                 ;;
;;                                                              ;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

;-----------------------------------------------------------------------
; utf8_decode
;   in:  esi -> pointer to an UTF-8 sequence
;         ecx = maximum number of bytes that may be read
;   out: eax = code point (0xFFFD for an invalid sequence)
;         esi = pointer to the next sequence
;-----------------------------------------------------------------------
utf8_decode:
        test    ecx, ecx
        jz      .invalid
        movzx   eax, byte [esi]
        test    eax, eax
        jz      .end
        cmp     eax, 0x80
        jb      .ascii
        cmp     eax, 0xC0
        jb      .invalid
        cmp     eax, 0xE0
        jb      .two
        cmp     eax, 0xF0
        jae     .invalid
; three byte sequence
        cmp     ecx, 3
        jb      .invalid
        movzx   ebx, byte [esi+1]
        movzx   edx, byte [esi+2]
        and     ebx, 0xC0
        cmp     ebx, 0x80
        jne     .invalid
        and     edx, 0xC0
        cmp     edx, 0x80
        jne     .invalid
        and     ebx, 0x3F
        and     edx, 0x3F
        sub     eax, 0xE0
        shl     eax, 6
        or      eax, ebx
        shl     eax, 6
        or      eax, edx
        add     esi, 3
        sub     ecx, 3
        ret
; two byte sequence
.two:
        cmp     ecx, 2
        jb      .invalid
        movzx   ebx, byte [esi+1]
        and     ebx, 0xC0
        cmp     ebx, 0x80
        jne     .invalid
        and     ebx, 0x3F
        sub     eax, 0xC0
        shl     eax, 6
        or      eax, ebx
        add     esi, 2
        sub     ecx, 2
        ret
.ascii:
        inc     esi
        dec     ecx
        ret
.end:
        xor     eax, eax
        ret
.invalid:
        mov     eax, 0xFFFD
        inc     esi
        dec     ecx
        ret

;-----------------------------------------------------------------------
; utf8_decode_nolimit
;   in:  esi -> pointer to an UTF-8 sequence, the string is zero terminated
;   out: eax = code point (0xFFFD for an invalid sequence)
;         esi = pointer to the next sequence
;   This decoder handles the one, two and three byte sequences, the four
;   byte sequences are rejected, they are not needed for CJK.
;-----------------------------------------------------------------------
utf8_decode_nolimit:
        movzx   eax, byte [esi]
        test    eax, eax
        jz      .end
        cmp     eax, 0x80
        jb      .ascii
        cmp     eax, 0xC0
        jb      .invalid
        cmp     eax, 0xE0
        jb      .two
        cmp     eax, 0xF0
        jae     .invalid
        movzx   ebx, byte [esi+1]
        movzx   edx, byte [esi+2]
        and     ebx, 0xC0
        cmp     ebx, 0x80
        jne     .invalid
        and     edx, 0xC0
        cmp     edx, 0x80
        jne     .invalid
        and     ebx, 0x3F
        and     edx, 0x3F
        sub     eax, 0xE0
        shl     eax, 6
        or      eax, ebx
        shl     eax, 6
        or      eax, edx
        add     esi, 3
        ret
.two:
        movzx   ebx, byte [esi+1]
        and     ebx, 0xC0
        cmp     ebx, 0x80
        jne     .invalid
        and     ebx, 0x3F
        sub     eax, 0xC0
        shl     eax, 6
        or      eax, ebx
        add     esi, 2
        ret
.ascii:
        inc     esi
        ret
.end:
        xor     eax, eax
        ret
.invalid:
        mov     eax, 0xFFFD
        inc     esi
        ret

;-----------------------------------------------------------------------
; utf8_is_cjk
;   in:  eax = code point
;   out: CF = 1 when the code point has to be rendered with the CJK font
;-----------------------------------------------------------------------
utf8_is_cjk:
        cmp     eax, 0x3000
        jb      .no
        cmp     eax, 0x3100
        jb      .yes                 ; CJK punctuation and kana
        cmp     eax, 0x4E00
        jb      .no
        cmp     eax, 0xA000
        jb      .yes                 ; unified ideographs
        cmp     eax, 0xFF00
        jb      .no
        cmp     eax, 0xFFF0
        jb      .yes                 ; fullwidth forms
.no:
        clc
        ret
.yes:
        stc
        ret
