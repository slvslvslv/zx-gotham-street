; The loader of the +3's disk. BASIC loads it and calls it; it reads the packed game through +3DOS, a piece at a time.
; After each piece the bars from the tape's show move on (show.py): here they show the bytes that have just been read.
; +3DOS works in page 7, so that page, the screen's bank and bank 2 come last. resident.asm unpacks them, as from tape.
;
; 4000 screen   5B00 the system's variables, +3DOS and its interrupts need them   START this   MASK where bars may be seen
; BITS, FLIP the bars   HOME resident.asm   8000 packed pages   LM the level of each byte of the screen
        include "disktab.asm"
BANKM   equ 5B5Ch
DOS_OPEN equ 0106h
DOS_CLOSE equ 0109h
DOS_ABANDON equ 010Ch
DOS_READ equ 0112h
DOS_SEEK equ 0136h
DOS_1346 equ 013Fh
DOS_MESSAGE equ 014Eh
MOTOR_OFF equ 019Ch
FLIP    equ BITS+256            ; (the page after BITS)

        org START
        di
        ld sp,START
        xor a
        out (0FEh),a
        ld hl,blobs             ; what is packed goes out of the way
        ld de,8000h
        ld bc,BLOBLEN
        ldir
        ld hl,B_RES
        ld de,HOME
        ld bc,RESLEN
        ldir
        ld hl,B_PIC
        ld de,4000h
        call UNPACK
        ld hl,B_MASK
        ld de,MASK
        call UNPACK
        ld hl,B_LM              ; the levels: each line less the one above
        ld de,LM
        call UNPACK
        ld hl,LM
        ld de,LM+32
        ld bc,LMLEN-32
undo:   ld a,(de)
        add a,(hl)
        ld (de),a
        inc hl
        inc de
        dec bc
        ld a,b
        or c
        jr nz,undo
        ld hl,BITS              ; no bars yet
        ld de,BITS+1
        ld bc,511
        ld (hl),a
        ldir

        call dos
        xor a                   ; no questions from +3DOS, we have our own
        call DOS_MESSAGE
        ld de,0                 ; no cache and no RAM disk: the pages are ours
        ld hl,0
        call DOS_1346
        call open
        call nc,again

block:  ld hl,(list)            ; the next block: length, where to, page to unpack it to
        ld de,left
        ld bc,5
        ldir
        ld (list),hl
        ld hl,(left)
        ld a,h
        or l
        jr z,ready
        ld a,(page)
        rla                     ; bit 7: this one comes where the show is; bit 6: the show is over
        jr nc,bl1
        rla
        call nc,hush
bl1:
        ld hl,(to)
        ld (from),hl
piece:  ld hl,(left)
        ld de,PIECE
        or a
        sbc hl,de
        jr nc,pi1
        add hl,de
        ex de,hl
        ld hl,0
pi1:    ld (left),hl
        ld (size),de
        call read
        call show
        ld de,(size)
        ld hl,(to)
        add hl,de
        ld (to),hl
        ld hl,(place)
        add hl,de
        ld (place),hl
        ld hl,(left)
        ld a,h
        or l
        jr nz,piece
        ld a,(page)
        and 3Fh
        jr z,block
        di
        ld bc,7FFDh
        out (c),a
        ld hl,(from)
        ld de,0C000h
        call UNPACK
        call dos
        jr block

ready:  ld b,0
        call DOS_CLOSE
        call MOTOR_OFF
        di
        ld a,4                  ; the 48K ROM, no motor
        ld bc,1FFDh
        out (c),a
        ld sp,8000h
        ld iy,STEPS
        jp STEP

dos:    ld a,7                  ; page 7 and the ROM with +3DOS
        ld (BANKM),a
        ld bc,7FFDh
        out (c),a
        ei
        ret

open:   ld hl,name
        ld bc,1                 ; file 0, only for reading
        ld de,2                 ; it must be there, and there is no header
        jp DOS_OPEN

read:   ld hl,(to)
        ld de,(size)
        ld bc,0
        call DOS_READ
        ld a,0
        jr c,word               ; no more message
        call again
        jr read

; The disk can't be read: say so, open the file once more, and go on from the same place.
again:  ld a,42h
        call word
        ld b,0
        call DOS_ABANDON
        call dos
        ld b,50
ag1:    halt
        djnz ag1
        call open
        jr nc,again
        ld hl,(place)
        ld e,0
        ld b,e
        call DOS_SEEK
        jr nc,again
        ret

word:   ld hl,MSGATT            ; the message, in colour A
        ld b,MSGLEN
wo1:    ld (hl),a
        inc hl
        djnz wo1
        ret

; ---------------------------------------------------------------- one step of the show
show:   ld hl,(owed)            ; a window for so many bytes
        ld de,(size)
        add hl,de
sh1:    ld de,PERWIN
        or a
        sbc hl,de
        jr c,sh2
        push hl
        ld hl,(window)
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (window),hl
        ld a,YELLOW
        ld (de),a
        pop hl
        jr sh1
sh2:    add hl,de
        ld (owed),hl
        ld a,(page)
        rla
        ret c                   ; the bars are gone
        di

        ld hl,BITS+KTOP         ; what comes up at the horizon: for a 0 four levels of bar and four without, for a 1 eight
        ld b,STRIDE
        ld de,(to)
sh3:    ld a,(run)
        or a
        jr nz,sh5
        ld a,(bar)
        cpl
        ld (bar),a
        or a
        ld a,(wide)
        jr z,sh5                ; the second half is as long as the first
        ld a,(de)
        ld c,a
        inc de
        ld a,(mixed)            ; one bit of each byte
        xor c
        rrca
        ld a,4
        jr nc,sh4
        add a,a
sh4:    ld (wide),a
sh5:    dec a
        ld (run),a
        ld a,(bar)
        ld (hl),a
        inc l
        djnz sh3
        ld a,(mixed)
        cpl
        ld (mixed),a

        ld hl,BITS+KMIN         ; all bars move on; FLIP: which levels change
        ld de,BITS+KMIN+STRIDE
        ld b,KTOP-KMIN
sh6:    ld a,(de)
        ld c,a
        xor (hl)
        ld (hl),c
        inc h
        ld (hl),a
        dec h
        inc l
        inc e
        djnz sh6

        ld b,3                  ; new colours spread from the horizon, up and down
sh7:    push bc
        ld a,(ring)
        ld c,a
        ld a,HORIZON
        sub c
        call nc,paint
        ld a,(ring)
        add a,HORIZON+1
        cp 24
        call c,paint
        ld hl,ring
        inc (hl)
        ld a,(hl)
        cp HORIZON+1
        jr c,sh8
        ld (hl),0
        ld hl,(theme)
        ld de,24
        add hl,de
        ld a,(hl)
        inc a
        jr nz,sh9
        ld hl,themes
sh9:    ld (theme),hl
sh8:    pop bc
        djnz sh7
        call draw
        ei
        ret

; The show is over: no bars, a white moon in a black sky.
hush:   di
        ld hl,BITS
        ld de,FLIP
        ld bc,256
        ldir
        call draw
        ld hl,silent
        ld (theme),hl
        ld a,23
hu1:    push af
        call paint
        pop af
        dec a
        jp p,hu1
        ei
        ret

; The colours of row A, wherever the bars can be seen.
paint:  ld c,a
        ld b,0
        ld hl,(theme)
        add hl,bc
        ld b,(hl)               ; the colour
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ex de,hl
        ld hl,LM+6144
        add hl,de
        ld a,d
        or 58h
        ld d,a
        ld c,32
pa1:    ld a,(hl)
        or a
        jr z,pa2
        ld a,b
        ld (de),a
pa2:    inc hl
        inc e
        dec c
        jr nz,pa1
        ret

; Turn over what has changed. SP goes through the levels; the other registers: HL the screen, DE the mask.
flip:   macro
        ld a,(hl)               ; does this level change?
        exx
        ex de,hl
        and (hl)
        ex de,hl
        xor (hl)
        ld (hl),a
        inc e
        inc l
        endm

lines:  macro how
        local li1,li2,li3
li1:    ld a,h
        if how
        ld de,full
        else
        add a,MASK/256-40h
        ld d,a
        ld e,l
        endif
        ld b,16
li2:    exx
        pop bc
        ld l,c
        flip
        exx
        ld l,b
        flip
        djnz li2
        ld a,l                  ; down a line
        sub 32
        ld l,a
        inc h
        ld a,h
        and 7
        jr nz,li3
        ld a,l
        add a,32
        ld l,a
        jr c,li3
        ld a,h
        sub 8
        ld h,a
li3:    exx
        dec e
        exx
        jp nz,li1
        endm

draw:   ld (drsp+1),sp
        ld sp,LM
        ld h,FLIP/256
        ld e,128                ; lines
        exx
        ld hl,4000h
        lines 0
        ld sp,LM+32*SHORE       ; the water has no holes
        ld hl,SHOREAT
        exx
        ld e,192-SHORE
        exx
        lines 1
        exx
drsp:   ld sp,0
        ret

list:   dw blocks
window: dw windows
theme:  dw themes
place:  dw 0                    ; in the file
owed:   dw 0
from:   dw 0
size:   dw 0
left:   dw 0                    ; these three as in the list
to:     dw 0
page:   db 0
ring:   db 0
run:    db 0
bar:    db 0
wide:   db 4
mixed:  db 0
name:   db "A:GOTHAM.DAT",0FFh
        include "diskdata.asm"  ; blocks, windows, themes, silent, full
blobs:
        end START
