"""ILCE-7R 3.40 per-capture exposure metadata correction, confined to EXIF routines."""
import hashlib
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB

BASE_SHA = '394045175d02ae68cd023f348976f7503d8fa406560813a446c1fb0806431fd2'
ENTRY = 0x56c9f8
INIT = 0x578dc4
BODY = 0x578de0
JOIN = 0x578e48
DIV = 0x1c118
DIVMOD = 0x1c374
NATIVE_FORMAT = 0x58752e

def asm(text, addr):
    code, _ = Ks(KS_ARCH_ARM, KS_MODE_THUMB).asm(text, addr)
    return bytes(code)

def replace(image):
    if hashlib.sha256(image).hexdigest() != BASE_SHA:
        raise ValueError("Expected the complete 3.40 AV image")
    out = bytearray(image)
    def put(start, end, code):
        if len(code) > end-start:
            raise ValueError(f"{start:x} needs {len(code)} bytes, has {end-start}")
        assert len(code)%2 == 0
        out[start:end] = code + bytes.fromhex("00bf")*((end-start-len(code))//2)

    # Keep the stock entry ABI, validation flag, and native fallback intact.
    # BODY returns through the same frame-local destination as the unmodified entry.
    entry = asm(f"""
        ldrb.w r3, [r1, #0x432]
        cbnz r3, active
        bx lr
    active:
        b.w #{BODY:#x}
    """,ENTRY)
    put(ENTRY, ENTRY+12, entry)
    fallback = asm(f"""
        mov r0,r6
        adds r1,r4,#4
        add.w r2,r4,#8
        pop.w {{r3,r4,r5,r6,r7,lr}}
        b.w #{NATIVE_FORMAT:#x}
    """,ENTRY+12)
    put(ENTRY+12, ENTRY+0x20, fallback)
    # Express the existing 47 stores to ordinary metadata RAM as a counted loop.
    # At JOIN r0, r4 and r3, the stack, and all other GPRs match the original.
    init = asm(f"""
        mov.w r3, #-1
        push {{r4, lr}}
        add.w r4, r0, #0xbc
    next_word:
        str r3, [r0], #4
        cmp r0, r4
        bne next_word
        sub.w r4, r0, #0xbc
        mov r0, r4
        b #{JOIN:#x}
    """,INIT)
    put(INIT,BODY,init)
    # Hardware counts the final segment in 32-us ticks. Preceding full segments
    # already contribute whole seconds in the factory aggregate. Validate that
    # subtraction recovers whole seconds before accepting the two frame fields.
    # For a valid short segment, retain its subsecond ticks instead of the
    # factory's fixed 1/10 second. Use Sony whole-second precision above 1 s.
    body = asm(f"""
        push {{r3,r4,r5,r6,r7,lr}}
        mov r4, r0
        ldr.w r5, [r1, #0x420]
        ldr.w r6, [r1, #0x41c]
        cbz r5, legacy
        mov r0, r5
        movs r1, #31
        bl #{DIV:#x}
        cmp r6, #100
        bne full_segments
        cmp r0, #100
        bls first_segment
    full_segments:
        subs r7, r6, r0
        blo legacy
        mov r0, r7
        mov.w r1, #1000
        bl #{DIVMOD:#x}
        cbnz r1, legacy
        mov r7,r0
        b final_segment
    first_segment:
        movs r7,#0
    final_segment:
        movw r1, #31250
        cmp r7,#0
        bne seconds
        cmp r5,r1
        blo store
    seconds:
        mov r0,r5
        bl #{DIV:#x}
        movw r1,#31250
        mls r5,r1,r0,r5
        adds r0,r7,r0
        cmp.w r5,r1,lsr #1
        it hs
        addhs r0,#1
        mov r5,r0
        movs r1,#1
    store:
        strd r5,r1,[r4,#4]
        pop {{r3,r4,r5,r6,r7,pc}}
    legacy:
        b.w #{ENTRY+12:#x}
    """,BODY)
    put(BODY,JOIN,body)
    return bytes(out)
