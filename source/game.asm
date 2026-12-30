; The rules of the game, the menu and the panel: all that is not drawn in step with the beam.
; It lives in bank 3, which is paged in whenever nothing is drawn. The engine calls it through
; the table at the beginning.
        include "eng.inc"

        org 0C000h
        jp boot
        jp menu
        jp rules
        jp hud
        jp auto
        if P3
        jp keys3
        endif

        if P3
keys3:   ld bc,0DFFEh
        in a,(c)
        cpl
        and 3                   ; P right, O left
        ld e,a
        ld b,0FBh
        in a,(c)
        rra
        jr c,kln1
        set K_UP,e              ; Q
kln1:    ld b,0FDh
        in a,(c)
        rra
        jr c,kln2
        set K_DOWN,e            ; A
kln2:    ld b,7Fh
        in a,(c)
        cpl
        rra
        jr nc,kln3
        set K_PUNCH,e           ; SPACE
kln3:    bit 1,a
        jr z,kln6
        set K_KICK,e            ; M
kln6:    bit 2,a
        jr z,kln7
        set K_JUMP,e            ; N
kln7:    bit 3,a
        jr z,kln12
        set K_SPEC,e            ; B
kln12:   ld a,(kemp)
        or a
        ret z
        in a,(1Fh)              ; Kempston: right, left, down, up, fire
        ld d,a
        and 3
        or e
        ld e,a
        bit 2,d
        jr z,klk1
        set K_DOWN,e
klk1:    bit 3,d
        jr z,klk2
        set K_UP,e
klk2:    bit 4,d
        ret z
        set K_PUNCH,e
        ret
        endif

; ======================================================================== boot
boot:   ld hl,0BE00h            ; interrupts lead to BDBD wherever the bus is
        ld de,0BE01h
        ld bc,256
        ld (hl),0BDh
        ldir
        ld a,0C3h
        ld (0BDBDh),a
        ld hl,tick
        ld (0BDBEh),hl          ; (the menu does this again: the game on the +3 has its own)
        ld a,0BEh
        ld i,a
        im 2
        ei
        halt
        in a,(1Fh)              ; in the border an idle Kempston interface reads
        add a,1                 ; 0 and an empty port 255
        sbc a,a
        cpl
        ld (kemp),a

; ======================================================================== menu
; Also the end of a game: nothing is on the stack that matters.
menu:   di
        ld sp,STACK
        ld hl,tick
        ld (0BDBEh),hl
        call dark
        call better             ; a new record?
        jr nc,me2
        ld hl,score
        ld de,record
        ld bc,3
        ldir
me2:    ld a,(demo)
        or a
        jr z,me11
me0:    ld hl,0
        ld (score),hl
        ld (score+1),hl
me11:   xor a
        ld (demo),a
        ld hl,4800h             ; two thirds of the screen: empty
        ld de,4801h
        ld bc,0FFFh
        ld (hl),a
        ldir
        ld hl,TITLE             ; the title: 24 lines at the end of the first third
        ld de,5000h
        push de
        call unpack
        pop hl
        ld de,40A0h
me3:    ld bc,96
        ldir                    ; (this goes on to the next line)
        ld e,0A0h
        bit 3,d
        jr z,me3
        ld hl,5000h
        ld de,5001h
        ld bc,2FFh
        ld (hl),l
        ldir
        ld hl,TEXTS
me4:    ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,d
        or a
        jr z,me5
        call print
        jr me4
me5:    ld hl,ICONS
        ld de,5041h             ; row 18
        call icon
        ld e,4Bh
        call icon
        ld e,53h
        call icon
        ld hl,record+2
        ld de,50A7h
        call number
        ld hl,score+2
        ld de,50B7h
        call number
        call clean
        ld a,14                 ; he stands in front
        ld (FIGHT+F_Y),a
        ld a,48/8-2
        ld (hxcol+1),a
        ld a,FULL
        ld (ammo),a
        ld hl,MENUCOL
        ld de,58A0h
        call unpack
        ld hl,moves
        ld (mv_at),hl
        ld a,1
        ld (mv_t),a
        ld a,8                  ; (the first one is next)
        ld (mv_row),a
        ld hl,WAITDEMO
        ld (patient),hl
        ld a,255
        ld (armed),a

        call install

meloop: ei                      ; one turn each frame
        halt
        di
        call steady
        jp RACE+32              ; the colours of the moon and the title, line by line
raced:  ld sp,STACK
        call effects
        call music
        ld hl,sk_acc            ; the sky goes on
        inc (hl)
        ld c,4
        call skrun

        ld hl,mv_t              ; he shows every move, and its line is lit
        dec (hl)
        jr nz,mv3
        ld hl,(mv_at)
mv1:    ld a,(hl)
        inc hl
        cp 255
        jr nz,mv2
        push hl
        ld bc,0705h
        call light
        ld hl,mv_row
        inc (hl)
        ld a,(hl)
        cp 9
        pop hl
        jr c,$+9
        xor a
        ld (mv_row),a
        ld hl,moves+1
        ld bc,4646h
        call light
        jr mv1
mv2:    ld (mv_k),a
        ld a,(hl)
        inc hl
        ld (mv_at),hl
        ld (mv_t),a
mv3:    ld a,(mv_k)
        ld e,a
        call ln11
        xor a                   ; his bullets are not shown
        ld (SHOTS),a
        ld (SHOTS+10h),a
        ld (fx_left),a
        ld (over),a

        ld hl,ticks
        inc (hl)

        ld hl,46E1h             ; his place, which the beam has left by now: lines 62 to 135,
        ld b,74                 ; ten columns. First the old picture goes, then he is drawn
        xor a
me6:    ld c,l
        rept 9
        ld (hl),a
        inc l
        endm
        ld (hl),a
        ld l,c
        inc h
        ld a,h
        and 7
        jr nz,me7
        ld a,l
        add a,32
        ld l,a
        jr c,me7
        ld a,h
        sub 8
        ld h,a
me7:    xor a
        djnz me6
        call drawmenu

        call keys
        ld a,e
        and 10h
        ld hl,armed             ; the key must have been up before
        jr z,me9
        inc (hl)
        dec (hl)
        jr z,newgame
        jr me10
me9:    ld (hl),a
me10:   ld hl,(patient)
        dec hl
        ld (patient),hl
        ld a,h
        or l
        jp nz,meloop
        inc a
        ld (demo),a

; ==================================================================== new game
newgame:
        call dark
        ld c,1                  ; the sky blue and the moon yellow again: the menu may have ended in a flash of
        call skyall             ; lightning, or with the moon half white
        ld a,(sk_dir)           ; (a step of the sky that is under way needs the old place of the moon as well)
        dec a
        ld a,(sk_moon)
        jr nz,$+3
        dec a
        call ss4
        call restore            ; the wall's code gets its place back
        ld hl,48A0h             ; what the menu has left in the window
        ld de,48A1h
        ld bc,75Fh
        ld (hl),0
        ldir
        ld hl,PANEL
        ld de,5000h
        call unpack
        ld a,10h                ; (the first line of the window has an odd number of
        ld (40A0h),a            ; pixels in every byte, even in the hidden ones)
        ld (40BFh),a
        call clean
        ld a,HX/8-2
        ld (hxcol+1),a
        ld hl,0
        ld (px),hl
        ld (fpx),hl
        ld (score),hl
        xor a
        ld (score+2),a
        ld (wave),a
        ld (waved),a
        ld (tosend),a
        ld (alive),a
        ld (stepn),a
        ld (taught),a
        ld a,3
        ld (bonusn),a
        ld a,FULL
        ld (ammo),a
        ld hl,shown             ; draw all digits anew
        ld b,8
        ld a,255
ng1:    ld (hl),a
        inc hl
        djnz ng1
        ld a,3                  ; it stays dark until everything has been drawn
        ld (dawn),a
        jp frame

; Carry: this is a new record. The last digits come first.
better: ld a,(demo)             ; (the machine's own games do not count)
        or a
        ret nz
        ld hl,score
        ld de,record
        ld b,3
be1:    ld a,(de)
        sbc a,(hl)
        inc hl
        inc de
        djnz be1
        ret

; Nobody there but the hero, nothing in the air, no sound.
clean:  ld hl,FIGHT
        ld de,FIGHT+1
        ld bc,8Fh
        ld (hl),0
        ldir
        ld hl,FXTAB
        ld de,FXTAB+1
        ld bc,FXPTS-1
        ld (hl),b
        ldir
        ld hl,order
        ld b,NF
        ld a,F_Y
cl1:    ld (hl),a
        inc l
        add a,16
        djnz cl1
        ld hl,FIGHT
        inc (hl)
        ld a,6
        ld (FIGHT+F_Y),a
        ld a,HEROHP
        ld (FIGHT+F_HP),a
        ld a,HX
        ld (FIGHT+F_X),a
        xor a
        ld hl,CLEAR
        ld b,NCLEAR
cl2:    ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (de),a
        djnz cl2
        dec a
        ld (roadn),a
        ld (roadn+1),a
        ret
CLEAR:  dw stopt,shake,spark,aim,gunt,over,msgt,press,held,landed,fx_left,fx_busy,waits,roadw,owed,load,msgb,calm,mv_k
NCLEAR  equ 19

dark:   ld hl,58A0h             ; everything below the sky: black
        ld de,58A1h
        ld bc,25Fh
        ld (hl),0
        ldir
        ret

; Colour line (mv_row) of the list: B the keys, C what they do. Keeps HL.
light:  ld a,(mv_row)
        cp 9
        ret nc
        push hl
        add a,9
        ld l,a
        ld h,0
        rept 5
        add hl,hl
        endm
        ld de,580Bh
        add hl,de
        ld d,8
li1:    ld (hl),b
        inc l
        dec d
        jr nz,li1
        ld d,11
li2:    ld (hl),c
        inc l
        dec d
        jr nz,li2
        pop hl
        ret

; ------------------------------------------------------------- the menu's colours
; Many colours in one character cell: the code that changes them in step with the beam. It needs
; memory that the ULA never slows down, so while the menu is on, it stands in the place of the
; first part of the wall's code. After HALT every turn takes exactly the same time.
RACE    equ WALL
NLINE   equ 21                  ; lines of the title
LSIZE   equ 26                  ; its code for a line: 228 T-states with the ULA's waiting
rc_src: ; the colours of the moon's 32 lines come first, see MOONPAL
        ds 32
        ld bc,MOONWAIT          ; until the beam draws the first line
rc1:    dec bc
        ld a,b
        or c
        jr nz,rc1
        ld b,32
        ld d,RACE/256
rm_h:   ld h,58h
rm1:    ld a,c                  ; C = this line; behind the beam the next one's colour is set
        inc a
        and 31
        ld c,a
        and 18h
        add a,a
        add a,a
rm_col: add a,0
        ld l,a
        ld a,c
        or RACE mod 256
        ld e,a
        ld a,(de)
        rept 4
        ld (hl),a
        inc l
        endm
        ld (hl),a
rm_six: inc l                   ; or NOP: only five cells
        ld (hl),a
        ld a,5
        dec a
        jr nz,$-1
        nop
        djnz rm1
        ld bc,TITLEWAIT
rc2:    dec bc
        ld a,b
        or c
        jr nz,rc2
        nop
        nop
        ld de,4747h             ; the gleam
rc_end:

tl_src: ld bc,0
        ld hl,0
        ld sp,5800h
        rept 7
        push bc
        endm
        ld sp,5800h
        rept 7
        push bc
        endm

RLINES  equ RACE+rc_end-rc_src
RACEN   equ rc_end-rc_src+NLINE*LSIZE+3

restore:
        ld hl,STASH
        ld de,RACE
        ld bc,RACEN
        ldir
        ret

install:
        ld hl,RACE
        ld de,STASH
        ld bc,RACEN
        ldir
        ld hl,rc_src
        ld de,RACE
        ld bc,rc_end-rc_src
        ldir
        ld c,b                  ; the title: C = line
in1:    push bc
        push de
        ld hl,tl_src
        ld bc,LSIZE
        ldir
        pop ix
        pop bc
        ld a,c
        and 18h
        add a,a
        add a,a
        add a,0A0h+16
        ld (ix+7),a
        add a,14
        ld (ix+17),a
        inc c
        ld a,c
        cp NLINE
        jr nz,in1
        ex de,hl
        ld (hl),0C3h
        inc hl
        ld (hl),raced mod 256
        inc hl
        ld (hl),raced/256
        xor a
        ld (pal_n),a
        ld (gl_f),a
        ld (bolt),a
        ld (slot),a
        ld a,20
        ld (gl_t),a
        ld hl,PALOFF            ; at first the title is black
        ld (slots),hl
        ld (slots+2),hl
        jp moonat

; Before the picture begins: what always takes the same time, but for a few T-states.
steady: ld hl,clock
        inc (hl)
        ld a,(hl)
        rra
        jr c,sy0
        ld hl,flow              ; the colours flow through one half of the title's code,
        inc (hl)
        ld hl,slots+2
        ld ix,RLINES+4
        jr sy1
sy0:    ld a,(hl)               ; then through the other
        ld hl,unused
        inc (hl)
        ld hl,slots
        ld ix,RLINES+1
sy1:    ld e,(hl)
        inc hl
        ld d,(hl)
        call paint
        ld a,(clock)            ; light runs over the moon
        rrca
        rrca
        and 63
        ld c,a
        ld b,0
        ld hl,MOONPAL
        add hl,bc
        ld de,RACE
        ld bc,32
        ldir
; SPACE TO START, and the line of the list that he shows: light runs through the letters.
        ld a,(clock)
        rrca
        neg
        ld c,a
        ld hl,5AE8h
        ld de,WAVE1
        ld b,14
        call wv1
        ld a,(mv_row)
        add a,9
        rrca
        rrca
        rrca
        ld h,a
        and 0E0h
        add a,0Bh
        ld l,a
        ld a,h
        and 3
        add a,58h
        ld h,a
        ld de,WAVE2
        ld b,19
wv1:    ld a,c
        and 31
        push hl
        ld l,a
        ld h,0
        add hl,de
        ld a,(hl)
        pop hl
        ld (hl),a
        inc hl
        inc c
        djnz wv1
        ret

; What else moves in the picture.
effects:
        ld a,(clock)
        rra
        jr c,efwait
        ld hl,gl_f              ; now and then a gleam runs over the title and leaves new colours
        ld a,(hl)
        or a
        jr nz,ef4
        ld hl,gl_t
        dec (hl)
        jr nz,efwait
        ld (hl),130
        ld a,1
        ld (gl_f),a
        ld hl,slot
        ld a,(hl)
        xor 1
        ld (hl),a
        ld hl,slots
        jr z,$+4
        inc hl
        inc hl
        ld a,(pal_n)
        ld c,a
        inc a
        cp NPAL
        jr c,$+3
        xor a
        ld (pal_n),a
        ld a,c
        rrca
        rrca
        rrca
        ld c,a
        ld b,0
        push hl
        ld hl,PAL0
        add hl,bc
        ex de,hl
        pop hl
        ld (hl),e
        inc hl
        ld (hl),d
        jr moonat
efwait: ld bc,190               ; without the gleam: take as long, or he would be drawn anew
ef5:    dec bc                  ; before the beam has left him
        ld a,b
        or c
        jr nz,ef5
        jr moonat
ef4:    inc (hl)
        cp 20
        jr c,$+4
        ld (hl),0
        call gleam

; The moon has moved, perhaps: tell the code where it is.
moonat: ld a,(sk_moon)          ; its box begins here; the cells as in skstart
        ld c,a
        rrca
        rrca
        rrca
        and 31
        ld e,a
        ld a,c
        and 7
        cp 7
        ld d,2Ch                ; INC L
        jr z,$+4
        ld d,0
        ld a,d
        ld (RACE+rm_six-rc_src),a
        ld a,e
        ld (RACE+rm_col-rc_src+1),a
        dec a                   ; at an edge of the screen: write somewhere else
        cp 24
        ld a,58h
        jr c,$+4
        ld a,MSGBUF/256
        ld (RACE+rm_h-rc_src+1),a

        ld hl,bolt              ; lightning
        ld a,(hl)
        or a
        jr z,bo2
        dec (hl)
        ld c,47h
        cp 12
        jr z,bo3
        ld c,1
        cp 10
        jr z,bo3
        ld c,45h
        cp 6
        jr z,bo3
        ld c,1
        cp 3
        jr z,bo3
        ret
bo2:    ld a,(clock)
        or a
        ret nz
        call rnd
        and 1
        ret z
        ld a,12
        ld (bolt),a
        ret
bo3:    ld a,(RACE+rm_h-rc_src+1)
        cp 58h
        ret nz
skyall: ld hl,5801h
        ld b,4
bo4:    rept 29
        ld (hl),c
        inc l
        endm
        ld a,l
        add a,3
        ld l,a
        djnz bo4
        ret

; Palette DE into the instructions from IX on.
paint:  ld a,(flow)
        ld c,a
        ld b,NLINE
pa1:    ld a,c
        and 31
        ld l,a
        ld h,0
        add hl,de
        ld a,(hl)
        ld (ix+0),a
        ld (ix+1),a
        push de
        ld de,LSIZE
        add ix,de
        pop de
        inc c
        djnz pa1
        ret

; The gleam is at step A, 1..20: a slanting line of PUSH DE, and behind it the new colours.
gleam:  dec a
        ld c,a
        ld a,(slot)
        or a
        ld a,0C5h               ; PUSH BC
        jr z,$+4
        ld a,0E5h               ; PUSH HL
        ld (gl3+1),a
        ld hl,RLINES
        ld b,NLINE
        ld d,5                  ; lines until it is one step further to the left
gl1:    push hl
        ld a,c
        call gl4
        jr nc,gl2
        ld (hl),0D5h            ; PUSH DE
gl2:    pop hl
        push hl
        ld a,c
        dec a
        call gl4
        jr nc,$+4
gl3:    ld (hl),0C5h
        pop hl
        dec d
        jr nz,gl5
        ld d,5
        dec c
gl5:    ld a,l
        add a,LSIZE
        ld l,a
        jr nc,$+3
        inc h
        djnz gl1
        ret
gl4:    cp 14                   ; the PUSH of the pair of columns A, 0..13; no carry: outside
        ret nc
        cp 7
        jr nc,$+4
        add a,17
        neg
        add a,32
        push de
        ld e,a
        ld d,0
        add hl,de
        pop de
        scf
        ret

icon:   push de
        ld b,16
ic1:    ld a,(hl)
        ld (de),a
        inc hl
        inc e
        ld a,(hl)
        ld (de),a
        inc hl
        dec e
        inc d
        bit 3,d
        jr z,ic2
        ld d,50h
        set 5,e
ic2:    djnz ic1
        pop de
        ret

; Six decimal digits, HL = the first two, DE = the screen.
number: ld b,3
nu1:    ld a,(hl)
        rrca
        rrca
        rrca
        rrca
        call nu2
        ld a,(hl)
        call nu2
        dec hl
        djnz nu1
        ret
nu2:    and 15
        push hl
        call glyph
        pop hl
        ret

; Print the text at HL at DE. Texts are numbers of glyphs, and 255 ends them.
print:  ld a,(hl)
        inc hl
        cp 255
        ret z
        push hl
        call glyph
        pop hl
        jr print

; Glyph A at DE; DE goes on to the next place.
glyph:  ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        push de
        ld de,FONT
        add hl,de
        pop de
        push de
        rept 7
        ld a,(hl)
        ld (de),a
        inc hl
        inc d
        endm
        ld a,(hl)
        ld (de),a
        pop de
        inc de
        ret

; Unpack from HL to DE, see lz.py.
unpack: ld a,80h                ; A = bits still to come, and a one behind the last
un1:    call unbit
        jr nc,un2
        ldi                     ; one byte as it is
        jr un1
un2:    ld bc,1                 ; a repetition: its length less one
un3:    call unbit
        jr nc,un4
        call unbit
        rl c
        rl b
        jr nc,un3
        ret                     ; 65536: the end
un4:    inc bc
        push af
        ld a,(hl)               ; how far back
        inc hl
        push hl
        cp 128
        jr c,un5
        and 127
        ld l,(hl)
        ld h,a
        ex (sp),hl
        inc hl
        ex (sp),hl
        jr un6
un5:    ld l,a
        ld h,0
un6:    ld a,e
        scf
        sbc a,l
        ld l,a
        ld a,d
        sbc a,h
        ld h,a
        ldir
        pop hl
        pop af
        jr un1
unbit:  add a,a
        ret nz
        ld a,(hl)
        inc hl
        rla
        ret

; ======================================================================= rules
; Once in a picture, after everybody has moved.
rules:  ld hl,dawn
        ld a,(hl)
        or a
        jr z,ru0
        dec (hl)
        ret nz
        ld hl,COLOURS
        ld de,58A0h
        if P3
        di                      ; (it copies from itself, and the pavement must not be painted meanwhile)
        call unpack
        ei
        ret
        else
        jp unpack
        endif
ru0:    ld hl,msgb              ; a message is being made: a row a picture, then it appears
        ld a,(hl)
        or a
        jr z,ru1
        dec (hl)
        jp msgrow
ru1:    ld hl,msgt
        ld a,(hl)
        or a
        jr z,ru2
        dec (hl)
        ld a,(hl)
        cp 109                  ; it has just been drawn for the first time,
        ld a,YEL_
        call z,msgcol
        ld a,(msgt)
        cp 1                    ; or for the last
        ld a,SKYLINE_
        call z,msgcol
ru2:    ld a,(over)
        or a
        jr nz,isover
        ld hl,guarded           ; a bullet that did nothing: twice in a game he is told what helps
        ld a,(hl)
        or a
        jr z,ru4
        ld (hl),0
        ld a,(demo)
        ld hl,taught
        or (hl)
        cp 2
        jr nc,ru4
        inc (hl)
        ld hl,M_FISTS
        ld c,9
        call say
ru4:    ld ix,ITEM
        ld a,(ix+F_ON)
        or a
        call nz,item
        ld a,(tosend)           ; a wave is over when all have come and gone
        or a
        jr nz,ru3
        ld a,(alive)
        or a
        ret nz
        jp newwave
ru3:    ld a,(alive)            ; not more than so many at a time
        ld hl,crowd
        cp (hl)
        ret nc
        jp spawn

isover: ld hl,over
        inc (hl)
        ld a,(hl)
        cp 20
        jr nz,io1
        ld hl,M_OVER
        ld c,9
        jp say
io1:    cp 66
        jr nz,io2
        call better
        ret nc
        ld hl,M_RECORD
        ld c,7
        jp say
io2:    cp 180
        jp z,menu
        cp 60
        ret c
        ld a,(held)             ; a key ends it sooner, but not one from the fight
        and 70h
        ret z
        jp menu

item:   ld a,(ticks)            ; it waits ten seconds
        rra
        jr c,it1
        dec (ix+F_AT)
        jr z,it2
it1:    ld a,(ix+F_XH)
        or a
        ret nz
        ld a,(ix+F_X)           ; the hero walks over it
        sub HX-11
        cp 23
        ret nc
        ld a,(FIGHT+F_Z)
        cp 10
        ret nc
        ld a,(FIGHT+F_ACT)
        cp A_FALL
        ret nc
        ld a,FX_BONUS
        call effect
        ld a,(ix+F_POSE)
        sub ITEMS+4
        jr z,it4
        jr nc,it5
        ld hl,FIGHT+F_HP        ; health
        ld a,(hl)
        add a,24
        cp HEROHP
        jr c,it3
        ld a,HEROHP
it3:    ld (hl),a
it2:    ld (ix+F_ON),0
        ret
it4:    ld a,FULL               ; ammunition
        ld (ammo),a
        jr it2
it5:    ld de,0500h             ; points
        call addsc
        jr it2

; The next wave: more of them, stronger, and with shorter breaks.
newwave: ld hl,waved
        ld a,(hl)
        ld e,0                  ; a hundred points for the number of the last one
        ld d,a
        add a,1
        daa
        ld (hl),a
        push de
        call addsc
        pop de
        ld hl,wave
        ld a,(hl)
        cp 16                   ; from here on it gets no worse
        adc a,0
        ld (hl),a
        ld b,a
        add a,2
        ld (tosend),a
        ld a,b
        add a,a
        ld c,a
        add a,16
        cp 40
        jr c,nw1
        ld a,40
nw1:    ld (foehp),a
        ld a,WVWAIT
        sub c
        ld (wvwait+1),a
        ld a,WVCALM
        sub c
        ld (wvcalm+1),a
        ld a,c
        add a,a
        neg
        add a,100
        ld (gap),a
        ld a,b
        ld c,3
nw2:    sub 3
        jr c,nw3
        inc c
        jr nw2
nw3:    ld a,c
        ld (wvharm+1),a
        ld c,1
        ld a,b
        cp 2
        jr c,nw4
        inc c
        cp WAVE3
        jr c,nw4
        inc c
nw4:    ld a,c
        ld (crowd),a
        ld a,110
        ld (spawnt),a
        ld a,b
        cp 2
        jr c,nw5
        ld a,(ITEM)             ; from the second one on something lies ahead
        or a
        jr nz,nw5
        ld bc,HX+280
        call bonus
nw5:    ld a,(demo)
        or a
        jr z,nw7
        ld a,(waved)            ; the machine shows only a little of it
        cp 3
        jp z,menu
        ld hl,M_DEMO
        ld c,4
        jr say
nw7:    ld a,(waved)            ; WAVE and its number
        ld hl,M_WAVE+5
        ld b,6
        ld c,a
        rrca
        rrca
        rrca
        rrca
        and 15
        jr z,nw6
        ld (hl),a
        inc hl
        inc b
nw6:    ld a,c
        and 15
        ld (hl),a
        ld c,b
        ld hl,M_WAVE
; Show the text HL of C letters.
say:    ld (msgs),hl
        ld hl,msgt              ; an old one goes first
        ld a,(hl)
        ld (hl),0
        or a
        ld a,SKYLINE_
        push bc
        call nz,msgcol
        pop bc
        ld a,c
        add a,a
        ld (dm_w+1),a
        ld (mc_w+1),a
        sub 18
        neg
        add a,a
        ld (dm_1+1),a
        ld (dm_2+1),a
        ld a,15
        sub c
        add a,0C0h
        ld (dm_at+1),a
        ld (mc_at+1),a
        ld a,8
        ld (msgb),a
        ret

; One row of the message: nine glyphs, twice as wide. A = rows left, 8..1.
msgrow: dec a
        push af
        ld c,a
        ld a,7
        sub c
        ld c,a                  ; the row
        ld l,a                  ; its place: 18 bytes a row
        add a,a
        add a,a
        add a,a
        add a,l
        add a,a
        add a,MSGBUF mod 256
        ld e,a
        ld d,MSGBUF/256
        ld b,0
        ld hl,FONT
        add hl,bc
        ld (mr2+1),hl
        ld ix,(msgs)
        ld b,9
mr1:    ld l,(ix+0)
        inc ix
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        push de
mr2:    ld de,0
        add hl,de
        ld c,(hl)
        pop de
        ld a,c
        rrca
        rrca
        rrca
        rrca
        call mr3
        ld a,c
        call mr3
        djnz mr1
        pop af
        ret nz
        ld a,110                ; all rows: show it
        ld (msgt),a
        ret
msgcol:                         ; the colour of its place, two rows of cells
mc_at:  ld hl,58C6h
mc_w:   ld b,18
mc1:    ld (hl),a
        set 5,l
        ld (hl),a
        res 5,l
        inc l
        djnz mc1
        ret
mr3:    and 15
        add a,WIDE mod 256
        ld l,a
        ld a,0
        adc a,WIDE/256
        ld h,a
        ld a,(hl)
        ld (de),a
        inc de
        ret
WIDE:   db 0,3,0Ch,0Fh,30h,33h,3Ch,3Fh,0C0h,0C3h,0CCh,0CFh,0F0h,0F3h,0FCh,0FFh

; Send in the next enemy: what depends on the wave, and on chance.
spawn:  ld hl,spawnt
        dec (hl)
        ret nz
        ld a,(gap)
        ld (hl),a
        ld ix,FOES
        ld de,16
        ld b,NF-1
sp1:    ld a,(ix+F_ON)
        or a
        jr z,sp2
        add ix,de
        djnz sp1
        ret
sp2:    ld hl,tosend
        dec (hl)
        ld hl,alive
        inc (hl)
        ld a,(wave)
        dec a
        cp 7
        jr c,$+4
        ld a,7
        ld c,a
        call rnd
        and 7
        add a,c
        ld c,a
        ld b,0
        ld hl,KINDS
        add hl,bc
        ld c,(hl)               ; the kind; bit 3: from behind
        ld a,(foehp)
        ld b,a
        ld a,c
        and 7
        ld (ix+F_ON),a
        cp 2
        jr z,sp3
        srl b                   ; ninjas and drones are easier to beat, if one gets them
sp3:    ld (ix+F_HP),b
        xor a
        ld (ix+F_ACT),a
        ld (ix+F_Z),a
        ld (ix+F_POSE),a
        ld (ix+F_STEP),a
        ld (ix+F_AI),30
        ld (ix+F_Y),6
        ld a,(FIGHT+F_FACE)
        xor c
        and 8
        ld bc,0FFF0h            ; x: 16 pixels outside
        jr nz,sp4
        ld bc,0110h
sp4:    ld (ix+F_X),c
        ld (ix+F_XH),b
        ret
KINDS:  db 2,2,2+8,2,2,2+8,2,6, 3,2+8,6+8,3,2,3+8,6

; ======================================================================= panel
; One small job a picture: a line of one of the two bars, and a digit if one has changed.
hud:    ld a,(fx_busy)          ; all this can wait while an effect plays: it takes
        or a                    ; as long as filling the speaker's table
        ret nz
        ld a,(stopt)            ; or while there is much to draw; but when a hit stops
        or a                    ; everybody there is time enough
        jr nz,hu1
        ld a,(load)
        cp HUDMAX
        jr c,hu1
        ld hl,hudwait           ; but not for more than three frames in a row
        inc (hl)
        bit 2,(hl)
        ret z
hu1:    xor a
        ld (hudwait),a
        ld hl,digitn            ; the eight digits take turns
        ld a,(hl)
        inc a
        and 7
        ld (hl),a
        ld c,a
        ld b,0
        ld hl,WHERE
        add hl,bc
        add hl,bc
        ld e,(hl)               ; where its byte is, and which half of it
        inc hl
        ld a,(hl)
        ld l,e
        ld h,score/256
        bit 7,a
        jr z,$+4
        ld h,waved/256
        rra
        ld a,(hl)
        jr nc,hu2
        rrca
        rrca
        rrca
        rrca
hu2:    and 15
        ld hl,shown
        add hl,bc
        cp (hl)
        jr z,hu3
        ld (hl),a
        ld hl,PLACE
        add hl,bc
        ld e,(hl)
        ld d,50h
        jp glyph
hu3:    ld a,(digitn)           ; (counts only when it is the panel's turn: no line of a bar is left out)
        ld c,a
        and 3
        add a,51h
        ld h,a
        ld l,0C0h+9
        ld a,(FIGHT+F_HP)
        bit 2,c
        jr z,hb0
        ld l,0C0h+17
        ld a,(ammo)
hb0:    ld c,a
        ld a,c
        rrca
        rrca
        rrca
        and 0Fh
        ld e,a                  ; full cells
        ld a,7
        sub e
        ld d,a                  ; the others
        ld a,0FFh
        inc e
        jr hb2
hb1:    ld (hl),a
        inc l
hb2:    dec e
        jr nz,hb1
        ld a,c
        and 7
        ld b,a
        ld a,0
        jr z,hb4
hb3:    scf
        rra
        djnz hb3
hb4:    inc d
        jr hb6
hb5:    ld (hl),a
        inc l
        xor a
hb6:    dec d
        jr nz,hb5
        ret

WHERE:  db (score+2) mod 256,1, (score+2) mod 256,0, (score+1) mod 256,1, (score+1) mod 256,0, score mod 256,1, score mod 256,0
        db waved mod 256,81h, waved mod 256,80h
PLACE:  db 0C2h,0C3h,0C4h,0C5h,0C6h,0C7h, 0DAh,0DBh

; -------------------------------------------------------------------- autopilot
; Presses the hero's keys, E. It only sees what a player sees.
auto:   ld a,(ticks)            ; it looks in one frame and presses in the next
        rra
        jr c,auact
        ld iy,FOES              ; the nearest enemy that stands
        ld b,NF-1
        ld d,255
        ld hl,0
au1:    ld a,(iy+F_ON)
        or a
        jr z,au3
        ld a,(iy+F_XH)
        or a
        jr nz,au3
        ld a,(iy+F_ACT)
        cp A_FALL
        jr nc,au3
        ld a,(iy+F_X)
        sub HX
        jr nc,au2
        neg
au2:    cp d
        jr nc,au3
        ld d,a
        push iy
        pop hl
au3:    push de
        ld de,16
        add iy,de
        pop de
        djnz au1
        ld (aufoe),hl
        ld a,d
        ld (audist),a
        ld a,(held)             ; the same keys as before
        ld e,a
        ret
auact:  ld e,0
        ld ix,FIGHT
        ld a,(ix+F_ACT)
        cp A_FALL
        ret nc
        ld a,(audist)
        ld d,a
        ld iy,(aufoe)
        ld a,iyh
        or a
        jr nz,au4
        set K_RIGHT,e
        ret
au4:    ld a,(ix+F_ACT)
        cp A_AIR
        jp z,auair
        cp A_MOVE
        jp z,auchain
        ld a,(iy+F_X)
        cp HX
        ld c,1                  ; C = the key towards it
        jr nc,au7
        ld c,2
au7:    bit 2,(iy+F_ON)
        jr z,au8
        ld a,(ix+F_FACE)        ; a drone: turn to it, and shoot when it comes down
        rrca
        rrca
        rrca
        inc a
        cp c
        jr nz,auturn
        ld a,(iy+F_Z)
        cp 36
        jr c,aufire
        ld a,d
        cp 60
        ret c
        jr auturn
aufire: set K_SPEC,e
        ret
au8:    ld a,(iy+F_Y)           ; go to its depth
        sub (ix+F_Y)
        jr c,au5
        cp 3
        jr c,au6
        set K_DOWN,e
        jr au6
au5:    cp -2
        jr nc,au6
        set K_UP,e
au6:    ld a,d
        cp 34
        jr nc,auwalk
        ld a,(ix+F_FACE)        ; near: turn to it, then strike now and then
        rrca
        rrca
        rrca
        inc a
        cp c
        jr nz,auturn
        ld a,(iy+F_Y)
        sub (ix+F_Y)
        add a,5
        cp 11
        ret nc
        ld hl,awhile
        dec (hl)
        ret nz
        call rnd
        and 7
        add a,5
        ld (awhile),a
        call rnd
        and 7
        ld c,a
        ld b,0
        ld hl,AUTOKEY
        add hl,bc
        ld e,(hl)
        ret
auwalk: cp 64
        jr c,auturn
        call rnd                ; from afar: the gun, or a flying kick
        cp 40
        jr nc,auturn
        cp 10
        jr nc,aufire
        ld a,d
        cp 100
        jr nc,auturn
        set K_JUMP,e
auturn: ld a,e
        or c
        ld e,a
        ret
auair:  ld a,(ix+F_AT)
        cp 9
        ret c
        ld a,d
        cp 60
        ret nc
        set K_KICK,e
        ret
auchain:
        ld a,(ticks)
        and 6
        ret nz
        set K_PUNCH,e
        ret
aufoe:  dw 0
audist: db 0
AUTOKEY: db 16,16,32,40,24,16,32,40     ; punch, kick, sweep, uppercut

; What he shows in the menu: keys and how long, 255 starts the next line of the list.
R_      equ 1
L_      equ 2
U_      equ 4
D_      equ 8
PU_     equ 16
KI_     equ 32
JU_     equ 64
GU_     equ 128
moves:  db 255,R_,50,L_,50,0,8
        db 255,U_,16,0,8,D_,16,0,20
        db 255,R_,2,PU_,4,0,4,PU_,4,0,4,PU_,4,0,46
        db 255,KI_,4,0,44
        db 255,JU_,4,0,50
        db 255,GU_,44,0,24
        db 255,D_+PU_,4,0,46
        db 255,D_+KI_,4,0,46
        db 255,JU_,4,0,8,KI_,4,0,50
        db 255

record: db 0,50h,0             ; 5000, to begin with
wave:   db 0                    ; which wave: a number up to 16, and the same in decimal, without end
waved:  db 0
taught: db 0                    ; how often he has been told to use his fists
tosend: db 0                    ; so many of it are still to come
crowd:  db 0                    ; so many at a time
foehp:  db 0
gap:    db 0                    ; frames between two
spawnt: db 0
msgs:   dw 0
msgb:   db 0
digitn: db 0
hudwait: db 0
shown:  ds 8
awhile: db 5
armed:  db 0
patient: dw 0
dawn:   db 0                    ; pictures until the game's colours appear
unused: db 0                    ; (only so that both ways take the same time)
mv_at:  dw 0
mv_t:   db 0
mv_row: db 0
mv_k:   db 0
gl_f:   db 0                    ; the gleam on the title: how far it is, 0 = none
gl_t:   db 0                    ; and time until the next one
flow:   db 0                    ; the title's colours run
pal_n:  db 0                    ; the next palette
slot:   db 0                    ; which of the two pairs of colours is the new one
slots:  dw PAL0,PAL0            ; their palettes
bolt:   db 0                    ; lightning: frames left
clock:  db 0

        include "gamedata.asm"
g_end:
        end boot
