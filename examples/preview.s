; ARM assembler preview (requires an ASM grammar in VS Code)
        AREA    Demo, CODE, READONLY
        EXPORT  entry
entry
        MOV     R0, #42
        ADD     R1, R0, #1
        VLDR    S0, [R2]
        DCB     "Hello", 'A', 0
        B       entry
        END
