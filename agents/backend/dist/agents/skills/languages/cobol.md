## COBOL source code rules

### Reading a .cbl file

COBOL programs are always divided into four divisions in this exact order:

1. **IDENTIFICATION DIVISION** — program metadata: PROGRAM-ID (the program's name), AUTHOR, DATE-WRITTEN. The PROGRAM-ID tells you the program's purpose.
2. **ENVIRONMENT DIVISION** — system configuration: INPUT-OUTPUT SECTION and FILE-CONTROL clauses define every file the program reads or writes, including the physical filename, organisation (SEQUENTIAL, INDEXED, RELATIVE), and access mode.
3. **DATA DIVISION** — all data structures:
   - FILE SECTION: record layouts for each file declared in ENVIRONMENT DIVISION.
   - WORKING-STORAGE SECTION: all intermediate variables, counters, flags, and constants used during execution.
   - LINKAGE SECTION (if present): parameters passed in from a calling program via CALL.
4. **PROCEDURE DIVISION** — all executable logic, organised into named paragraphs. Read each paragraph in call order (follow PERFORM statements) to trace the full business logic flow.

### Mapping COBOL constructs to the target language

| COBOL construct | Target equivalent |
|---|---|
| Paragraph | Function or method |
| PERFORM \<para\> | Function call |
| PERFORM \<para\> UNTIL \<cond\> | while loop |
| PERFORM \<para\> VARYING \<var\> FROM \<n\> BY \<step\> UNTIL \<cond\> | for loop |
| MOVE \<a\> TO \<b\> | Variable assignment: b = a |
| COMPUTE \<var\> = \<expr\> | Arithmetic assignment |
| IF \<cond\> ... ELSE ... END-IF | if/else |
| EVALUATE \<var\> WHEN \<val\> | switch/match or if-elif chain |
| CALL '\<program\>' USING \<params\> | Function call (look up the called program in the workspace) |
| OPEN INPUT/OUTPUT \<file\> | Open file handle |
| READ \<file\> INTO \<record\> | Read next line/record from file |
| WRITE \<record\> | Write record to file |
| CLOSE \<file\> | Close file handle |
| STOP RUN | return / sys.exit(0) |

### PIC clause type mapping

| PIC clause | Meaning | Target type |
|---|---|---|
| PIC 9(n) | Unsigned integer, n digits | int |
| PIC S9(n) | Signed integer | int |
| PIC 9(n)V9(m) | Fixed-point decimal | Decimal / float |
| PIC X(n) | Alphanumeric string, n chars | str (padded to n chars if needed) |
| PIC A(n) | Alphabetic string | str |
| 88-level condition | Named boolean flag | Named constant / Enum member |

### Special patterns

- **88-level conditions**: `88 IS-VALID VALUE 'Y'.` means a boolean test on the parent field. Convert to a named constant or enum value and replace `IF IS-VALID` with `if field == IsValid.YES`.
- **Copybooks (COPY \<name\>)**: equivalent to an include/import. Search for `<name>.cpy` in the workspace and inline the definitions.
- **REDEFINES**: two different views of the same memory. Convert to a union type or separate the two interpretations into distinct fields with a comment.
- **COMP / COMP-3 / BINARY**: storage format hints only. Map to the closest numeric type in the target language; the format suffix does not affect the value.
- **Numeric PICTURE with implied decimal (V)**: the V is not stored — it just marks the decimal point position. In the target language, divide by 10^m when displaying or computing where m is the number of digits after V.
