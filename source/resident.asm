; The last part of the loading: the show is over, all blocks of the tape are in the memory. This unpacks them. It lies
; above everything the game brings along, and goes through a list of steps, eight bytes each:
;       what to do, page, from, to, and one more number
        include "tapetab.asm"
        org HOME
        ld sp,8000h
        ld iy,0                 ; the list for this computer comes in here
        ei                      ; (the music)
step:   ld a,(iy+1)
        ld bc,7FFDh
        out (c),a
        ld l,(iy+2)
        ld h,(iy+3)
        ld e,(iy+4)
        ld d,(iy+5)
        ld a,(iy+0)
        dec a
        jr z,copy
        dec a
        jr z,open
        dec a
        jr z,dark
        dec a
        jp nz,8000h             ; the game
        ld (0FFFCh),hl          ; 4: the last four bytes of a page
        ld (0FFFEh),de
        jr done
copy:   ld c,(iy+6)             ; 1: so many bytes
        ld b,(iy+7)
        ldir
        jr done
open:   call unpack             ; 2: what squeeze.py packed; the number is where corrections stand then
        ld l,(iy+6)
        ld h,(iy+7)
        ld a,h
        or a
        call nz,correct
        jr done
dark:   di                      ; 3: from here on the screen and the music are in the way
        ld hl,5800h
        ld de,5801h
        ld bc,767
        ld (hl),0
        ldir
        ld l,b                  ; 0
        ld a,8
quiet:  ld b,0FFh
        ld c,0FDh
        out (c),a
        ld b,0BFh
        ld c,0FDh
        out (c),l
        inc a
        cp 11
        jr nz,quiet
done:   ld bc,8
        add iy,bc
        jr step

; Corrections turn one version of the game into the other. HL = a page, then address, number of bytes and the bytes, again
; and again until an address below 100h; then the next page, or 0.
correct:
        ld a,(hl)
        inc hl
        or a
        ret z
        ld bc,7FFDh
        out (c),a
co1:    ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        inc d
        dec d
        jr z,correct
        ld b,0
        ld c,(hl)
        inc hl
        ldir
        jr co1

; HL = what squeeze.py packed, DE = where to
unpack: ld a,80h                ; no bits yet
lits:   call gamma
        ldir
        call bit1
        jr c,newd
        call gamma              ; again from the same distance
        jr again
newd:   call gamma
        dec bc
        inc b
        dec b
        ret nz                  ; the end
        ld b,c
        ld c,(hl)
        inc hl
        ld (dist+1),bc
        call gamma
        inc bc
again:  push hl
        push de
dist:   ld hl,0                 ; the distance less one
        ex de,hl
        scf
        sbc hl,de
        pop de
        ldir
        pop hl
        call bit1
        jr c,newd
        jr lits

gamma:  ld bc,1
ga1:    call bit1
        ret nc
        call bit1
        rl c
        rl b
        jr ga1

bit1:   add a,a
        ret nz
        ld a,(hl)
        inc hl
        rla
        ret

        include "tables.asm"
