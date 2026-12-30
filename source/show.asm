; What comes first from the tape: finds out which computer this is, then shows the bars of the tape in the sky over Gotham
; while the game loads. The tables come from show.py, the end of the loading is in resident.asm.
;
; The bars move once in each television frame, and the tape is heard once in each line of the picture: 228 T. So everything
; between here and there is cut into slots of exactly 228 T. SP goes through a list, the schedule: for each slot the address
; of its routine and AF, with the border's colour in A. Every slot begins with
;       pop af / out (0FEh),a / in a,(0FEh) / ld (de),a / inc e         43 T
; and ends with a RET into the next one. DE is where the sound of the tape goes, BC where it is read, HL the state of
; the automaton that listens (DFA), IXL the bits of a byte, IY the bytes; the others use the alternate registers.
; Slots from 303 on, below the visible picture, need not be exact: after them HALT waits for the next frame.
        include "showtab.asm"

        org SHOW-PRELEN-HOMELEN
resident: incbin "resident.bin"         ; (copied first of all; then the picture with all bars comes here)

; ---------------------------------------------------------------- the first tone of the tape
; It comes while the show is still being prepared. So everything that takes long calls `tick` again and again: a look at the
; tape, and the border is red or cyan, as with the ROM. As long as nothing has been heard it stays black.
pre:
tick:   push af
        push bc
        ld b,0                  ; (emulators that stop their tape by themselves look at B)
        in a,(0FEh)
        pop bc
        rla
        rla
        sbc a,a
tk1:    jp unheard               ; later: jp loud
loud:   and 7
        xor 2
        out (0FEh),a
        pop af
        ret
unheard: cp 0                   ; the same as before?
        jr z,tk3
        ld (unheard+1),a
        ld a,0                  ; edges heard so far
        inc a
        ld (unheard+8),a
        cp 8
        jr c,tk3
        push hl
        ld hl,loud
        ld (tk1+1),hl
        pop hl
tk3:    pop af
        ret

; Waits for the tone, if it is not there yet. Emulators start their tape when they see a loop like this.
await:  ld hl,1800              ; about ten seconds
        ld de,0                 ; D the tape, E edges heard
aw1:    in a,(0FEh)
        rla
        rla
        sbc a,a
        cp d
        jr z,aw2
        ld d,a
        inc e
        bit 6,e
        ret nz
aw2:    ld a,e
        cp 8
        jr c,aw3
        ld a,d
        and 7
        xor 2
        out (0FEh),a
aw3:    djnz aw1
        dec hl
        ld a,h
        or l
        jr nz,aw1
        jp byrom

; The show begins with bars everywhere: in the picture they are still black on black until the first colours come (WIPE).
PAT     equ FIFO                ; for each level: are there bars?
first:  ld hl,PAT+KMAX
        ld c,KMAX/WLEADER+1
        ld a,255
fi1:    ld b,WLEADER
fi2:    ld (hl),a
        dec l
        djnz fi2
        cpl
        dec c
        jr nz,fi1
        ld l,c
        ld (hl),c
        ld de,4000h
        ld bc,LM
fi3:    ld a,(bc)
        inc bc
        ld l,a
        ld a,(hl)
        or a
        jr z,fi5
        ld a,d
        cp 50h                  ; on the water nothing is in the way
        ld a,255
        jr nc,fi4
        push hl
        ld h,d
        ld l,e
        set 7,h                 ; (from 4000h on to ON)
        res 6,h
        ld a,(hl)
        pop hl
fi4:    ld (de),a
fi5:    inc e
        ld a,e
        and 7
        call z,tick
        ld a,e
        and 1Fh
        jr nz,fi3
        ld a,e                  ; down a line
        sub 32
        ld e,a
        inc d
        ld a,d
        and 7
        jr nz,fi3
        ld a,e
        add a,32
        ld e,a
        jr c,fi6
        ld a,d
        sub 8
        ld d,a
fi6:    ld a,d
        cp 58h
        jr nz,fi3
        ld hl,BLEV              ; the lines of the border
        ld de,AFTAB+2*15
        ld bc,288
fi7:    call tick
        ld a,(hl)
        inc hl
        push hl
        ld h,PAT/256
        ld l,a
        or a
        ld a,(hl)
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        jr z,fi8                ; this one has none
        and 7
        xor 2
        ld (de),a
fi8:    ex de,hl
        pop hl
        dec bc
        ld a,b
        or c
        jr nz,fi7
        ld a,11h                ; the picture with all bars has done its work: here come the music and the automaton
        call pagein
        ld hl,0C000h
        ld de,8000h
fi9:    call tick
        ld bc,16
        ldir
        ld a,d
        cp 90h
        jr nz,fi9
        ld hl,EDGES
        ld a,EDGE0
        ld b,NEDGES
fi10:   ld (hl),a
        inc l
        add a,WLEADER
        djnz fi10
        ld (hl),255             ; no more
        ld a,10h
pagein:  ld bc,7FFDh
        out (c),a
        ret
        if $ > SHOW
        error
        endif
prend:
        org SHOW
start:  di
        ld sp,SOFTSTK
        xor a
        out (0FEh),a
        ld hl,resident
        ld de,HOME
        ld bc,HOMELEN
        ldir
        ld hl,Z_PIC
        ld de,4000h
        call UNPACK
; The 128 and the grey +2 do not look at all the lines of port 7FFDh: 1FFDh is the same to them. The +2A and +3 have
; another port there. So: page 0 in, page 4 to port 1FFDh, and see which page it is.
        ld hl,0C000h
        ld bc,7FFDh
        ld a,14h
        out (c),a
        ld (hl),5Ah             ; page 4
        ld a,10h
        out (c),a
        ld (hl),0A5h            ; page 0
        ld b,1Fh
        ld a,4                  ; for the +3: the ROM with the tape routines, no disk motor
        out (c),a
        ld e,(hl)
        ld b,7Fh
        ld a,14h
        out (c),a
        ld d,(hl)
        ld a,10h
        out (c),a
        ld a,d
        cp 5Ah
        jr nz,none              ; the two pages are the same: 48K
        cp e
        ld hl,TAB3
        jr nz,known
        ld de,8000              ; a 128 must also show on its bus what the screen is reading, the game goes by that
float:  xor a
        in a,(0FFh)
        inc a
        jr nz,is128
        dec de
        ld a,d
        or e
        jr nz,float
none:   ld hl,ATT0
        ld b,LEN0
none1:  ld (hl),42h
        inc hl
        djnz none1
        halt
is128:  ld hl,TAB1
known:  ld e,(hl)               ; the steps of the last part, the bytes for each window, then the blocks
        inc hl
        ld d,(hl)
        inc hl
        ld (HOME+5),de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (perwin),de
        ld (btab),hl
        ld hl,PIX0              ; the message for the others goes
        ld c,8
wipe:   push hl
        ld b,LEN0
        xor a
wipe1:  ld (hl),a
        inc hl
        djnz wipe1
        pop hl
        inc h
        dec c
        jr nz,wipe

        ld hl,Z_LM              ; the levels: each line less the one above
        ld de,LM
        call UNPACK
        ld hl,LM
        ld de,LM+32
        ld bc,LMROWS*32-32
undo:   ld a,(de)
        add a,(hl)
        ld (de),a
        inc hl
        inc de
        dec bc
        ld a,b
        or c
        jr nz,undo
        ld hl,Z_ON
        ld de,ON
        call UNPACK
        ld a,11h                ; these two wait in page 1
        call pagein
        ld hl,Z_DFA
        ld de,DFA+4000h
        call UNPACK
        ld hl,Z_TUNE
        ld de,TUNE+4000h
        call UNPACK
        ld a,10h
        call pagein
        call schedule
        call gen
        call first
        ld hl,IMTAB             ; interrupts come to IRQ
        ld de,IMTAB+1
        ld bc,256
        ld (hl),IRQ/256
        ldir
        ld a,IMTAB/256
        ld i,a
        im 2
        ld hl,irq0
        ld de,IRQ
        ld bc,irq1-irq0
        ldir
        call nextblock
        call await
        jp kstart

irq0:   ld sp,SCHED             ; T 29 or so; the first slot begins at 150
        ld a,6
irq2:   dec a
        jr nz,irq2
        nop
        ret
irq1:

; ---------------------------------------------------------------- the schedule
schedule:
        ld ix,PLAN
        ld hl,SCHED
        ld iy,AFTAB+2           ; where the border's colour of line n stands
sc1:    ld e,(ix+0)             ; the routine
        ld d,(ix+1)
        ld b,(ix+2)             ; how many slots
        ld a,b
        or a
        ret z
        ld c,(ix+3)             ; 0: each with its address, 2: only the first, 1: none, that's for the bars
        inc ix
        inc ix
        inc ix
        inc ix
        ld a,c
        dec a
        jr z,sc3
sc2:    ld (hl),e
        inc hl
        ld (hl),d
        inc hl
sc3:    ld a,c                  ; F: nothing; at the end of the bars' slots carry, at the very end zero too
        or a
        jr z,sc4
        xor a
        ld (hl),a
        ld a,b
        cp LATE+1
        jr nc,sc5
        ld (hl),1
        dec a
        jr nz,sc5
        ld (hl),41h
        jr sc5
sc4:    ld (hl),a
sc5:    inc hl
        ld (iy+0),l
        ld (iy+1),h
        inc iy
        inc iy
        ld (hl),0
        inc hl
        dec b
        jr z,sc1
        ld a,c
        or a
        jr z,sc2
        jr sc3

; ---------------------------------------------------------------- a piece of code for each level
; It comes with HL = the bars' new state (0000 or FFFF), or two cells of colour, and 81 T of its first slot left.
gen:    ld hl,BOP               ; lines that have no bars
        ld de,nowhere
        ld bc,28h*256+1         ; 296
gn0:    ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        djnz gn0
        dec c
        jr z,gn0
        ld hl,PTRLO             ; levels that do not exist end the work
        ld de,PTRLO+1
        ld bc,255
        ld (hl),noedge mod 256
        ldir
        ld hl,PTRHI
        ld de,PTRHI+1
        ld bc,255
        ld (hl),noedge/256
        ldir
        ld hl,LM                ; the lowest and the highest level of each row
        ld de,MINS
        ld b,LMROWS
gn1:    call tick
        push bc
        ld bc,20FFh             ; C the lowest that is not 0, B' the highest
        exx
        ld b,0
        exx
gn2:    ld a,(hl)
        inc hl
        or a
        jr z,gn4
        cp c
        jr nc,gn3
        ld c,a
gn3:    exx
        cp b
        jr c,gn5
        ld b,a
gn5:    exx
gn4:    djnz gn2
        ld a,c
        ld (de),a
        inc d
        exx
        ld a,b
        exx
        ld (de),a
        dec d
        inc e
        pop bc
        djnz gn1
        ld iy,0C000h            ; the code goes to page 0, and what finds no room there to MORE and EXTRA
        ld a,KMIN
gl:     ld (level),a
        ld l,a
        ld h,PTRLO/256
        ld a,iyl
        ld (hl),a
        inc h
        ld a,iyh
        ld (hl),a
        ld a,0EBh               ; ex de,hl
        call put
        ld a,95                 ; until the next slot has to begin
        ld (rem),a
; the cells of this level
        ld hl,MINS
        ld b,LMROWS
        ld a,(level)
        ld d,a
gc1:    ld a,d
        cp (hl)
        jr c,gc2
        inc h
        ld a,(hl)
        dec h
        cp d
        jr c,gc2
        push de
        push bc
        push hl
        call row
        pop hl
        pop bc
        pop de
gc2:    inc l
        ld a,l
        and 3
        call z,tick
        djnz gc1
; the lines of the border of this level
        ld a,(level)
        cp UNIT
        jr nc,gb9
        ld hl,(above)           ; going up from level to level, these lines come from the top down to the horizon
gb1:    ld a,(level)
        cp (hl)
        jr nz,gb2
        call bline
        inc hl
        jr gb1
gb2:    ld (above),hl
        ld hl,(below)           ; and these from the bottom up
gb3:    ld a,(level)
        cp (hl)
        jr nz,gb4
        call bline
        dec hl
        jr gb3
gb4:    ld (below),hl
        jr gb9
bline:  call tick
        push hl
        ld a,31
        call need
        ld de,0-BLEV            ; number of the line
        add hl,de
        add hl,hl
        ld de,BOP
        push hl
        add hl,de
        ex de,hl                ; DE: where the address of its colours is kept
        pop hl
        ld bc,AFTAB+2*15
        add hl,bc
        ld c,(hl)
        inc hl
        ld b,(hl)               ; BC: its AF in the schedule
        ld a,7Dh                ; ld a,l
        call put
        ld a,0E6h               ; and 7
        call put
        ld a,iyl
        ld (de),a
        inc de
        ld a,iyh
        ld (de),a
        ld a,7
        call put
        ld a,0EEh               ; xor 2: cyan and red
        call put
        ld a,2
        call put
        call store
        pop hl
        ret
gb9:    ld a,(level)
        cp UNIT
        ld hl,slide+44
        ld a,14                 ; the way out takes so much longer than on to the next slot
        jr c,ge1
        ld hl,slide2+36
        ld a,14+27              ; and that one
ge1:    call need
        ld a,(rem)
        call fill3              ; now it can be divided by 4
        rrca
        rrca
        ld c,a
        ld b,0
        or a
        sbc hl,bc
        ld a,0C3h
        call put
        ld a,l
        call put
        ld a,h
        call put
        ld a,iyh
        cp MORE/256+2
        jr z,ge4
        cp 0FEh
        jr c,ge3
        ld iy,MORE
        jr ge3
ge4:    ld iy,EXTRA
ge3:    ld a,(level)
        inc a
        cp KMAX+1
        jr nz,ge2
        ld a,UNIT
ge2:    cp UNIT+24
        jp nz,gl
        ld a,iyl
        ld (genend),a
        ld a,iyh
        ld (genend+1),a
        ret

; HL = MINS + a row: all cells of the level in it
row:    ld a,l
        sub MINS mod 256
        ld c,a                  ; the row
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,LM
        add hl,de               ; its levels
        ld a,c
        cp 192
        jr nc,rw1
        and 7                   ; its address on the screen
        ld d,a
        ld a,c
        and 0C0h
        rrca
        rrca
        rrca
        or d
        or 40h
        ld d,a
        ld a,c
        add a,a
        add a,a
        and 0E0h
        ld e,a
        jr rw2
rw1:    sub 192                 ; or among the colours
        rrca
        rrca
        rrca
        ld e,a
        and 3
        add a,58h
        ld d,a
        ld a,e
        and 0E0h
        ld e,a
rw2:    ld a,e
        ld (rowsl),a
        ld bc,32
rw3:    call tick
        ld a,(level)
        cpir
        ret nz
        dec hl
        ld a,l                  ; (LM begins at a multiple of 32)
        and 1Fh
        db 0F6h                 ; or its column
rowsl:  db 0
        ld e,a
        ld b,d
        ld c,e
        ld a,d
        cp 50h                  ; on the water and among the colours nothing is in the way
        jr nc,rwfull
        push hl                 ; what is there without bars, and with
        ld h,d
        ld l,e
        ld a,d
        add a,ON/256-40h
        ld h,a
        ld a,(de)
        ld b,a
        xor (hl)
        ld c,a                  ; C: the pixels where bars are seen
        pop hl
        jr z,rwn
        inc a
        jr nz,rwmask
        ld b,d
        ld c,e
rwfull: ld a,l                  ; can the next cell go along?
        inc a
        and 1Fh
        jr z,rwsing
        inc hl
        ld a,(level)
        cp (hl)
        dec hl
        jr nz,rwsing
        ld a,d
        cp 50h
        jr nc,rwpair
        push hl
        inc e
        add a,ON/256-40h
        ld h,a
        ld l,e
        ld a,(de)
        xor (hl)
        dec e
        pop hl
        inc a
        jr nz,rwsing
rwpair: ld a,16
        call need
        ld a,22h                ; ld (nn),hl
        call putnn
        inc hl
        jr rwn
rwsing: ld a,17
        call need
        ld a,7Dh                ; ld a,l / ld (nn),a
        call put
        call store
        jr rwn
rwmask: ld a,31
        call need
        ld a,7Dh                ; ld a,l / and what is seen / xor the rest / ld (nn),a
        call put
        ld a,0E6h
        call put
        ld a,c
        call put
        ld a,0EEh
        call put
        ld a,b
        call put
        ld b,d
        ld c,e
        call store
rwn:    inc hl
        ld a,l
        and 1Fh
        ret z
        ld c,a
        ld a,32
        sub c
        ld c,a
        ld b,0
        jp rw3

store:  ld a,32h                ; ld (BC),a
putnn:  call put
        ld a,c
        call put
        ld a,b
put:    ld (iy+0),a
        inc iy
        ret

; A = T of the next instructions: is there still time for them in this slot, with a rest that can be waited for?
need:   push bc
        ld b,a
nd1:    ld a,(rem)
        sub b
        jr c,nd2
        cp 10
        jr nc,ndok
        push hl
        ld hl,goodrest
        add a,l
        ld l,a
        ld a,(hl)
        pop hl
        or a
        jr nz,nd2
        ld a,(rem)
        sub b
ndok:   ld (rem),a
        pop bc
        ret
nd2:    ld a,(rem)
        call newseg
        jr nd1

; A = T left: fills them and starts the next slot
newseg: call tick
        call fill3
        rrca
        rrca
        ld c,a
        inc c
ns1:    dec c
        jr z,ns2
        xor a
        call put
        jr ns1
ns2:    call tick
        push hl
        ld hl,prefix
        ld c,9
ns3:    ld a,(hl)
        inc hl
        call put
        dec c
        jr nz,ns3
        pop hl
        ld a,177
        ld (rem),a
        ret
prefix: exx
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx

; A = T: puts what is over a multiple of 4; DE is free there. Returns the rest.
fill3:  ld (rem),a
        and 3
        jr z,f30
        cp 3
        jr z,f33
        cp 2
        jr z,f32
        call f3b                ; 13 = 7 + 6
        jr f32
f33:    call f3b
        jr f30
f32:    ld a,13h                ; inc de
        call put
        ld a,-6
        jr f3c
f3b:    ld a,1Eh                ; ld e,0
        call put
        xor a
        call put
        ld a,-7
f3c:    push hl
        ld hl,rem
        add a,(hl)
        ld (hl),a
        pop hl
        ret
f30:    ld a,(rem)
        ret

rem:    db 0
level:  db 0
above:  dw BLEV
below:  dw BLEV+287
genend: dw 0

; ---------------------------------------------------------------- the slots
; Two moments of the tape; perhaps a bit has come, perhaps a byte.
hear:   clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e                   ; 43
        ld a,(bc)
        inc c
        rlca
        and 80h
        or l
        ld l,a
        ld l,(hl)               ; 37
        ld a,(bc)
        inc c
        rlca
        and 80h
        or l
        ld l,a
        ld l,(hl)               ; 117
        ld a,l
        cp 70h
        jr c,he1
        rra
        ld a,ixl
        rla
        ld ixl,a
        jr nc,he2
        ld (iy+0),a
        inc iyl
        ld ixl,1                ; 117+87 = 204
        done
he1:    done
he2:    done

nothing:clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        done

; The bytes of the last frame go to their place. A page is there only meanwhile.
bytes0: clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx
        ld bc,7FFDh
        ld a,(page)
        out (c),a
        ld hl,FIFO
        ld de,(dest)
        ld bc,(left)
        exx                     ; 43+4+10+13+12+10+20+20+4 = 136
        done
bytes:  clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx
        ld a,l
        cp iyl
        jr z,by1
        ld a,(hl)
        ld (de),a
        inc l
        inc de
        xor ixh
        ld ixh,a
        dec bc
        exx                     ; 43+4+4+8+7+7+7+4+6+8+8+6+4 = 116
        done
by1:    exx                     ; 43+4+4+8+12+4 = 75
        done
bytes1: clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx
        ld (dest),de
        ld (left),bc
        ld bc,7FFDh
        ld a,10h
        out (c),a
        ld iyl,0
        ld hl,(cell)
        ld (hl),YELLOW
        exx
        done

; The bars. BC' = the edge in EDGES, D' = E' = the state of the bars before it.
bars0:  clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx
        ld bc,(edge)
        ld a,(estate)
        ld e,a
        ld d,a
        ld hl,(paint)
        jp (hl)                 ; 43+4+20+13+8+16+4 = 108
nopaint: clock 108
        exx
        until 218
        jp cedge
; first the cells of a row get a new colour
dopaint: clock 108
        ld a,(colour)
        ld e,a
        ld d,a
        ld hl,(painter)         ; 145
        until 224
        exx
        clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx                     ; 47
        until 121
        jp (hl)

        ds 44                   ; a level's code jumps in here, so that its last slot gets its length
slide   equ $-44
        ex de,hl
        exx
cedge:  clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        jr c,late               ; not enough slots for another edge
        exx
        ld a,e
        cpl
        ld e,a
        ld d,a
        ld a,(bc)
        inc c
subs:   sub 0
        ld l,a
        ld h,PTRLO/256
        ld a,(hl)
        inc h
        ld h,(hl)
        ld l,a
        jp (hl)                 ; 125

        ds 36
slide2  equ $-36
        ld a,(estate)
        ld e,a
        ld d,a
        exx
        jp cedge                ; 35 instead of 8

noedge: clock 125
        dec c                   ; there is none: the bars are done for this frame
        ld a,e
        cpl
        ld e,a
        ld d,a
        ld a,1
        ld (done),a
        exx                     ; 125+4+16+7+13+4 = 169
        until 218
        jp idle
late:   until 218
        jp idle
idle:   clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        jp z,idle1
        inc e
        until 218
        jp idle
idle1:  inc e
        done
bars1:  clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx
        ld (edge),bc
        ld a,e
        ld (estate),a
        exx                     ; 43+4+20+4+13+4 = 88
        done

; A line of the border gets new colours: its code in page 0 and what it shows now.
line:   clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx                     ; 47
        ld hl,(bopat)
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (bopat),hl           ; +58 = 105
        ex de,hl
        ld a,(newand)
        ld (hl),a
        inc hl
        inc hl
        ld (bopnow),hl
        exx                     ; +56 = 161
        done
line1:  clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx                     ; 47
        ld hl,(bopnow)
        ld c,(hl)               ; the old colour between the bars
        ld a,(newxor)
        ld (hl),a
        ld b,a
        inc hl
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld a,(de)
        cp c                    ; 47+16+7+13+7+4+12+7+6+7+7+4 = 137
        ld a,b
        jr z,li1
        ld a,(newand)
        xor b                   ; 137+4+7+13+4 = 165
        ld (de),a
        exx                     ; 176
        done
li1:    ld (de),a
        exx
        done

; The sound chip: eleven registers in five slots, from three rows of numbers.
ayreg   macro reg               ; 49 T
        ld a,reg
        ld b,0FFh
        out (c),a
        ld b,0C0h
        outi
        endm
ay0:    clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx
        ld hl,(mpos)
        ld c,0FDh
        ayreg 0
        ayreg 1
        exx                     ; 43+4+16+7+98+4 = 172
        done
ay1:    clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx
        ayreg 6
        ayreg 7
        ayreg 8
        ld (mpos),hl
        exx                     ; 43+4+147+16+4 = 214
        done
ay2:    clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx
        ld hl,(mpos+2)
        ayreg 2
        ayreg 3
        exx                     ; 43+4+16+98+4 = 165
        done
ay3:    clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx
        ayreg 9
        ld (mpos+2),hl
        ld hl,(mpos+4)
        ayreg 4
        exx                     ; 43+4+49+16+16+49+4 = 181
        done
ay4:    clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx
        ayreg 5
        ayreg 10
        ld (mpos+4),hl
        exx                     ; 43+4+98+16+4 = 165
        done

; ---------------------------------------------------------------- the music, and what has been heard
; When the tape begins to sing, the music goes on from the same row: the chip plays all but the melody. Until then: silence.
beat:   clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx
        ld a,(till)
        or a
        jr z,be1
        dec a
        ld (till),a
        jr nz,be2
        ld a,(bsong)
        dec a
        ld l,a
        ld h,TUNE/256
        ld (morder),hl
        ld a,1
        ld (mcount),a
        ld (begun),a
        ld a,(brows)
        ld (sung),a
        exx
        done
be1:    ld a,(begun)
        or a
        jr nz,be3
        ld hl,SILENT
        ld (mpos),hl
        ld hl,HUSH
        ld (mpos+2),hl
        ld (mpos+4),hl
        exx
        done
be2:    exx
        done
be3:    exx
        done
; A new row of the music, in turn for the three channels.
rows:   clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx
        ld a,(mcount)
        dec a
        ld (mcount),a
        jp nz,ro0
        ld a,6
        ld (mcount),a
        ld hl,(morder)
        inc l                   ; (after 256 rows it begins again)
        ld (morder),hl
        until 214
        jp ro1
ro0:    slot
        slot
        slot
        slot
        exx
        done
ro1:    slot
        ld hl,(morder)
        ld e,(hl)
        inc h
        ld d,(hl)
        inc h
        ld (mpos),de
        slot
        ld e,(hl)
        inc h
        ld d,(hl)
        inc h
        ld (mpos+2),de
        slot
        ld e,(hl)
        inc h
        ld d,(hl)
        ld a,(sung)
        or a
        jr z,ro2
        dec a
        ld (sung),a
        ex de,hl
        ld a,(hl)               ; the bars get as wide as the wave of the note
        rlca
        rlca
        rlca
        and 7
        ld b,a
        inc hl
        ld a,(hl)
        rlca
        rlca
        rlca
        and 78h
        or b
        ld (note),a
        slot
        ld de,HUSH
        bit 7,(hl)              ; can the tape sing it?
        jr z,ro4
        dec hl
        ex de,hl
        until 109
        jr ro3
ro4:    until 109
        jr ro3
ro2:    slot
        until 121
ro3:    ld (mpos+4),de
        exx
        done

; What the automaton has heard in this frame: bytes in FIFO, IYL of them.
listen: clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        ld (de),a
        inc e
        exx
        ld a,(mode)
        dec a
        jp z,m1
        jp p,m2
; mode 0: looking for a leader. Now the automaton gives a bit for each half wave, 1 when it has the right length.
        ld a,iyl
        cp 3
        jp c,m0no
        ld hl,FIFO
        ld a,(hl)
        inc l
        and (hl)
        inc l
        and (hl)
        inc a
        jr nz,m0nn
        slot
        ld a,1
        ld (signal),a
        ld hl,good
        inc (hl)
        ld a,(hl)
        cp 10
        jr c,m0w
        ld a,1
        ld (mode),a
        ld hl,(bload)
        dec hl                  ; the byte before the block is the flag
        ld (dest),hl
        ld hl,(blen)
        inc hl
        inc hl
        slot
        ld (left),hl
        exx
        dec c
        ld a,(bc)
        inc c
        ld l,PILOT1
        and 40h
        jr nz,m0a
        ld l,PILOT0
        jr m0b
m0a:    until 122
m0b:    until 122
        exx
        ld ixh,0
        ld ixl,1
        ld iyl,0
        until 214
        jp e3
m0w:    until 214
        jp e2
m0nn:   ld hl,0                 ; what is heard now goes nowhere (into the ROM)
        ld (dest),hl
        until 212
        jr m0n
m0no:   ld hl,0
        ld (dest),hl
        until 224
m0n:    slot
        xor a
        ld (signal),a
        ld (good),a
        ld hl,(quiet)
        ld a,iyl                ; anything heard?
        or a
        jr z,m0q
        ld hl,(quiet0)
        until 132
        jr m0r
m0q:    until 144
m0r:    inc hl
        ld (quiet),hl
        ld a,h
        cp 2
        jp z,byrom              ; ten seconds of silence
        until 214
        jp e2
; mode 1: a leader, and then the flag
m1:     inc a
        ld (signal),a
        ld hl,(quiet0)
        ld (quiet),hl
        ld a,iyl
        or a
        jp z,m1no
        ld a,(bflag)
        ld hl,FIFO
        cp (hl)
        jr z,m1a
        slot                    ; another block
        until 214
        jp research
m1a:    slot
        ld a,2
        ld (mode),a
        xor a
        ld (msg),a
        ld hl,(themeat)         ; each block has other colours
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (theme),hl
        ld (themeat),de
        ld hl,WIPE
        ld (wipeat),hl
        slot
        ld a,(brows)
        or a
        jr z,m1b
        ld a,(btill)
        ld (till),a
        until 214
        jp e3
m1b:    until 214
        jp e3
m1no:   exx                     ; or is it dead?
        ld a,l
        exx
        and 7Fh
        jr nz,m1w
        slot
        until 214
        jp research
m1w:    until 214
        jp e1
; mode 2: the bytes of our block
m2:     inc a
        ld (signal),a
        ld a,iyl
        or a
        jr z,m2s
        ld e,a
        ld d,0
        xor a
        ld (stall),a
        ld hl,(acc)             ; one more window is lit for every so many bytes
        sbc hl,de
        jr nc,m2b
        slot
        ld de,(perwin)
        add hl,de
        ld (acc),hl
        ld hl,(window)
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (window),hl
        ld (cell),de
        until 214
        jp m2c
m2b:    slot
        ld (acc),hl
        until 214
        jp m2c
m2s:    ld hl,stall
        inc (hl)
        ld a,(hl)
        cp 9
        jr c,m2t
        slot
        ld a,1                  ; the tape has stopped
        ld (msg),a
        until 214
        jp research
m2t:    slot
        until 224
m2c:    slot
        ld hl,(btab)            ; no more bars at the end of the last block
        ld a,(hl)
        or a
        jr nz,m2d
        ld a,(left+1)
        cp 3
        jr nc,m2e
        xor a
        ld (signal),a
        until 158
        jr m2g
m2d:    until 158
        jr m2g
m2e:    until 170
m2g:    ld hl,(left)
        ld a,h
        or l
        jp nz,m2h
        slot
        ld a,ixh
        or a
        jr nz,m2x
        ld hl,(btab)            ; it is complete: what is next?
        ld de,bflag
        ldi
        ldi
        ldi
        ldi
        ldi
        ldi
        ldi
        ldi
        slot
        ldi
        ld (btab),hl
        ld hl,LEADER
        ld (theme),hl
        ld hl,WIPE
        ld (wipeat),hl
        slot
        ld a,1
        ld (again),a
        ld a,(bflag)
        or a
        jr nz,m2j
        inc a
        ld (ended),a
        until 214
        jp e6
m2j:    until 214
        jp e6
m2h:    until 214
        jp e3
m2x:    ld a,1                  ; spoiled: say so and wait for it to come again
        ld (again),a
        ld (msg),a
        until 214
        jp e4
research: slot
        ld a,1
        ld (again),a
        until 214
        jp e3
e1:     slot
        until 224
e2:     slot
        until 224
e3:     slot
        until 224
e4:     slot
        until 224
e5:     slot
        until 224
e6:     slot
        until 224
e7:     slot
        ld a,(again)
        or a
        jr z,re1
        xor a                   ; back to the search for a leader
        ld (again),a
        ld (mode),a
        ld (good),a
        ld (stall),a
        ld hl,(quiet0)
        ld (quiet),hl
        ld hl,0
        ld (dest),hl
        ld ixl,1
        ld iyl,0
        exx
        ld l,SEARCH
        done
re1:    exx
        done

; ---------------------------------------------------------------- below the picture: here time need not be exact
soft:   clock 0
        pop af
        out (0FEh),a
        in a,(0FEh)
        clock 0
        ld (de),a
        inc e
        ld sp,SOFTSTK
        exx
; The bars go one level further, if all of them have been painted: a new edge at the horizon, an old one gone.
        ld a,(done)
        or a
        jr z,fe0
        xor a
        ld (done),a
        ld a,(subs+1)
        inc a
        ld (subs+1),a
        ld c,a
        ld a,(tail)
        ld l,a
        ld h,EDGES/256
        ld a,(hl)
        sub c
        cp KMIN
        jr nc,fe1
        inc l
        ld a,l
        ld (tail),a
        ld a,(tstate)
        cpl
        ld (tstate),a
fe1:    hearit
        ld hl,wcount
        dec (hl)
        jp nz,fe6
        ld a,(newest)
        or a
        jr nz,fe4
        ld a,(signal)
        or a
        jr nz,fe2
        ld (hl),1               ; silence: no bars
        jr fe6
fe0:    hearit
        until 200
        hearit
        until 200
        jr fe9
fe2:    dec a
        ld a,WLEADER
        jr z,fe3
        ld a,(sung)
        or a
        ld a,(note)
        jr nz,fe3
        ld a,(FIFO)             ; a bit that has just been loaded
        rra
        ld a,WZERO
        jr nc,fe3
        ld a,WONE
fe3:    ld (width),a
fe4:    hearit
        ld a,(width)
        ld (wcount),a
        ld a,(newest)
        cpl
        ld (newest),a
        ld h,EDGES/256
        ld a,(head)
        ld l,a
        ld a,c
        add a,KMAX
        ld (hl),a
        inc l
        ld a,l
        ld (head),a
        jr fe7
fe6:    hearit
        until 120
fe7:    ld a,(head)
        ld l,a
        ld h,EDGES/256
        ld (hl),c
        dec (hl)
        ld a,(tail)
        ld l,a
        ld (edge),hl
        ld a,(tstate)
        ld (estate),a
fe9:    hearit
; new colours, one row in each frame
        ld hl,nopaint
        ld (paint),hl
        ld hl,(wipeat)
        ld a,(hl)
        or a
        jr z,wi9
        ld c,a                  ; the row, 1..36
        inc hl
        ld a,(hl)
        inc hl
        ld (wipeat),hl
        or a                    ; the level that paints it, or 0
        jr z,wi1
        ld l,a
        ld h,PTRLO/256
        ld e,(hl)
        inc h
        ld d,(hl)
        ld (painter),de
        ld hl,dopaint
        ld (paint),hl
wi1:    hearit
        ld a,c
        ld hl,(theme)
        ld e,a
        ld d,0
        add hl,de
        dec hl
        ld a,(hl)
        ld (colour),a
        and 7
        ld e,a
        ld a,(hl)
        rrca
        rrca
        rrca
        and 7
        ld (newxor),a
        xor e
        ld (newand),a
        hearit
        ld l,c
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,BOP-16
        add hl,de
        jr wi8
wi9:    hearit
        until 200
        hearit
        until 100
        ld hl,BOP+576
wi8:    ld (bopat),hl
        hearit
        ld hl,msgi              ; the message, one cell in each frame
        ld a,(hl)
        inc a
        cp MSGLEN
        jr c,ms1
        xor a
ms1:    ld (hl),a
        add a,MSGATT mod 256
        ld l,a
        ld h,MSGATT/256
        ld a,(msg)
        or a
        jr z,ms2
        ld a,42h
ms2:    ld (hl),a
        ld a,(ended)
        or a
        jp nz,leave
        hearit
        stop
        ld a,(quiet)            ; nothing is heard: now and then a loop like that of the ROM, for emulators that start
        and 1Fh                 ; and stop their tape by themselves
        cp 8
        jr nz,so2
        ld b,14
so1:    in a,(0FEh)
        djnz so1
so2:    exx
        ei
        halt

; the next block; Z: there is none
nextblock: ld hl,(btab)
        ld de,bflag
        ld bc,9
        ldir
        ld (btab),hl
        ld a,(bflag)
        or a
        ret

kstart: di
        ld sp,SOFTSTK
        ld hl,RING
        ld de,RING+1
        ld bc,255
        ld (hl),0
        ldir
        ld hl,irqs
        ld a,0C3h
        ld (IRQ),a
        ld (IRQ+1),hl
        ld b,60                 ; emulators start their tape when they see a loop like this
ks1:    in a,(0FEh)
        and 40h
        djnz ks1
        ei
border: in a,(0FEh)             ; the tape in the border, until the interrupt comes
        rla
        rla
        sbc a,a
        and 7
        xor 2
        out (0FEh),a
        jr border
irqs:   di
        ld a,31h                ; ld sp,SCHED
        ld hl,SCHED
        ld (IRQ),a
        ld (IRQ+1),hl
        ld a,10h
        ld bc,7FFDh
        out (c),a
        ld bc,RING
        ld de,RING+LAG
        ld h,DFA/256
        ld ix,1
        ld iy,FIFO
        exx
        ld hl,(quiet0)
        ld (quiet),hl
        xor a
        ld (mode),a
        exx
        ld l,SEARCH
        ld sp,SOFTSTK
        ei
        jr border

; Ten seconds without a sound. Perhaps this is an emulator that knows only the ROM's tape routine: ask that one.
byrom:  stop
        ld sp,SOFTSTK
        ld bc,7FFDh
        ld a,(page)
        out (c),a
        ld ix,(bload)
        ld de,(blen)
        ld a,(bflag)
        scf
        inc d
        ex af,af'
        dec d
        ld a,0Fh
        out (0FEh),a
        call 0562h
        di
        jr nc,byrom
        xor a
        out (0FEh),a
        call nextblock
        jr z,leave
        ld hl,400               ; from now on it is asked sooner
        ld (quiet0),hl
        jp kstart

leave:  stop
        di                      ; the game is here. While it is unpacked the music goes on
        ld a,0C3h
        ld (IRQ),a
        ld hl,play
        ld (IRQ+1),hl
        jp HOME

play:   push af
        push bc
        push de
        push hl
        ld hl,(mpos)
        ld c,0FDh
        ayreg 0
        ayreg 1
        ayreg 6
        ayreg 7
        ayreg 8
        ld (mpos),hl
        ld hl,(mpos+2)
        ayreg 2
        ayreg 3
        ayreg 9
        ld (mpos+2),hl
        ld hl,(mpos+4)
        ayreg 4
        ayreg 5
        ayreg 10
        ld (mpos+4),hl
        ld hl,mcount
        dec (hl)
        call z,musrow
        pop hl
        pop de
        pop bc
        pop af
        ei
        ret

musrow: ld (hl),6               ; the next row of each channel
        ld hl,morder
        inc (hl)                ; (after 256 rows it begins again)
        ld hl,(morder)
        ld de,mpos
        call musr1
        call musr1
musr1:  ld a,(hl)
        inc h
        ld (de),a
        inc de
        ld a,(hl)
        inc h
        ld (de),a
        inc de
        ret

; ---------------------------------------------------------------- what is known
mode:   db 0
signal: db 0
good:   db 0
quiet:  dw 0
quiet0: dw 0
nowhere: db 0,0,0,0
        dw nowhere
stall:  db 0
ended:  db 0
bflag:  db 0
page:   db 0
bload:  dw 0
blen:   dw 0
btill:  db 0
bsong:  db 0
brows:  db 0
till:   db 0
begun:  db 0
sung:   db 0
note:   db 0
btab:   dw 0
dest:   dw 0
left:   dw 0
acc:    dw 0
again:  db 0
msg:    db 0
msgi:   db 0
cell:   dw 0
perwin: dw 0
window: dw WINDOWS
edge:   dw EDGES
estate: db TSTATE
tail:   db 0
tstate: db TSTATE
head:   db NEDGES
newest: db 255
wcount: db 1
width:  db 5
done:   db 1
paint:  dw nopaint
painter: dw 0
colour: db 0
newand: db 0
newxor: db 0
bopat:  dw BOP
bopnow: dw 0
wipeat: dw WIPE
theme:  dw LEADER
themeat: dw THEME0
mpos:   dw SILENT,SILENT+2,SILENT+2
mcount: db 1
morder: dw TUNE+255
goodrest: db 0,1,1,1,0,1,0,0,0,1
PLAN:   dw bytes0
        db 1,0
        dw bytes
        db 7,0
        dw bytes1
        db 1,0
        dw bars0
        db 1,0
        dw 0
        db 52,1
        dw bars1
        db 1,0
        dw ay0
        db 1,0
        dw ay1
        db 1,0
        dw ay2
        db 1,0
        dw ay3
        db 1,0
        dw ay4
        db 1,0
        rept 8
        dw line
        db 1,0
        dw line1
        db 1,0
        endm
        dw hear
        db 155,0
        dw listen
        db 8,2
        dw beat
        db 1,0
        dw rows
        db 5,2
        dw bars0
        db 1,0
        dw 0
        db 48,1
        dw soft
        db 1,0
        dw 0
        db 0
        include "showdata.asm"
Z_DFA:  incbin "z_dfa.bin"
Z_TUNE: incbin "z_tune.bin"
once:                           ; the rest is needed only at the beginning; then lists and tables go there
Z_PIC:  incbin "z_pic.bin"
Z_LM:   incbin "z_lm.bin"
Z_ON:   incbin "z_on.bin"
finish:
        end start
