; GOTHAM STREET - running, shooting and fighting in one street, at 50 frames per second, on the
; ZX Spectrum 128K. The camera always follows the hero.
;
; The engine: everything that moves is redrawn in every television frame of 70908 T-states,
; straight on the visible screen, in step with the beam. The drawing code is made by build.py;
; while it runs, SP is a drawing pointer. The rules of the game, the menu and the panel are in
; game.asm, in bank 3, which is paged in whenever nothing is drawn.

        include "gen.asm"
STACK   equ 0BD00h
NEXTROW equ 0F920h              ; last line of a character row -> next row

        org 8000h
start:  di
        ld sp,STACK
        ld a,PAGE3
        out (0FDh),a
        jp G_BOOT

        if P3
        include "plus3.asm"
        else
; ==================================================================== phase A
; From the end of the wall until the beam comes back to the window.
frame:  ld sp,STACK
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
        ld sp,STACK
        call drawall            ; first of all: later the ULA slows down half of the memory
        call roads
road_ret:
        call games
        call setup
        call sky
        jp beam

; The near half of the pavement, where nobody stands, comes in two parts. They are drawn when
; the street has moved and there is time: both, or one, or in the very heaviest frames none; it
; catches up in the next ones.
roads:  ld a,(fx_left)          ; what this frame has to do: the speaker's table,
        or a
        jr z,$+4
        ld a,7
        ld hl,roofc             ; the roofs,
        add a,(hl)
        ld c,a
        call drawn              ; and all that has just been drawn
        add a,c
        jr nc,$+4
        ld a,255
        ld (load),a
        ld c,a
        ld hl,owed              ; have the enemies stood still for this frame's sake?
        ld a,(hl)               ; Then it is their turn now, and the pavement waits
        ld (hl),0
        add a,c
        ld c,a
        ld hl,roadw
        cp ROADMAX
        jr c,road1
        inc (hl)                ; but not for more than eight frames in a row
        ld a,(hl)
        cp 9
        ret c
road1:  ld (hl),0
        ld a,(ticks)            ; they take turns to be the first
        and 1
        ld b,a
        call roadpart
        ld a,c
        add a,11
        cp ROADMAX
        ret nc
        ld a,b
        xor 1
        ld b,a
        jp roadpart

; All that is not drawing. Bank 3 is in all the time.
games:  call music
        call beeper
        call G_HUD
        call logic              ; the keys, the hero and the camera
        ld a,(stopt)            ; a hit has stopped everybody
        or a
        jp nz,G_RULES
        ld hl,waits             ; the enemies: they may take their step a frame later if this one is
        ld a,(landed)           ; heavy, or if somebody has just been hit, but then they take two
        or a
        jr nz,late
        ld a,(load)
        cp HEAVIER
        jr c,thinks
        ld a,(hl)
        cp PATIENCE
        jr c,late
thinks: call catchup
        jp G_RULES
late:   inc (hl)
        ld a,OWED
        ld (owed),a
        ld a,(over)             ; (the end of the game takes its time by these)
        or a
        ret z
        jp G_RULES

; The enemies' step, and those they owe.
catchup: call logic2
        ld a,(stopt)
        ld hl,landed
        or (hl)
        ret nz
        ld hl,waits
        or (hl)
        ret z
        ld a,(load)             ; (in a full picture one is enough)
        cp CATCH
        ret nc
        dec (hl)
        jr catchup
        endif

; ==================================================================== phase B
setup:  ld hl,(px)              ; 0..767. The street: byte offset and one of four shifts
        ld a,(shake)            ; a heavy blow shakes it
        or a
        jr z,se1
        dec a
        ld (shake),a
        and 1
        add a,a
        add a,l
        ld l,a
se1:    ld a,l
        and 6
        ld c,a
        add a,NEARTAB mod 256
        ld e,a
        ld d,NEARTAB/256
        ld a,(de)
        ld (W_BANK),a
        inc e
        ld a,(de)
        ld (W_IX1+1),a
        ld (W_IY1+1),a
        ld (W_IX2+1),a
        ld (W_IY2+1),a
        ld e,l
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        ld a,l
        ld (W_IX1),a            ; a line is a ring of 96 bytes and 16 of them again,
        add a,112               ; and there are two in a page
        ld (W_IX2),a
        add a,16-112
        cp 96
        jr c,$+4
        sub 96
        ld (W_IY1),a
        add a,112
        ld (W_IY2),a
        ld a,l                  ; the roofs: strips of two columns, from column 0 or 1
        and 1
        xor 0A1h
        ld (roof_l),a
        res 0,l
        ld h,0
        ld a,c                  ; shift * 128
        rrca
        rrca
        ld b,a
        and 80h
        or l
        ld l,a
        ld a,b
        and 1
        add a,ROOFTAB/256
        ld h,a
        ld (roof_at),hl
        if P3
        rra                     ; what they will take, in units of 16 T
        ld a,l
        rra
        ld l,a
        ld h,0
        ld de,ROOF3
        add hl,de
        ld a,PAGE3
        out (0FDh),a
        ld a,(hl)
        ld (roofc),a
        endif
        ld hl,(fpx)             ; the skyline, at half the speed: eight shifts, 256 pixels round
        ld a,l
        and 14
        add a,a
        srl h
        rr l
        srl l
        srl l
        srl l
        ld c,l                  ; C = first byte of the left half, B = of the right one:
        ld b,a                  ; a line is a ring of 32 bytes and 16 of them again
        ld a,c
        add a,16
        and 31
        ld l,b
        ld b,a
        ld a,l
        add a,FARTAB mod 256
        ld l,a
        ld h,FARTAB/256
        ld a,(hl)
        ld ixh,a
        ld iyh,a
        inc l
        ld a,(hl)
        add a,c
        ld ixl,a
        ld a,(hl)
        add a,b
        ld iyl,a
        inc l
        ld a,(hl)
        ld (W_IX0+1),a
        ld (W_IY0+1),a
        inc l
        ld a,(hl)
        add a,c
        ld (W_IX0),a
        ld a,(hl)
        add a,b
        ld (W_IY0),a
        ret

        if P3
        else
; Catch the beam. The ULA's floating bus shows what it is reading. First wait for the
; colour of row 4. In row 4 every byte has an even number of
; ones, pictures and colours alike, and so has the empty bus; in the first line of the
; window every byte has an odd number. The slowed read keeps the second loop in step with
; the display, so it always looks when there is something to see.
beam:   ld de,-235              ; the beam must come within so many turns: 17600 T
beam2:  ld a,PAGE0
        out (0FDh),a
        xor a
        out (0FEh),a
        ld hl,409Eh             ; a fighter at the left edge leaves something in the margin
        rept 4                  ; of row 4, unseen, but it would count
        ld (hl),a
        inc l
        ld (hl),a
        inc h
        ld (hl),a
        dec l
        ld (hl),a
        inc h
        endm
        ld bc,00FFh
        ex de,hl
        ld de,1
poll1:  in a,(c)                ; two looks in 75 T: so they find the row wherever they begin
        cp ROW3
        jr z,poll3
        in a,(c)
        cp ROW3
        jr z,poll3
        add hl,de
        jr nc,poll1
; Nobody who is in time waits as long as this: the picture has been missed, and the last one is
; shown once more. There is nothing to do now for more than half of a frame, so everybody takes
; the step that is missing, and the music plays on. So a scene that is too heavy for 50 pictures
; a second gets fewer of them, but no slow motion.
        call music
        xor a
        ld (load),a
        call logic
        call catchup
        call G_RULES
        call setup
        call skacc
        ld d,0                  ; (but only one step)
        jp beam2
poll3:  ld a,i                  ; and again 48 T later, or it was a piece of a picture (nowhere in
        nop                     ; the sky are two such bytes 12 columns apart; 10 columns would not do)
        nop
        in a,(c)
        cp ROW3
        jr nz,poll1
        ex (sp),hl              ; 58 T, for the next look
        ex (sp),hl
        ld de,5B00h
        ld hl,0
        ld sp,wallp
poll2:  in a,(c)
        ld a,(de)
        ret po                  ; to the wall, with the pavement's colour changes woven in
        jp poll2
wallp:  dw WALL
wall_ret:
        ld sp,STACK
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
        jp frame

        endif

; ======================================================================== sky
; The sky is a ring of 256 pixels on the screen itself, rolled one pixel for ten of
; the street, in whatever time this frame has left: the engine keeps an account of what
; it has drawn, in units of 128 T. A roll is 34 pieces of work: the moon's
; colours, 32 lines, and the haze.
SKYCOST equ 7

skacc:  ld a,(dx)
        ld hl,sk_acc
        add a,(hl)
        cp 72                   ; it may lag behind, but not for ever
        ret p
        cp -72
        ret m
        ld (hl),a
        ret
        if P3
        else
sky:    call skacc
        ld a,(roof_at)          ; the roofs' share: of this frame, not of the next one
        and 7Eh
        rrca
        add a,ROOFCOST mod 256
        ld l,a
        ld h,ROOFCOST/256
        ld c,(hl)
        ld hl,roofc
        ld a,(hl)
        ld (hl),c
        ld b,a
        call drawn              ; a frame as heavy as this has no time even to ask
        cp SKYSKIP
        ret nc
        ld c,a
        call skwant
        ret z
        ld a,c
        add a,b
        ret c
        ld b,a
        ld a,SKYFREE
        sub b
        ld h,0                  ; H = pieces of work the account allows
        jr c,sk3
        inc h
        sub SKYCOST
        jr nc,$-3
        dec h
sk3:    ld a,b
        cp SKYBUSY              ; far too much drawn for that: the bus need not be asked
        ld a,h
        jr nc,sk8
sklook: ld (skh),a
        ld bc,00FFh             ; Look at the bus: if the ULA is not reading at all, the
        ld a,c                  ; picture has not begun, and there is surely time for some
        rept 3                  ; pieces. The turns of 20, 23 and 20 T are chosen so that ten
        in e,(c)                ; looks meet a colour byte wherever in a line they begin (the
        and e                   ; pixels alone will not do: the moon is solid)
        nop
        in e,(c)
        and e
        and 255
        in e,(c)
        and e
        nop
        endm
        in e,(c)
        and e
        inc a
        ld a,(skh)
        jr nz,sk8
        ld c,3                  ; do three and look again; from the first look that finds
        call skrun              ; the picture there is still time for SKYIDLE
        call skwant
        ret z
        ld a,SKYIDLE
        jr sklook
sk8:    or a
        ret z
        ld c,a                  ; (C counts, B is for the loops below)
        jr skrun
        endif

skwant: ld a,(sk_todo)          ; Z: nothing to do at all
        or a
        ret nz
        ld a,(sk_acc)
        add a,SKYRATE-1
        cp SKYRATE*2-1
        sbc a,a
        inc a
        ret

skrun:
sk4:    ld a,(sk_todo)
        cp 2                    ; the first and the last piece count twice
        jp nc,sklines
        dec c
        ret z
        or a
        jr nz,sk5
        push bc
        call skstart
        pop bc
        ret z                   ; nothing to do: far enough
        jr sk6
sk5:    push bc
        call skhaze
        pop bc
sk6:    dec c
        jr nz,sk4
        ret

skstart:
        ld hl,sk_acc
        ld a,(hl)
        cp SKYRATE
        jp m,ss1
        sub SKYRATE                   ; the camera went right: the sky goes left
        ld (hl),a
        ld e,-1
        jr ss2
ss1:    cp 1-SKYRATE
        jp m,ss3
        if P3
        ld de,36                ; (only after the last line of a step: to find this out)
        call addu
        endif
        xor a
        ret
ss3:    add a,SKYRATE
        ld (hl),a
        ld e,1
ss2:
        if P3
        push de
        ld de,SKYT0
        call addu
        pop de
        endif
        ld a,e
        ld (sk_dir),a
        ld a,33
        ld (sk_todo),a
        ld hl,sk_moon           ; yellow cells under the box of the old and the new place
        ld a,(hl)
        ld c,a
        add a,e
        ld (hl),a
        inc e
        jr z,ss4                ; the smaller one: new after a step to the left
        ld a,c
ss4:    ld c,a
        rrca
        rrca
        rrca
        dec a
        and 1Fh
        ld l,a
        ld h,58h
        ld a,c
        and 7
        cp 7                    ; 34 pixels: five cells, or six
        ld b,5
        jr nz,ss5
        inc b
ss5:    ld c,1
        call skcell
        ld c,46h
ss6:    call skcell
        djnz ss6
        ld c,1
        call skcell
        or 1
        ret
skcell: ld a,l                  ; four rows of a cell; the hidden columns stay black
        dec a
        cp 29
        jr nc,sc1
        ld (hl),c
        set 5,l
        ld (hl),c
        set 6,l
        ld (hl),c
        res 5,l
        ld (hl),c
        res 6,l
sc1:    ld a,l
        inc a
        and 1Fh
        ld l,a
        ret

sklines:                        ; as many lines as there is time for: A = todo, 33..2
        dec a
        ld e,a                  ; lines to do
        cp c
        jr c,sl1
        ld a,c
sl1:    ld d,a                  ; lines to do now
        if P3
        push af
        push bc
        push de
        ld b,d
        ld hl,SKYT2
        ld de,SKYT1
sl0:    add hl,de               ; 24 T a turn
        djnz sl0
        ex de,hl
        call addu
        pop de
        pop bc
        pop af
        endif
        ld a,c
        sub d
        ld c,a
        push bc
        ld a,e
        sub d
        inc a
        ld (sk_todo),a
        ld a,32
        sub e
        ld c,a
        and 7
        or 40h
        ld h,a
        ld a,c
        and 18h
        add a,a
        add a,a
        ld l,a
        ld b,a                  ; column 0
        ld a,(sk_dir)
        inc a
        jr nz,skright
sl2:    ld c,(hl)
        ld a,l
        or 1Fh
        ld l,a
        rl c
        rept 32
        rl (hl)
        dec l
        endm
        ld l,b
        inc h
        dec d
        jp z,sl9
        bit 3,h
        jr z,sl2
        ld h,40h
        ld a,b
        add a,32
        ld b,a
        ld l,a
        jr sl2
skright:
sl3:    ld a,l
        or 1Fh
        ld l,a
        ld c,(hl)
        ld l,b
        rr c
        rept 32
        rr (hl)
        inc l
        endm
        ld l,b
        inc h
        dec d
        jr z,sl9
        bit 3,h
        jr z,sl3
        ld h,40h
        ld a,b
        add a,32
        ld b,a
        ld l,a
        jr sl3
sl9:    pop bc
        ld a,c
        or a
        ret z
        jp sk4

skhaze:
        if P3
        ld de,SKYT3
        call addu
        endif
        xor a
        ld (sk_todo),a
        ld hl,skhz              ; every second line of row 4; the others look the same
        ld de,4081h             ; wherever they are
hz1:    ld a,(sk_dir)
        inc a
        ld a,(hl)
        jr z,$+4
        rrca
        rrca
        rlca
        ld (hl),a
        inc hl
        ex de,hl
        ld b,6
hz2:    rept 5
        ld (hl),a
        inc l
        endm
        djnz hz2
        ld l,81h
        inc h
        inc h
        ex de,hl
        bit 3,d
        jr z,hz1
        ret

sk_acc: db 0
sk_dir: db 0
sk_todo: db 0
sk_moon: db MOON
used:   dw 0                    ; all that has been drawn in this frame, in units of 16 T
roofc:  db 0
skh:    db 0

; ====================================================================== sound
; The tune is compiled to frames of AY registers (tune.py): copy 11 bytes a frame.
; A row lasts six frames. The addresses for the next row are fetched one channel a
; frame, so that no frame has much more to do than another.
AY      macro                   ; register A = (HL+)
        ld b,d
        out (c),a
        ld b,e
        outi
        endm

tick:   ei                      ; the menu's interrupt
        ret

music:  ld a,PAGE3
        out (0FDh),a
        ld bc,0FFFDh
        ld de,0FFC0h            ; OUTI counts B down first: C0 is port BFFD
        ld hl,(mu_a)            ; channel A: period, noise, mixer, volume
        xor a
        AY
        inc a
        AY
        ld a,6
        AY
        inc a
        AY
        inc a
        AY
        ld (mu_a),hl
        ld hl,(mu_b)            ; B and C: period, volume
        ld a,2
        AY
        inc a
        AY
        ld a,9
        AY
        ld (mu_b),hl
        ld hl,(mu_c)
        ld a,4
        AY
        inc a
        AY
        ld a,10
        AY
        ld (mu_c),hl

        ld hl,mu_tick
        dec (hl)
        ld a,(hl)
        jr z,mu_row
        cp 4
        jr nc,mu_bar
        ld ix,mu_ch-6           ; 3, 2, 1: the next row of a channel
        ld e,a
        add a,a
        add a,e
        add a,a
        ld e,a
        ld d,0
        add ix,de
        ld l,(ix+0)
        ld h,(ix+1)
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (ix+0),l
        ld (ix+1),h
        ld (ix+2),e
        ld (ix+3),d
        ret
mu_row: ld (hl),6
        ld hl,(mu_ch+2)
        ld (mu_a),hl
        ld hl,(mu_ch+8)
        ld (mu_b),hl
        ld hl,(mu_ch+14)
        ld (mu_c),hl
        ret
mu_bar: ret nz                  ; 4: after 16 rows the next bar
        ld hl,mu_rows
        dec (hl)
        ret nz
        ld (hl),16
        ld hl,(mu_pos)
        ld e,(hl)
        inc hl
        ld a,(hl)
        inc hl
        or a
        jr nz,mb1
        ld hl,TUNE              ; from the start again
        ld e,(hl)
        inc hl
        ld a,(hl)
        inc hl
mb1:    ld d,a
        ld (mu_ch+0),de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (mu_ch+6),de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (mu_ch+12),de
        ld (mu_pos),hl
        ret

; Beeper effects. The speaker is driven by the wall's code, from a table of 80
; bytes. A frame of an effect is a row of 40 PUSHes that fill it.
beeper: ld hl,fx_left
        ld a,(hl)
        ld (fx_busy),a
        or a
        ret z
        dec (hl)
        ld hl,FXQUIET           ; after the last frame: silence
        jr z,be1
        ld hl,(fx_at)
        ld de,FXSIZE
        ex de,hl
        add hl,de
        ld (fx_at),hl
        ex de,hl
be1:    ld (be3+1),hl
        ld a,PAGE3
        out (0FDh),a
        ld (be4+1),sp
        ld sp,fx_off
        pop hl
        pop de
        pop bc
        pop af
        ld sp,FXTAB+FXPTS
be3:    jp 0
be_ret:
be4:    ld sp,0
        ret

; Start effect A, unless a more important one is running. Keeps BC, DE.
effect: push hl
        ld hl,fx_left
        inc (hl)
        dec (hl)
        inc hl
        jr z,ef1
        cp (hl)
        jr c,ef2
ef1:    ld (hl),a
        push de
        ld e,a
        add a,a
        add a,e
        ld e,a
        ld d,0
        ld hl,FXLIST
        add hl,de
        ld a,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (fx_at),de
        ld (fx_left),a          ; (last: on the +3 it can be needed at any moment)
        pop de
ef2:    pop hl
        ret

roof_at: dw ROOFTAB
roof_l: db 0A1h,40h
fx_busy: db 0
fx_left: db 0
fx_id:  db 0
fx_at:  dw 0
fx_off: dw 0,1010h,0010h,1000h
mu_tick: db 1
mu_rows: db 1
mu_pos: dw TUNE
mu_a:   dw MUTE
mu_b:   dw MUTE
mu_c:   dw MUTE
mu_ch:  dw 0,MUTE,0, 0,MUTE,0, 0,MUTE,0

; ==================================================================== fighters
; The hero and up to three enemies, 16 bytes each, and three things that fly: two bullets and
; a ball of plasma. All in one page. A thing that flies is a fighter of a very simple mind.
F_ON    equ 0                   ; 0 nobody, 1 the hero, 2 ruffian, 3 ninja, 6 drone; bit 1: enemy
F_ACT   equ 1                   ; what it is doing, see below
F_SC    equ 2                   ; script: the next step; bullets: number of their blow
F_ST    equ 4                   ; frames left in this step
F_X     equ 5                   ; middle of the body, screen pixels, even
F_Y     equ 6                   ; depth: 0 at the wall, 14 at the kerb, even
F_Z     equ 7                   ; height over the ground, even
F_FACE  equ 8                   ; 0 right, 8 left
F_POSE  equ 9
F_HP    equ 10
F_VX    equ 11                  ; pixels a frame, while in the air or for the next F_AT frames
F_AT    equ 12                  ; in the air: frames since take-off
F_AI    equ 13                  ; enemy: frames until it dares to attack; drone: its age
F_FLAG  equ 14                  ; hero: another punch is wanted; in the air: has struck
F_XH    equ 14                  ; enemy: high byte of x, 0 = on the screen
F_STEP  equ 15                  ; enemy: steps of two pixels it has walked; hero: went up or down

A_IDLE  equ 0
A_MOVE  equ 1                   ; a script: punches and kicks
A_HIT   equ 2                   ; a script: hurt
A_AIR   equ 3
A_FALL  equ 4                   ; from here on nobody can hit it
A_LIE   equ 5
A_UP    equ 6
A_DEAD  equ 7
A_PUFF  equ 8                   ; gone in a cloud of smoke

FIGHT   equ 0BC00h
ITEM    equ 0BC80h              ; something to pick up; its picture is F_POSE, its age F_AT
FOES    equ FIGHT+10h
SHOTS   equ FIGHT+NF*16
PLASMA  equ SHOTS+20h
order   equ SHOTS+30h
DEEP    equ 14
JUMPN   equ 26
FALLN   equ 18

; ---------------------------------------------------------------------- drawing
drawall:
        if P3
        else
        ld hl,0
        ld (used),hl
        endif
        ld iy,cross3
        ld ix,ITEM
        ld a,(ix+F_ON)
        or a
        call nz,dritem
        ld hl,order             ; the farthest first: one pass of sorting a frame
        ld b,NF-1
so1:    ld e,(hl)               ; addresses of the F_Y
        inc l
        ld c,(hl)
        ld d,h
        ld a,(de)
        ld (so3+1),hl
        ld l,c
        cp (hl)
so3:    ld hl,0
        jr c,so2
        jr z,so2
        ld (hl),e
        dec l
        ld (hl),c
        inc l
so2:    djnz so1
        ld hl,order
        ld b,NF
da1:    ld a,(hl)
        push bc
        push hl
        and 0F0h
        ld ixl,a
        ld ixh,FIGHT/256
        ld a,(ix+F_ON)
        or a
        if P3
        jr nz,da2
        ld de,EMPTY
        call addu
        jr da3
da2:    call drawf
da3:
        else
        call nz,drawf
        endif
        pop hl
        pop bc
        inc l
        djnz da1
        ld ix,SHOTS             ; what flies is small, and before everything else
        call drbolt
        ld ixl,(SHOTS+10h) mod 256
        call drbolt
        ld a,(PLASMA+F_ON)
        or a
        call nz,drplas
        ld a,(msgt)
        cp 2
        call nc,drmsg
        ld a,(spark)            ; the flash of a hit
        or a
        if P3
        jr nz,da4
        ld de,NOSPARK
        jp addu
da4:
        else
        ret z
        endif
        if P3
        else
        ld a,(roofc)            ; it can wait for the next picture, when all pieces are at
        ld c,a                  ; their heights: a blow stops everybody for a moment
        call drawn
        add a,c
        cp HEAVY
        ret nc
        endif
        ld hl,spark
        dec (hl)
        inc hl
        ld a,(hl)
        ld (fcol+1),a
        inc hl
        ld a,(hl)
        ld (ftop+1),a
        inc hl
        xor a
        ld (fmin+1),a
        ld a,(hl)
        ld b,L_SPARK
        jp piece

drawmenu: call drawall          ; (for the menu, which lives in bank 3)
        ld a,PAGE3
        out (0FDh),a
        ret

drawn:  ld hl,(used)            ; A = all that has been drawn, in units of 128 T
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,h
        ret nc
        ld a,255
        ret

; Something to pick up. It hops a little, and blinks before it goes away.
dritem: ld a,(ix+F_XH)
        or a
        if P3
        jp nz,pclipi
        else
        ret nz
        endif
        ld a,(ticks)
        ld c,a
        ld a,(ix+F_AT)
        cp 40
        jr nc,di1
        bit 2,c
        if P3
        jp z,pclipj
        else
        ret z
        endif
di1:    ld a,c
        rrca
        and 0Eh
        cp 8
        jr c,di2
        xor 0Eh
di2:    neg
        add a,65
        ld (ftop+1),a
        ld a,(ix+F_X)
        ld c,a
        rrca
        rrca
        rrca
        and 31
        sub 2
        ld (fcol+1),a
        ld a,2
        ld (fmin+1),a
        ld a,c
        rrca
        and 3
        add a,(ix+F_POSE)       ; ITEMS + 4 * kind
        ld b,L_ITEM
        jp piece

; The message: 18 columns by 8 rows of double height, in the skyline.
MSGW    equ 18
drmsg:
        if P3
        ld hl,(dm_w+1)          ; by its width
        add hl,hl
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,de
        ld de,MSGCOST
        add hl,de
        ex de,hl
        ld hl,(used)
        bit 7,h
        jr nz,dmb
        call align
dmi:    add hl,de
        ld a,(dm_w+1)           ; what the memory adds: ten for each column
        add a,a
        ld e,a
        add a,a
        add a,a
        add a,e
        sub 6
        ld e,a
        ld d,0
        jr dms
dmb:    add hl,de
        bit 7,h
        jr nz,dm0
        or a
        sbc hl,de
        call cross
        jr dmi
dms:    add hl,de
dm0:    ld (used),hl
        else
        ld hl,(used)
        ld de,MSGCOST
        add hl,de
        ld (used),hl
        endif
        ld hl,MSGBUF
dm_at:  ld de,40C0h+6
        ld a,8
dm1:    ld b,h
        ld c,l
        push de
dm_1:   jr $+2                  ; (a shorter text begins further on)
        rept MSGW
        ldi
        endm
        pop de
        inc d
dm_w:   ld hl,MSGW              ; (LDI has counted BC down: BC + width is where the row began)
        add hl,bc
        push de
dm_2:   jr $+2
        rept MSGW
        ldi
        endm
        pop de
        inc d
        bit 3,d
        jr z,dm2
        ld d,40h
        set 5,e
dm2:    ld bc,(dm_1+1)          ; to the next row of the picture
        ld b,0
        srl c
        add hl,bc
        dec a
        jr nz,dm1
        ret

; Fighter IX of the kind A.
drawf:  ld c,a
        ld a,(ix+F_Y)
        sub (ix+F_Z)
        add a,65
        ld (ftop+1),a
        dec c
        jr nz,df1
        ld (ix+F_X),HX          ; the hero is always at the same place
hxcol:  ld a,HX/8-2
        ld (fcol+1),a
        xor a
        ld (fmin+1),a
        ld a,(ix+F_FACE)
        rrca
        rrca
        ld c,a                  ; 0 or 2
        ld a,(ix+F_POSE)
        add a,a
        add a,a
        add a,c
        add a,HEROFR mod 256
        ld l,a
        ld h,HEROFR/256
        ld a,(hl)
        inc l
        push hl
        ld b,L_HLOW
        call piece
        pop hl
        ld a,(FIGHT+F_ACT)      ; while he shoots, whatever his legs do, he holds the gun
        or a
        jr z,df6
        cp A_AIR
        if P3
        jr nz,df8
        else
        jr nz,df7
        endif
df6:    ld a,(aim)
        or a
        jr z,df7
        ld a,(FIGHT+F_FACE)     ; (PIECE has used IX)
        rrca
        rrca
        rrca
        add a,AIM
        ld b,L_AIM
        jp piece
df7:    ld a,(hl)
        ld b,L_HUP
        jp piece
        if P3
df8:    ld a,(hl)
        ld b,L_HUP-2
        jp piece
        endif

df1:    ld a,(ix+F_XH)          ; outside
        or a
        if P3
        jp nz,pclip
        else
        ret nz
        endif
        ld a,(ix+F_X)
        ld b,a
        rrca
        rrca
        rrca
        and 31
        sub 2                   ; the pictures begin four columns left of the middle,
        ld (fcol+1),a           ; and columns count from -2
        ld a,(ix+F_Y)           ; The pen may leave the screen on the left, but not where it
        cp 9                    ; draws in the first row of a screen third: the feet of
        ccf                     ; those in front, and everything that flies
        sbc a,a
        and 2
        ld (fmin+1),a
        ld a,(ix+F_ACT)
        cp A_PUFF
        jr z,dfpuff
        bit 2,c                 ; (C is the kind less one)
        jr nz,dfdrone
        cp A_DEAD
        jr nz,df2
        ld a,(ticks)            ; the beaten ones blink and are gone
        and 2
        if P3
        jp z,pclip2
        else
        ret z
        endif
df2:    ld de,THUGFR
        dec c
        jr z,df3
        ld de,NINJAFR
df3:    ld a,b
        and 6
        add a,(ix+F_FACE)
        ld c,a
        ld b,0
        ld l,(ix+F_POSE)
        ld h,b
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,bc
        add hl,de
        ld a,(hl)
        inc hl
        push hl
        ld b,L_LOW
        call piece
        pop hl
        ld a,(hl)
        ld b,L_UP
        jp piece
dfdrone: ld a,2
        ld (fmin+1),a
        ld a,b
        rrca
        and 3
        ld b,a
        ld a,(ticks)            ; its rotor turns
        rlca
        and 4
        add a,b
        add a,DRONE
        ld b,L_DRONE
        jp piece
dfpuff: ld a,2
        ld (fmin+1),a
        ld a,b
        rrca
        rrca
        and 1
        ld b,a
        ld a,(ix+F_AT)
        rrca
        and 6
        add a,b
        add a,BLAST
        ld b,L_PUFF
        jp piece

; A bullet: a bright line, two bytes wide, with a dark edge.
drbolt: ld a,(ix+F_ON)
        or a
        ret z
        if P3
        ld de,BOLTCOST
        call addi
        else
        ld hl,(used)
        ld de,BOLTCOST
        add hl,de
        ld (used),hl
        endif
        ld a,(ix+F_X)
        rrca
        rrca
        rrca
        and 31
        inc a
        ld e,a
        ld d,0
        ld a,(ix+F_Y)
        sub (ix+F_Z)
        add a,83
        ld l,a
        and 7
        cp 5
        jr c,db1
        ld a,l                  ; inside one row of characters
        and 0F8h
        or 4
        ld l,a
db1:    ld h,LINELO/256
        ld c,(hl)
        inc h
        ld h,(hl)
        ld l,c
        add hl,de
        xor a
        ld (hl),a
        inc l
        ld (hl),a
        inc h
        dec a
        ld (hl),a
        dec l
        ld (hl),a
        inc h
        ld (hl),a
        inc l
        ld (hl),a
        inc h
        inc a
        ld (hl),a
        dec l
        ld (hl),a
        ret

; The ball of plasma: two bytes by eight lines, too small to be worth patching code.
drplas:
        if P3
        ld de,PLASCOST
        call addi
        else
        ld hl,(used)
        ld de,PLASCOST
        add hl,de
        ld (used),hl
        endif
        ld (dsp+1),sp
        ld a,(PLASMA+F_X)
        ld c,a
        rrca
        rrca
        rrca
        and 31
        inc a
        ld e,a
        ld d,0
        ld a,c
        and 6                   ; shift * 32
        rrca
        rrca
        rrca
        rrca
        add a,PLAS mod 256
        ld (plsp+1),a
        ld a,(PLASMA+F_Z)
        ld c,a
        ld a,(PLASMA+F_Y)
        sub c
        add a,84
        ld l,a
        ld h,LINELO/256
        ld c,(hl)
        inc h
        ld b,(hl)
        ld h,b
        ld l,c
        add hl,de
        and 7
        ld e,a
        if P3
        jr nz,$+6
        ld b,5                  ; no step to a new row: as long as with one
        djnz $
        endif
        ld a,8
        sub e
        ld ixl,a                ; lines before the next character row
        ld ixh,e                ; and after it
plsp:   ld sp,PLAS
pl2:    pop bc                  ; mask
        pop de
        ld a,(hl)
        and c
        or e
        ld (hl),a
        inc hl
        ld a,(hl)
        and b
        or d
        ld (hl),a
        dec hl
        inc h
        dec ixl
        jr nz,pl2
        ld a,ixh
        or a
        jr z,dsp
        ld ixl,a
        ld ixh,0
        ld a,l
        add a,20h
        ld l,a
        jr c,pl2
        ld a,h
        sub 8
        ld h,a
        jr pl2
dsp:    ld sp,0
        ret

; Draw piece A of compiled code at (fcol), (ftop). In front of its code each piece has
;    0 its last column   1 width   2 its time, in units of 16 T   3 first line
;    4 height in force   5 where to go on after a screen third (1 if it crosses none)
;    7 marks: the addresses of the up to four steps to a new character row, for y mod 8 = 7,
;      5, 3, 1 (or 6, 4, 2, 0: all heights are even), each in the page after the last. They
;      fill the gaps that the pictures of the street and the skyline leave at the ends of pages
;    9 lines-1   10 bank of the marks
        if P3                   ; (it is in plus3.asm)
        else
piece:  ld l,a
        ld h,PTAB/256
        ld e,(hl)
        inc h
        ld d,(hl)
        inc h
        ld a,(hl)
        out (0FDh),a
        ex af,af'               ; (repatch needs it again)
        ex de,hl
fcol:   ld a,0
        add a,(hl)
        ld e,a
        cp 34
        ret nc                  ; it would reach over the right edge
        inc hl
        inc a
        sub (hl)
        ret c                   ; or the left
fmin:   cp 0                    ; (see drawf)
        ret c
        inc hl
        ld a,(used)
        add a,(hl)
        ld (used),a
        jr nc,pi1
        ld a,(used+1)
        inc a
        ld (used+1),a
pi1:    inc hl
ftop:   ld a,0
        add a,(hl)
        ld d,a
        inc hl
        cp (hl)                 ; same height as last time?
        jp nz,repatch
patched:
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        ld (x3ret+1),bc
        ld bc,5
        add hl,bc
        ld (pcode+1),hl
        ld l,d
        ld h,LINELO/256         ; tables of line addresses, two columns to the left
        ld a,(hl)
        inc h
        ld h,(hl)
        ld l,a
        ld d,b
        add hl,de               ; first line, last byte
        ld (psp+1),sp
        ld sp,NEXTROW           ; (a constant for the pieces: there are no interrupts)
pcode:  jp 0
        endif
spr_ret:
psp:    ld sp,0
        ret

; A piece that is not aligned steps over a screen third: JP (IY) lands here.
cross3: ld a,l
        add a,20h
        ld l,a
        inc h
x3ret:  jp 0

; Move the steps in the compiled code to where the new height needs them:
; INC H <-> ADD HL,SP, and INC H / NOP <-> JP (IY) at a screen third. The code is
; the same length for every height. Unused marks point into the ROM, where the write
; goes nowhere. The marks are in another bank: all nine go into registers first.
repatch:                        ; HL at the height in force, D the new one
        ld a,(hl)
        if P3
        cp 8
        jp c,packed
        else
        or a
        jp z,packed
        endif
        ld (rps+1),sp
        ld (rpd+1),de
        ld b,h                  ; for the account
        ld c,l
        ld hl,(used)
        ld de,REPATCH
        add hl,de
        if P3
        bit 7,h
        jr nz,rpw
        ld de,REPWAIT
        add hl,de
rpw:
        endif
        ld (used),hl
        ld h,b
        ld l,c
        ld de,(rpd+1)
        ld b,d
        ld c,(hl)
        ld (hl),d
        inc hl
        ld (rp6+1),hl
        ld sp,hl
        pop hl                  ; the old step over a third
        dec hl
        ld (hl),0
        pop de                  ; the marks
        pop hl                  ; H = their bank, L = lines-1
        ld a,h
        out (0FDh),a
        ld a,c
        ld c,l
        cpl
        rra
        and 3
        add a,d
        ld h,a
        ld l,e
        ld sp,hl
        exx
        pop bc                  ; four steps to take back
        pop de
        pop hl
        exx
        pop ix
        ld a,b
        cpl
        ld b,a
        rra
        and 3
        add a,d
        ld d,a
        ld l,e
        ld h,d
        ld sp,hl
        ld hl,0
        ld a,b
        and 63                  ; lines until the next third, less one
        cp c
        if P3
        jr nc,rp9
        else
        jr nc,rp5               ; not inside the piece
        endif
rp8:    rra
        rra
        and 14
        add a,e
        ld l,a
        ld h,d
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
rp5:    ld (rp7+1),hl
        pop bc                  ; and four to make
        pop de
        pop hl
        pop iy
        ex af,af'
        out (0FDh),a            ; back to the code
        ld a,24h
        ld (ix+0),a
        exx
        ld (hl),a
        ld (de),a
        ld (bc),a
        exx
        ld a,39h
        ld (iy+0),a
        ld (hl),a
        ld (de),a
        ld (bc),a
        ld iy,cross3
rp7:    ld hl,0
        ld (hl),0FDh
        inc hl
        ld (hl),0E9h
        inc hl
rp6:    ld (0),hl
rpd:    ld de,0
rps:    ld sp,0
        ld hl,(rp6+1)
        dec hl
        jp patched
        if P3
rp9:    inc ix                  ; as long as the other way
        dec ix
        ld a,0
        ld a,0
        nop
        jp rp5
        endif

; ======================================================================= logic
K_RIGHT equ 0
K_LEFT  equ 1
K_UP    equ 2                   ; away from us
K_DOWN  equ 3
K_PUNCH equ 4
K_KICK  equ 5
K_JUMP  equ 6
K_SPEC  equ 7

; The keys: E. The menu asks, too.
        if P3
keys    equ G_KEYS                  ; (there it has moved to bank 3)
        else
keys:   ld bc,0DFFEh
        in a,(c)
        cpl
        and 3                   ; P right, O left
        ld e,a
        ld b,0FBh
        in a,(c)
        rra
        jr c,ln1
        set K_UP,e              ; Q
ln1:    ld b,0FDh
        in a,(c)
        rra
        jr c,ln2
        set K_DOWN,e            ; A
ln2:    ld b,7Fh
        in a,(c)
        cpl
        rra
        jr nc,ln3
        set K_PUNCH,e           ; SPACE
ln3:    bit 1,a
        jr z,ln6
        set K_KICK,e            ; M
ln6:    bit 2,a
        jr z,ln7
        set K_JUMP,e            ; N
ln7:    bit 3,a
        jr z,ln12
        set K_SPEC,e            ; B
ln12:   ld a,(kemp)
        or a
        ret z
        in a,(1Fh)              ; Kempston: right, left, down, up, fire
        ld d,a
        and 3
        or e
        ld e,a
        bit 2,d
        jr z,lk1
        set K_DOWN,e
lk1:    bit 3,d
        jr z,lk2
        set K_UP,e
lk2:    bit 4,d
        ret z
        set K_PUNCH,e
        ret
        endif

logic:  ld hl,ticks
        inc (hl)
        call keys
        ld a,(demo)             ; it plays by itself until somebody presses a key
        or a
        jr z,ln11
        ld a,e
        or a
        jp nz,G_MENU
        call G_AUTO
ln11:   ld hl,held
        ld a,(hl)
        ld (hl),e
        cpl
        and e
        ld d,a                  ; D = newly pressed

        xor a
        ld (landed),a
        ld (dx),a
        ld hl,stopt             ; a hit stops everybody for a few frames
        cp (hl)
        jr z,lo1
        dec (hl)
        ld hl,press             ; but no key is lost
        ld a,(hl)
        or d
        ld (hl),a
        ret
lo1:    ld hl,press
        ld a,(hl)
        ld (hl),0
        or d
        ld d,a
        ld hl,aim
        ld a,(hl)
        or a
        jr z,$+3
        dec (hl)
        inc hl                  ; gunt
        ld a,(hl)
        or a
        jr z,$+3
        dec (hl)
        ld hl,ammot             ; the gun recharges by itself, but slowly
        dec (hl)
        jr nz,lo2
        ld (hl),RECHARGE
        ld hl,ammo
        ld a,(hl)
        cp FULL
        jr nc,lo2
        inc (hl)
lo2:    ld ix,FIGHT
        call hero

; The street always follows the hero, to both sides: whatever moves him moves the camera.
camera: ld a,(dx)
        or a
        jr z,shots
        ld c,a
        rla
        sbc a,a
        ld b,a
        ld hl,(fpx)             ; the skyline: free running, half of it
        add hl,bc
        ld (fpx),hl
        ld hl,(px)
        add hl,bc
        ld a,h
        cp 3
        jr c,ca2                ; 768 pixels round
        ld de,-768
        rla
        jr nc,ca1
        ld de,768
ca1:    add hl,de
ca2:    ld (px),hl
        ld a,l
        rrca
        and 15
        ld (stepn),a
        ld a,c
        neg
        ld c,a
        ld ix,FOES              ; the others stay where they are in the street
        ld b,NF-1
ca3:    push bc
        ld a,(ix+F_ON)
        or a
        call nz,shiftx
        ld bc,16
        add ix,bc
        pop bc
        djnz ca3
        ld ix,ITEM
        ld a,(ix+F_ON)
        or a
        call nz,shiftx

; What flies. It hits like a fighter with a very short reach.
shots:  ld a,(waits)            ; (what flies can wait for a frame if this one is as heavy as can be)
        cp PATIENCE
        jr nc,$+8
        ld a,(load)
        cp HEAVIEST
        ret nc
        ld ix,SHOTS
        ld b,3
sh1:    ld a,(ix+F_ON)
        or a
        jr z,sh4
        push bc
        ld a,(ix+F_X)
        ld hl,dx
        sub (hl)
        add a,(ix+F_VX)
        ld (ix+F_X),a
        sub 14
        cp 220
        jr nc,sh3
        bit 1,(ix+F_ON)
        jr z,sh2
        ld a,(ix+F_Z)           ; plasma sinks to the height of the knees: jump!
        cp -18
        jr z,sh2
        dec (ix+F_Z)
sh2:    ld a,(ix+F_SC)
        call blow
        ld a,(ix+F_FLAG)
        or a
        jr z,sh5
        pop bc                  ; it has hit: the others fly on in the next frame
        ld (ix+F_ON),0
        ret
sh3:    ld (ix+F_ON),0
sh5:    pop bc
sh4:    ld de,16
        add ix,de
        djnz sh1
        ret

; Move fighter IX by C pixels. For the hero that means: the camera, and with it everything else.
shiftx: bit 1,(ix+F_ON)
        jr nz,sf1
        ld a,(dx)
        add a,c
        ld (dx),a
        ret
sf1:    ld a,c
        rla
        sbc a,a
        ld b,a
        ld a,(ix+F_X)
        add a,c
        ld (ix+F_X),a
        ld a,(ix+F_XH)
        adc a,b
        ld (ix+F_XH),a
        ret

; ------------------------------------------------------------------------- hero
hero:   ld a,(ix+F_ACT)
        or a
        jr z,he1
        cp A_AIR
        jp z,heair
        cp A_MOVE
        jp nz,act
        bit K_PUNCH,d           ; a punch asked for during a punch follows it
        jr z,he0
        ld (ix+F_FLAG),1
he0:    jp act

he1:    ld a,d
        and 70h
        jp z,hewalk
        bit K_JUMP,d
        jr nz,hejump
        ld (ix+F_FLAG),0
        bit K_KICK,d
        jr nz,he2
        ld hl,S_JAB
        bit K_DOWN,e
        jr z,he3
        ld hl,S_UPPER
        jr he3
he2:    ld hl,S_KICK
        bit K_DOWN,e
        jr z,he3
        ld hl,S_SWEEP
he3:    ld a,A_MOVE
        jp script

hejump: ld (ix+F_ACT),A_AIR
        ld (ix+F_AT),0
        ld (ix+F_FLAG),0
        ld (ix+F_POSE),P_JUMP
        ld a,e
        and 3
        ld c,0
        jr z,hj1
        ld c,4
        rra
        jr c,hj1
        ld c,-4
hj1:    ld (ix+F_VX),c
        ld a,FX_JUMP
        jp effect

heair:  ld a,(ix+F_AT)
        inc a
        cp JUMPN
        jr c,ha1
        ld (ix+F_Z),0
        ld (ix+F_ACT),A_IDLE
        ld (ix+F_POSE),0
        ret
ha1:    ld (ix+F_AT),a
        add a,JUMPTAB mod 256
        ld l,a
        ld h,JUMPTAB/256
        ld a,(hl)
        ld (ix+F_Z),a
        ld c,(ix+F_VX)
        call shiftx
        ld a,(ix+F_POSE)
        cp P_FLY
        jr z,ha2
        bit K_SPEC,e            ; the gun
        call nz,shoot
        ld a,d                  ; or a kick
        and 30h
        ret z
        ld (ix+F_POSE),P_FLY
        xor a
        ld (aim),a
        ld a,FX_SWING
        call effect
ha2:    ld a,(ix+F_FLAG)
        or a
        ret nz
        ld a,ST_FLY
        jp blow

hewalk: bit K_SPEC,e
        call nz,shoot
        ld a,e                  ; depth: two lines in every second frame
        and 12
        ld (ix+F_STEP),a
        jr z,hw3
        ld a,(ticks)
        rra
        jr c,hw3
        ld a,(ix+F_Y)
        bit K_UP,e
        jr z,hw1
        or a
        jr z,hw3
        dec a
        dec a
        jr hw2
hw1:    cp DEEP
        jr nc,hw3
        inc a
        inc a
hw2:    ld (ix+F_Y),a
hw3:    bit K_RIGHT,e
        jr nz,hwr
        bit K_LEFT,e
        jr nz,hwl
        ld a,(ix+F_STEP)        ; up or down: the pictures take turns
        or a
        jr z,hw5
        ld a,(ticks)
        jr hw4
; He walks on the spot and the street goes by. The legs are tied to the ground: which of
; the four pictures it is follows from the street's place.
hwr:    ld (ix+F_FACE),0
        ld c,2
        call shiftx
        ld a,(px)
        jr hw4
hwl:    ld (ix+F_FACE),8
        ld c,-2
        call shiftx
        ld a,(px)
        neg
hw4:    rrca
        rrca
        and 3
hw5:    ld (ix+F_POSE),a
        ret

; The hero fires, if a bullet is free and the gun has cooled down. Keeps D, E.
shoot:  ld a,(gunt)
        or a
        ret nz
        ld a,(ammo)
        cp SHOTCOST
        ret c
        ld hl,SHOTS
        ld a,(hl)
        or a
        jr z,so4
        ld l,(SHOTS+10h) mod 256
        ld a,(hl)
        or a
        ret nz
so4:    ld (hl),1
        inc l
        ld (hl),A_AIR
        inc l
        ld (hl),ST_SHOT
        inc l
        inc l
        inc l                   ; F_X
        ld a,(ix+F_FACE)
        ld bc,HX+24+1000h       ; where it begins, and its speed
        or a
        jr z,so5
        ld bc,HX-24+0F000h
so5:    ld (hl),c
        inc l
        ld c,(ix+F_Y)
        ld (hl),c
        inc l
        ld c,(ix+F_Z)
        ld (hl),c
        inc l
        ld (hl),a
        inc l
        inc l
        inc l                   ; F_VX
        ld (hl),b
        inc l
        inc l
        inc l                   ; F_FLAG
        ld (hl),0
        ld a,16                 ; so long he holds it up
        ld (aim),a
        ld a,GUNT
        ld (gunt),a
        ld a,(ammo)
        sub SHOTCOST
        ld (ammo),a
        ld a,FX_FIRE
        jp effect

; ------------------------------------------------------- what both sorts can do
; Start script HL as action A. A step: pose, frames, what happens (0 nothing, 1.. a blow,
; 80h.. the next punch of a chain, if wanted). It ends with 255.
script: ld (ix+F_ACT),a
        ld (ix+F_AT),0
        jr scn
act:    ld a,(ix+F_ACT)
        cp A_FALL
        jp z,fall
        cp A_PUFF
        jr z,puff
        ld a,(ix+F_AT)          ; a blow moves him: a few pixels, but smoothly
        or a
        jr z,ac1
        dec (ix+F_AT)
        ld c,(ix+F_VX)
        call shiftx
ac1:    dec (ix+F_ST)
        ret nz
        ld l,(ix+F_SC)
        ld h,(ix+F_SC+1)
scn:    ld a,(hl)
        cp 255
        jr z,scend
        ld (ix+F_POSE),a
        inc hl
        ld a,(hl)
        ld (ix+F_ST),a
        inc hl
        ld a,(hl)
        inc hl
        ld (ix+F_SC),l
        ld (ix+F_SC+1),h
        or a
        ret z
        jp p,strike
        ld c,a
        ld a,(ix+F_FLAG)        ; (only the hero has chains)
        or a
        ret z
        ld (ix+F_FLAG),0
        ld hl,S_CROSS
        bit 0,c
        jr z,scn
        ld hl,S_UPPER2          ; the last blow follows the enemy one step
        ld (ix+F_AT),4
        ld (ix+F_VX),2
        bit 3,(ix+F_FACE)
        jr z,scn
        ld (ix+F_VX),-2
        jr scn

puff:   inc (ix+F_AT)
        bit 4,(ix+F_AT)
        ret z
gone:   ld (ix+F_ON),0
        ret

scend:  ld a,(ix+F_ACT)
        cp A_LIE
        jr z,rise
        cp A_DEAD
        jr z,gone
        xor a
        ld (ix+F_ACT),a
        ld (ix+F_POSE),a
        ld (ix+F_STEP),a
        ret
rise:   ld a,(ix+F_HP)
        or a
        jr z,die
ri1:    ld hl,S_UP
        bit 1,(ix+F_ON)
        jr z,ri2
        ld hl,S_UPT
ri2:    ld a,A_UP
        jp script
die:    ld hl,S_DEAD
        ld a,A_DEAD
        bit 1,(ix+F_ON)
        jp nz,script
        ld a,(over)             ; the hero: he stays where he is, and the game is over
        or a
        jr nz,dea1
        inc a
        ld (over),a
dea1:   ld hl,S_LIE
        ld a,A_LIE
        jp script

fall:   bit 1,(ix+F_ON)         ; whoever changes his height is dear to draw: while the hero
        jr z,fa3                ; is in the air, the others fall in turns,
        ld a,(FIGHT+F_ACT)
        cp A_AIR
        jr nz,fa3
        call turn
        ret c
        inc (ix+F_AT)           ; two steps at a time
        ld c,(ix+F_VX)
        call shiftx
fa3:    ld a,(ix+F_AT)
        inc a
        cp FALLN
        jr nc,fa1
        ld (ix+F_AT),a
        add a,FALLTAB mod 256
        ld l,a
        ld h,FALLTAB/256
        ld a,(hl)
        ld (ix+F_Z),a
        ld c,(ix+F_VX)
        jp shiftx
fa1:    ld (ix+F_Z),0           ; down
        ld a,3
        ld (shake),a
        ld a,FX_THUD
        call effect
        ld hl,S_LIE
        bit 1,(ix+F_ON)
        jr z,fa2
        ld hl,S_LIET
fa2:    ld a,A_LIE
        jp script

; Blow A of fighter IX: whom does it hit? A blow is
;    0 reach   1 harm   2 kind: 0 light, 2 knocks down   3 sound
;    4 frames everything stops   5 height of the flash   6 its column
strike: bit 1,(ix+F_ON)
        jp nz,estrike
strike2: push af
        ld a,FX_SWING
        call effect
        pop af
blow:   push de
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld bc,BLOWS-8
        add hl,bc
        ld (blhl+1),hl
        ld a,(hl)
        add a,7                 ; up to 7 pixels behind him still count
        ld (blr+1),a
        ld a,(ix+F_FACE)        ; to the left everything is the same with x mirrored
        or a
        jr z,$+4
        ld a,0FFh
        ld (blm+1),a
        xor (ix+F_X)
        sub 7
        ld (blx+1),a
        ld b,NF-1
        ld iy,FOES
        bit 1,(ix+F_ON)
        jr z,st1
        ld b,1
        ld iy,FIGHT
st1:    ld a,(iy+F_ON)
        or a
        jp z,stnx
        ld a,(iy+F_X)           ; near enough?
blm:    xor 0
blx:    sub 0
blr:    cp 0
        jp nc,stnx
        push bc
        ld a,(iy+F_ACT)
        cp A_FALL
        jp nc,stno
        ld bc,3800h             ; the lines of a fighter's picture that can be hit: 56
        bit 1,(iy+F_ON)
        jr z,st2
        ld a,(iy+F_XH)          ; an enemy outside
        or a
        jp nz,stno
        bit 2,(iy+F_ON)
        jr z,st2
        ld bc,1CE4h             ; a drone: 28 lines from 28 on, and its depth does not matter
        jr st9
st2:    ld a,(ix+F_Y)
        sub (iy+F_Y)
        add a,6
        cp 13
        jp nc,stno
st9:
blhl:   ld hl,0
        push hl                 ; and does the height fit?
        ld de,5
        add hl,de
        ld a,(hl)
        pop hl
        add a,8-65
        add a,(ix+F_Y)
        sub (ix+F_Z)
        sub (iy+F_Y)
        add a,(iy+F_Z)          ; the line of the blow in the picture of the victim
        add a,c
        cp b
        jp nc,stno

        ld a,(ix+F_ACT)         ; it lands
        cp A_AIR
        jr nz,st3
        ld (ix+F_FLAG),1        ; one hit a jump, one body a bullet
        jr st4
st3:    ld a,(load)             ; a punch or a kick may hit two, if there is time for both
        cp 118
        jr c,st5
st4:    pop bc
        ld b,1
        push bc
st5:    inc hl
        ld a,h
        ld (landed),a
        ld a,(iy+F_HP)
        ld b,a                  ; bit 7: he watches out for bullets
        and 7Fh
        sub (hl)
        jr nc,st6
        xor a
st6:    ld e,a                  ; E = 0: beaten
        ld a,l
        inc hl
        ld d,(hl)               ; D = kind
        cp (BSHOT+1) mod 256
        ld a,e
        jr nz,st6b
        or a                    ; a bullet hurts him only once, until he is hit by hand
        jr z,st6a
        set 7,a
        bit 7,b
        jr z,st6a
        ld a,b
        ld e,a
        ld d,80h
        ld (guarded),a
st6a:   ld (iy+F_HP),a
        jr st6c
st6b:   ld (iy+F_HP),a
        ld a,ixl                ; each blow of the hero loads the gun a bit
        or a
        ld a,(ammo)
        jr nz,st6c
        add a,HANDLOAD
        cp FULL
        jr c,$+4
        ld a,FULL
        ld (ammo),a
st6c:
        inc hl
        ld a,(hl)
        push hl
        call effect
        pop hl
        inc hl
        ld a,(hl)
        ld (stopt),a
        inc hl
        ld b,(hl)               ; the flash
        inc hl
        ld c,(hl)
        ld a,(ix+F_X)
        rrca
        rrca
        rrca
        and 31
        bit 3,(ix+F_FACE)
        jr z,st7
        sub c
        dec a
        jr st8
st7:    add a,c
st8:    ld (spark+1),a
        ld a,(ix+F_Y)
        sub (ix+F_Z)
        add a,b
        and 0FEh
        ld (spark+2),a
        ld a,d
        rra
        and 1
        add a,SPARK
        ld (spark+3),a
        ld a,5
        ld (spark),a

        ld a,(ix+F_FACE)
        ld b,a
        bit 1,(iy+F_ON)
        jr z,st10
        bit 2,(iy+F_ON)         ; a drone explodes
        jp nz,stpuff
st10:   ld a,b
        xor 8
        ld (iy+F_FACE),a
        ld a,e
        or a
        jr z,stfly
        bit 1,d
        jr nz,stfly
        ld a,(iy+F_ACT)
        cp A_AIR
        jr z,stfly
        bit 7,d
        jr z,st11
        ld a,(iy+F_ACT)         ; he raises his arms, unless he is about to strike
        or a
        jr nz,stgo
        push ix
        push iy
        pop ix
        ld hl,S_GUARD
        ld a,A_HIT
        call script
        jr std
st11:   push ix                 ; hurt: a few steps back
        push iy
        pop ix
        push bc
        ld hl,S_HIT
        bit 1,(ix+F_ON)
        jr z,stc
        ld hl,S_HITT
stc:    ld a,A_HIT
        call script
        pop bc
        ld (ix+F_AT),4
        ld (ix+F_VX),2
        bit 3,b
        jr z,std
        ld (ix+F_VX),-2
std:    pop ix
stgo:   jr stno
stfly:  ld a,(iy+F_ON)
        cp 3
        jr z,stpuff             ; a beaten ninja is gone in a cloud of smoke
        ld (iy+F_ACT),A_FALL    ; knocked off the feet
        ld (iy+F_AT),0
        ld (iy+F_Z),FALL0       ; (from the air too: his picture is ready for the heights of a fall only)
        ld (iy+F_POSE),P_FALL
        rra
        jr c,ste
        ld (iy+F_POSE),T_FALL
        inc e
        dec e
        call z,killed
ste:    ld (iy+F_VX),4
        bit 3,b
        jr z,stf
        ld (iy+F_VX),-4
stf:    ld a,6
        ld (shake),a
        jr stno
stpuff: ld (iy+F_ACT),A_PUFF
        ld (iy+F_AT),0
        call killed
        ld a,FX_HEAVY
        call effect
stno:   pop bc
stnx:   ld de,16
        add iy,de
        dec b
        jp nz,st1
        pop de
        ret

turn:   ld a,ixl                ; C: in this frame it is not the turn of IX
        rrca
        rrca
        rrca
        rrca
        ld hl,eticks
        add a,(hl)
        rra
        ret

rnd:    ld hl,seed
        ld a,(hl)
        add a,a
        add a,a
        add a,(hl)
        add a,17
        ld (hl),a
        rrca
        rrca
        rrca
        ret

; ----------------------------------------------------------------------- scripts
S_JAB:  db P_JAB,3,ST_JAB, P_JAB,4,80h, 0,3,80h, 255
S_CROSS: db P_CROSS,3,ST_CROSS, P_CROSS,5,81h, 0,3,81h, 255
S_UPPER: db P_DUCK,4,0
S_UPPER2: db P_UPPER,4,ST_UPPER, P_UPPER,9,0, 0,3,0, 255
S_KICK: db P_WALK3,4,0, P_KICK,3,ST_KICK, P_KICK,6,0, P_WALK3,3,0, 255
S_SWEEP: db P_DUCK,4,0, P_SWEEP,3,ST_SWEEP, P_SWEEP,7,0, P_DUCK,4,0, 255
S_HIT:  db P_HIT,12,0, 255
S_LIE:  db P_LIE,28,0, 255
S_UP:   db P_DUCK,10,0, 255
S_PUNCH: db T_WIND,WINDT,0, T_PUNCH,3,ST_THUG, T_PUNCH,8,0, 0,6,0, 255
S_NPUNCH: db T_WIND,WINDN,0, T_PUNCH,3,ST_THUG, T_PUNCH,6,0, 0,4,0, 255
S_HITT: db T_HIT,13,0, 255
S_GUARD: db T_GUARD,9,0, 255
S_LIET: db T_LIE,32,0, 255
S_UPT:  db T_HIT,12,0, 255
S_DEAD: db T_LIE,30,0, 255

BLOWS:  db 38,4,0,FX_HIT,0,68,3,0       ; reach, harm, kind, sound, stop, flash y, x
        db 38,5,0,FX_HIT,1,68,3,0
        db 40,9,2,FX_HEAVY,2,62,1,0
        db 36,7,0,FX_HIT,1,72,2,0
        db 40,6,2,FX_HEAVY,2,102,3,0
        db 40,8,2,FX_HEAVY,2,88,3,0
wvharm: db 39,5,0,FX_HIT,1,68,3,0
BSHOT:  db 18,SHOTHARM,0,FX_HIT,0,76,-2,0
        db 14,6,0,FX_HIT,1,80,1,0
ST_JAB  equ 1
ST_CROSS equ 2
ST_UPPER equ 3
ST_KICK equ 4
ST_SWEEP equ 5
ST_FLY  equ 6
ST_THUG equ 7
ST_SHOT equ 8
ST_PLAS equ 9

landed: db 0
guarded: db 0                   ; a bullet did nothing
press:  db 0
held:   db 0
stopt:  db 0
shake:  db 0
spark:  db 0,0,0,0
aim:    db 0
gunt:   db 0
calm:   db 0
seed:   db 77
alive:  db 0
kos:    db 0                    ; beaten enemies
demo:   db 0                    ; it plays by itself
over:   db 0                    ; frames since the hero has been beaten
msgt:   db 0                    ; frames that the message stays
ammo:   db FULL
ammot:  db RECHARGE
score:  db 0,0,0                ; six decimal digits, the last two first
bonusn: db 3                    ; so many enemies until one leaves something behind

; ======================================================================== data
zerow:  dw 0
px:     dw 0
fpx:    dw 0
ticks:  db 1
eticks: db 1                    ; the enemies' own: they can be a step or two behind
stepn:  db 0
dx:     db 0
kemp:   db 0

roadn:  db 255,255
load:   db 0
owed:   db 0
waits:  db 0
roadw:  db 0

        include "tab.asm"
main_end:

; The rest is in the slow memory after the screen. It runs before the ULA reads the next picture.
        org 5B02h                ; (the wall writes two bytes more than it needs)
; An enemy strikes: with much to draw in this frame it waits for the next one, in which the
; pavement leaves it the time.
estrike: ld c,a
        ld a,(load)
        cp 128
        ld a,c
        jp c,strike2
        ld a,OWED
        ld (owed),a
        ld (ix+F_ST),1
        ld a,(ix+F_SC)
        sub 3
        ld (ix+F_SC),a
        ret nc
        dec (ix+F_SC+1)
        ret

; Pieces that are seen for moments only are packed: no code, but for each line the address of a
; routine and its bytes (see pack.py). RET leads from line to line, at last to spr_ret. The
; routines need HL = the screen, C = L in the last column, B = lines to the next character row.
        if P3
lock3:  ld a,(4000h)
        ld a,(4000h)
        ld a,(4000h)
        ld a,(4000h)
        ld a,(4000h)
        ret
        endif
        if P3
packe2:
        else
packed:
        endif
        inc hl
        ld (psp+1),sp
        ld sp,hl
        ld a,d
        ld l,a
        or 0F8h
        neg
        ld b,a
        ld h,LINELO/256
        ld a,(hl)
        inc h
        ld h,(hl)
        ld l,a
        ld d,0
        add hl,de
        ld c,l
        ret
nextrow1: ld b,8                ; HL is eight lines further, C a line of characters behind
        ld a,c
        add a,32
        ld c,a
        ld l,a
        ret c                   ; over a third of the screen
        ld a,h
        sub 8
        ld h,a
        ret

; The near half of the pavement (see road1).
roadpart:                       ; part B, if it shows an old step. Keeps BC
        ld a,(stepn)
        ld hl,roadn             ; the step each part shows
        bit 0,b
        jr z,$+3
        inc hl
        cp (hl)
        ret z
        ld (hl),a
        if P3
        ld de,ROADT
        call addu
        else
        ld hl,load
        ld d,a
        ld a,(hl)
        add a,11
        ld (hl),a
        ld a,d
        endif
        and 7                   ; eight steps, then the same again
        add a,a
        bit 0,b
        jr z,$+4
        add a,16
        add a,ROADTAB mod 256
        ld l,a
        ld h,ROADTAB/256
        ld a,PAGE3
        out (0FDh),a
        push bc
        ld (rdsp+1),sp
        ld e,(hl)
        inc l
        ld d,(hl)
        ex de,hl
        ld sp,zerow
        pop af
        jp (hl)
rp_ret:
rdsp:   ld sp,0
        pop bc
        or h                    ; (NZ)
        ret

; ---------------------------------------------------------------------- enemies
logic2: ld a,(stopt)
        or a
        ret nz
        ld hl,eticks
        inc (hl)
        ld hl,calm              ; they do not all attack at once
        cp (hl)
        jr z,lf0
        dec (hl)
lf0:    ld ix,FOES
        ld b,NF-1
        ld c,0                  ; how many there are
lf1:    ld a,(ix+F_ON)
        or a
        jr z,lf3
        inc c
        push bc
        ld c,a
        ld a,(ix+F_XH)          ; nobody can be left behind: he comes running again
        or a
        jr z,lf6
        inc a
        ld a,(ix+F_X)
        ld de,0D0D0h
        jr z,lf5
        cpl
        ld e,2Eh
lf5:    cp d                    ; more than 48 pixels outside
        jr nc,lf6
        ld (ix+F_X),e
        ld (ix+F_AI),30
lf6:    ld a,(ix+F_ACT)
        or a
        jr nz,lf2
        bit 2,c
        jr nz,lf7
        call think
        jr lf4
lf7:    call drone
        jr lf4
lf2:    call act
lf4:    pop bc
        ld a,(landed)           ; a blow is work enough for one frame
        or a
        ret nz
lf3:    ld de,16
        add ix,de
        djnz lf1
        ld a,c
        ld (alive),a
        ret

; A ruffian or a ninja without anything to do: it keeps its distance, waits for a chance,
; comes close and strikes.
think:  ld a,(ix+F_ON)
        rra
        jr c,th0                ; a ninja moves in every frame,
        call turn               ; ruffians in every second one, in turns
        ret c
th0:    ld a,(ix+F_XH)
        or a
        jr nz,thoff
        ld a,(ix+F_X)
        ld c,8                  ; to the right of the hero: it looks left
        sub HX
        jr nc,th1
        ld c,0
        neg
th1:    ld b,a                  ; B = distance
        jr th2
thoff:  ld bc,0FF00h
        inc a
        jr z,th2
        ld c,8
th2:    ld (ix+F_FACE),c
        ld a,(ix+F_AI)
        inc b
        jp z,thrun
        dec b
        or a
        jr z,th3
        dec (ix+F_AI)
th3:
        ld a,(eticks)           ; to the hero's depth
        and 2
        jr nz,th4
        ld a,(FIGHT+F_Y)
        cp (ix+F_Y)
        jr z,th4
        ld a,2
        jr nc,th8
        ld a,-2
th8:    add a,(ix+F_Y)
        ld (ix+F_Y),a
        inc (ix+F_STEP)
th4:    ld a,ixl                ; wanted distance, not the same for all: 52, 68, 84
        and 30h
        add a,36
        ld c,a
        ld a,(ix+F_AI)
        cp 12
        jr nc,th5
        ld a,(calm)
        or a
        jr nz,th5
        ld c,30
th5:    ld a,b
        sub c
        jr c,thback
        cp 7
        jr nc,thcome
        ld a,c                  ; there
        cp 30
        jr nz,thstay
        ld a,(ix+F_AI)
        or a
        jr nz,thstay
        ld a,(FIGHT+F_Y)
        sub (ix+F_Y)
        add a,4
        cp 9
        jr nc,thstay
        ld a,(FIGHT+F_ACT)
        cp A_FALL
        jr nc,thstay
        call rnd
        and 31
wvwait: add a,35                ; (these two get shorter with every wave)
        ld (ix+F_AI),a
wvcalm: ld a,28
        ld (calm),a
        ld hl,S_PUNCH
        ld a,(ix+F_ON)
        rra
        ld a,A_MOVE
        jp nc,script
        ld hl,S_NPUNCH
        jp script
thstay: ld (ix+F_POSE),0
        ret
thrun:  or a                    ; from outside it comes running, twice as fast as the hero;
        ret z                   ; if he leaves it behind, it takes a breath
        dec (ix+F_AI)
        inc (ix+F_STEP)
        inc (ix+F_STEP)
        ld a,(ix+F_ON)
        rra
        ld a,4
        jr c,thgo
        ld a,8
        jr thgo
thback: cp -8
        jr nc,thstay
        dec (ix+F_STEP)
        ld a,-2
        jr thgo
thcome: inc (ix+F_STEP)
        ld a,2
thgo:   bit 3,(ix+F_FACE)
        jr z,th6
        neg
th6:    ld c,a
        call shiftx
        ld a,(ix+F_STEP)
        rrca
        and 3
        ld (ix+F_POSE),a
        ret

; A drone flies up and down beside the hero, now in reach of the gun and now too high for it,
; and spits plasma.
drone:  inc (ix+F_AI)
        ld a,(ix+F_AI)
        and 3Fh
        cp 20h
        jr c,dn1
        xor 3Fh
dn1:    and 3Eh
        add a,22
        ld (ix+F_Z),a
        ld a,(ix+F_XH)
        or a
        ld b,a
        jr nz,dn4
        ld a,(ix+F_X)
        sub HX
        ld b,1                  ; on the right
        jr nc,dn2
        ld b,-1
        neg
dn2:    cp 90
        jr nc,dn4
        cp 74
        jr c,dn3
        ld a,(ix+F_AI)          ; at its distance
        and 7Fh
        cp 100
        ret nz
        jr spit
dn3:    xor a                   ; too near
        sub b
        ld b,a
dn4:    ld c,-2
        ld a,b
        rla
        jr nc,$+4
        ld c,2
        ld a,(ix+F_XH)          ; from outside twice as fast
        or a
        jr z,dn5
        sla c
dn5:    jp shiftx

spit:   ld hl,PLASMA
        ld a,(hl)
        or a
        ret nz
        ld (hl),2
        inc l
        ld (hl),A_AIR
        inc l
        ld (hl),ST_PLAS
        inc l
        inc l
        inc l                   ; F_X
        ld a,(ix+F_X)
        ld (hl),a
        inc l
        ld a,(FIGHT+F_Y)        ; it comes at the depth where the hero is now
        ld (hl),a
        sub (ix+F_Y)
        inc l
        add a,(ix+F_Z)
        sub 22
        ld (hl),a
        inc l
        ld a,b
        dec a
        and 8
        xor 8
        ld (hl),a               ; looks left when it is on the right
        inc l
        inc l
        inc l
        or a
        ld (hl),-4
        jr nz,sp6
        ld (hl),4
sp6:    inc l
        inc l
        inc l
        ld (hl),0
        ld a,FX_SPIT
        jp effect

; Enemy IY has been beaten by IX: score, and now and then it leaves something behind.
killed: ld hl,kos
        inc (hl)
        ld a,(iy+F_ON)          ; ruffian 100, ninja 150, drone 200 points; twice as much
        ld de,0100h             ; without the gun
        cp 2
        jr z,ki1
        ld e,50h
        cp 3
        jr z,ki1
        ld de,0200h
ki1:    ld a,ixl
        or a                    ; is it the hero himself?
        call z,addsc
        call addsc
        ld hl,bonusn
        dec (hl)
        ret nz
        ld (hl),3
        ld hl,ITEM
        ld a,(hl)
        or a
        ret nz
        ld a,(iy+F_X)
        ld c,a
        ld b,(iy+F_XH)
        ; (straight on)
; Something to pick up appears at x = BC, floating above the kerb.
bonus:  ld hl,ITEM
        ld (hl),2
        ld l,(ITEM+F_X) mod 256
        ld (hl),c
        ld l,(ITEM+F_XH) mod 256
        ld (hl),b
        call rnd
        and 3                   ; health, ammunition, or points
        jr z,$-5
        dec a
        add a,a
        add a,a
        add a,ITEMS
        ld (ITEM+F_POSE),a
        ld a,250
        ld (ITEM+F_AT),a
        ret

; DE points more, both decimal.
addsc:  ld hl,score
        ld a,(hl)
        add a,e
        daa
        ld (hl),a
        inc hl
        ld a,(hl)
        adc a,d
        daa
        ld (hl),a
        inc hl
        ld a,(hl)
        adc a,0
        daa
        ld (hl),a
        ret

low_end:
        end start
