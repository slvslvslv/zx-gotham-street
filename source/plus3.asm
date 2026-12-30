; ================================================================= the +2A and +3
; These have no floating bus: nothing tells where the beam is, but for the interrupt at the top of
; the picture. So here two threads share the time. The one below thinks, once for every picture. The
; other begins at the interrupt, with everything whose time is known: it draws what stands before the
; wall, keeps an account of the time (units: 32 a line, 0 is the first line of the picture), waits for the right moment and draws the next
; wall. If it is too late for that, the picture stays another time, and only the pavement gets its
; colours.
STACK3  equ STACK-80

frame:  di
        ld sp,STACK
        ld hl,int3
        ld (0BDBEh),hl
        xor a
        ld (due),a
        ld (fresh),a
        ei
tt1:    ld a,(due)
        or a
        jr nz,tt2
        halt
        jr tt1
tt2:    dec a
        ld (due),a
        ld a,PAGE3
        out (0FDh),a
        call G_HUD
        call logic
        call logic2
        call G_RULES
        call skacc
        jr tt1

int3:   push af
        push bc
        push de
        push hl
        ex af,af'
        exx
        push af
        push bc
        push de
        push hl
        push ix
        push iy
        ld (i3sp+1),sp
        ld sp,STACK3
        ld a,(due)
        cp 2
        jr nc,$+6
        inc a
        ld (due),a
        ld hl,T3START
        ld (used),hl
        ld hl,(base)            ; what the last picture took; now there is room for so much more
        ld a,(fresh)
        or a
        jr nz,$+5
        ld hl,0                 ; there is nothing to draw
        ex de,hl
        ld hl,T3LIMIT-T3SPARE
        or a
        sbc hl,de
        call nc,extras
i3x:    ld a,(fresh)
        or a
        jr z,i3w
        ld hl,(used)
        ld (mark),hl

        ld hl,(roof_at)         ; what stands higher than the street, over the skyline:
        ld de,30                ; 15 strips, each returns into the next one,
        add hl,de               ; and the 16th back to here
        ld (rf1+1),hl
        ld e,(hl)
        ld (hl),roof_ret mod 256
        inc l
        ld d,(hl)
        ld (hl),roof_ret/256
        ld (rf2+1),de
        ld sp,(roof_at)
        ld hl,(roof_l)
        ret
roof_ret:
rf1:    ld hl,0
rf2:    ld de,0
        ld (hl),e
        inc l
        ld (hl),d
        ld sp,STACK3
        ld a,(roofc)
        ld l,a
        ld h,0
        add hl,hl
        ld de,ROOFMIN
        add hl,de
        ex de,hl
        call addu
i3dr:   call drawall
        ld hl,(used)
        ld de,(mark)
        or a
        sbc hl,de
        ld (base),hl
i3w:    ld hl,T3LIMIT           ; in time for the wall?
        ld de,(used)
        or a
        sbc hl,de
        ld a,0
        bit 7,h
        jr nz,i3late
        inc a
        ld (fresh),a
        push hl
        call setup
        pop hl
        call pause
        ld a,PAGE0
        out (0FDh),a
        xor a
        out (0FEh),a
        jp WALL3
wall_ret:
        ld a,PAGE3
        out (0FDh),a
        ld sp,zerow
        pop af
        jp FLOORA               ; the kerb of the houses: always the same 8 lines
fla_ret:
        ld a,(stepn)            ; 0..15: the slabs, 8 lines
        add a,a
        add a,FLOORTAB mod 256
        ld l,a
        ld h,FLOORTAB/256
        ld e,(hl)
        inc l
        ld d,(hl)
        ex de,hl
        ld sp,zerow
        pop af
        jp (hl)
floor_ret:
        ld sp,STACK3
        call beeper
i3end:  call music              ; (it brings bank 3 back)
i3sp:   ld sp,0
        pop iy
        pop ix
        pop hl
        pop de
        pop bc
        pop af
        exx
        ex af,af'
        pop hl
        pop de
        pop bc
        pop af
        ei
        ret

i3late: ld (fresh),a
        ld hl,T3HOLD
        ld de,(used)
        or a
        sbc hl,de
        bit 7,h
        call z,pause
cphold: ld (cpsp+1),sp          ; the colours, and nothing else
        ld sp,5B00h
        ld b,9                  ; this loop falls into step with the beam (hold.py)
cp1:    ex (sp),hl
        ex (sp),hl
        ex (sp),hl
        ex (sp),hl
        ld a,7
        dec a
        jr nz,$-1
        djnz cp1
        ld hl,CTAB
cp2:    ld b,(hl)
        inc hl
        djnz $
        ld a,(hl)
        inc hl
        ld (cp3+1),a
        add a,10
        ld (cp4+1),a
        add a,10
        ld (cp5+1),a
        ld a,(hl)
        inc hl
        ld (cp3+2),a
        ld (cp4+2),a
        ld (cp5+2),a
        ld a,(hl)
        inc hl
        ld d,a
        ld e,a
        ld c,a
        ld b,0
cp3:    ld sp,0
        push de
        push de
        push de
        push de
        push de
cp4:    ld sp,0
        push de
        push de
        push de
        push de
        push de
cp5:    ld sp,0
        push bc
        push de
        push de
        push de
        push de
        ld a,(hl)
        or a
        jr nz,cp2
cpsp:   ld sp,0
        ld hl,T3LATE
        call extras
        jp i3end

; Things that can wait: the near pavement and the sky, for HL units.
extras: ld b,0
        call exroad
        ld b,1
        call exroad
        ld d,h                  ; a line of the sky takes 100 units: times 2.5, by 256
        ld e,l
        add hl,hl
        srl d
        rr e
        add hl,de
        ld a,h
        cp 17
        jr c,$+4
        ld a,16
        or a
        jr z,ex1
        ld c,a
        call skwant             ; (keeps C)
        jr z,ex1
        ld de,90
        call addu
        jp skrun
ex1:    ld de,95
        jp addu
exroad: ld de,ROADT+18
        or a
        sbc hl,de
        jr c,er1
        push hl
        call roadpart
        pop hl
        ret nz
        ld de,ROADT+18
er1:    add hl,de
        ret

; Wait HL units.
pause:  ld a,l
        and 31
        srl a
        inc a
pa1:    dec a                   ; 14 T
        jp nz,pa1
        add hl,hl
        add hl,hl
        add hl,hl
        inc h
pa2:    dec h                   ; a line
        ret z
        ld b,15
        djnz $
        ld de,0
        jr pa2

; Draw piece A, as in engine.asm. B = the time since the last account. Before the code of a piece:
;    0 its last column   1 width   2 its time, in units of 14 T   3 what the memory adds, if it is
;    drawn while the picture is shown   4 the same for a part of it, by 512   5 first line
;    6 height in force   7 where to go on after a screen third   9 marks   11 lines-1   12 their bank
piece:  ld l,a
        ld a,b
        ld (plead+1),a
        ld h,PTAB/256
        ld e,(hl)
        inc h
        ld d,(hl)
        inc h
        ld a,(hl)
        out (0FDh),a
        ex af,af'
        ex de,hl
fcol:   ld a,0
        add a,(hl)
        ld e,a
        cp 34
        jr nc,pclip3
        inc hl
        inc a
        sub (hl)
        jr c,pclip4
fmin:   cp 0
        jr c,pclip4
        inc hl
        ld (ptp+1),hl
        inc hl
        inc hl
        inc hl
ftop:   ld a,0
        add a,(hl)
        ld d,a
        inc hl
        cp (hl)
        jp nz,repatch
patched:
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        ld (x3ret+1),bc
        ld a,b                  ; a step over a screen third in it takes 29 T more
        and 80h
        rlca
        rlca
        rlca
        ld c,a
        ld a,(plead+1)
        add a,c
        ld (plead+1),a
        ld bc,5
        add hl,bc
        ld (pcode+1),hl
        ld l,d
        ld h,LINELO/256
        ld a,(hl)
        inc h
        ld h,(hl)
        ld l,a
        ld d,b
        add hl,de
        call ptime
        ld (psp+1),sp
        ld sp,NEXTROW
pcode:  jp 0

pclip3: ld a,(plead+1)          ; it is not on the screen
        sub CLIP3
pc3:    ld e,a
        ld d,0
        jp addu
pclip4: ld a,(plead+1)          ; found out a little later
        sub CLIP3B
        jr pc3
pclip2: ld de,EMPTY2
        jp addu
pclipj: ld de,EMPTYI+8
        jp addu
pclipi: ld de,EMPTYI
        jp addu
pclip:  ld de,EMPTY1
        jp addu

; When will this piece be done? The slow memory makes it longer while the picture is shown, and the
; more regularly the more alike all is: there each piece begins at the same point of a line.
ptime:  exx
plead:  ld de,0
ptp:    ld hl,0
        ld c,(hl)
        inc hl
        ld b,(hl)
        ld hl,(used)
        add hl,de
        ld e,c
        bit 7,h
        jr z,pt2
        add hl,de
        add hl,de
        bit 7,h
        jr nz,pt5               ; all of it before the picture
        or a                    ; it would still be at work when the picture begins: how long that takes is
        sbc hl,de               ; hard to foretell, so it waits for the picture
        or a
        sbc hl,de
        push bc
        call cross
        pop bc
        ld e,c
        jr pt3
pt2:    call align
pt3:    add hl,de
        add hl,de
        ld e,b
        add hl,de
pt5:    ld (used),hl
        exx
        ret

; Wait for the next line of the picture: HL = the time. Then work in the slow memory while the beam
; leaves the picture on the right: who comes late gets less of the waits, so the error of the account
; becomes less than half.
cross:  ld a,CROSSX             ; the same for the first line of the picture. HL = now, before it
        sub l
        and 31
        ld c,a
        srl a
        jr c,$+2
        inc a
cr1:    dec a
        jp nz,cr1
        ld a,c
        add a,32                ; (it takes a line itself)
        add a,l
        ld l,a
        jr nc,$+3
        inc h
cr2:    bit 7,h
        jr z,cr4
        ld a,11
cr3:    dec a                   ; a line, 228 T
        jp nz,cr3
        ld a,(0)
        ld a,l
        add a,32
        ld l,a
        jr nc,$+3
        inc h
        jr cr2
cr4:    ld a,l
        add a,CROSSV
        ld l,a
        jp lock3
packed:
        ld b,(hl)               ; perhaps one step more to a new row of characters
        ld a,d
        and 7
        ld c,a
        ld a,b
        cp c
        ld a,(plead+1)          ; (it is here sooner than the others)
        jr nc,$+4
        add a,8
        sub 2
        ld b,a
        ld a,(used+1)           ; and its beginning longer while the picture is shown
        rla
        ld a,b
        jr c,$+4
        add a,PACKIN
        ld b,a
        ld a,d                  ; the step over a screen third is shorter
        and 48
        cp 48
        ld a,b
        jr nz,$+4
        sub 3
        ld (plead+1),a
        call ptime
        jp packe2
align:  ld a,LOCKX
        sub l
        and 31
        ld c,a
        srl a
        jr c,$+2
        inc a
al1:    dec a
        jp nz,al1
        ld a,c
        add a,LOCKED
        add a,l
        ld l,a
        jr nc,$+3
        inc h
        jp lock3

; DE units more, and a few again while the picture is shown.
addi:   call addu
        bit 7,h
        ret nz
        ld de,15
addu:   ld hl,(used)
        add hl,de
        ld (used),hl
        ret

due:    db 0                    ; steps of the game to be done
fresh:  db 0                    ; a new wall, and nothing on it yet
base:   dw 0                    ; time of the last roofs and sprites
mark:   dw 0
CTAB:
        include "ctab.asm"
