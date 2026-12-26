# Coder spec template (z.ai and Mistral)

Use one filled-in copy per call. z.ai allows 20 calls per day, so bundle all files of a task into ONE spec. Never put client data, captures, binaries, keys, tokens or passwords in a spec: these two sites only write code.

## 1. Goal
One or two sentences: what the code must do and who calls it.

## 2. Files to write
List every file with its exact relative path (no leading slash, no .., letters digits . _ - / only).
Example: tool/main.py, tool/util.py, tool/test_util.py

## 3. Interfaces
For each file: public function or class signatures, argument types, return values, errors raised.

## 4. Constraints
- Language and version (for example Python 3.13, standard library only).
- Small files, single-responsibility functions, docstring on every public function.
- No placeholders, no TODO, no "rest unchanged": every file is complete and drop-in.
- Include a --selftest or unit tests that run without network or root.
- Listeners (if any) bind to 127.0.0.1 only.

## 5. Output format (follow exactly)
Reply with exactly TWO fenced code blocks. Block 1 holds all files. For each file write:
- a header line: two at signs, the word FILE, a space, then the path
- the full file content
- a closing line: two at signs, then the word END
No text between files inside block 1. Block 2 is a short report in its own fenced code block: line 1 is the reply marker, written as @ @REPLY (remove the space), then at most 3 plain lines saying what was built, the file names and the selftest command, then the closing line @ @END (remove the space). Never put code in block 2. Put all notes in block 2 only.
In this template a space is shown between the two at signs, like "@ @FILE tool/main.py" and "@ @END". Remove that space when you write them.

Example of one file in the block:
@ @FILE tool/main.py
print("hello")
@ @END

## 6. Where files land (automatic, you do nothing)
z.ai files are saved under specialists/zai/ and Mistral files under specialists/mistral/, using the path you wrote. An existing file is kept as NAME.bak-STAMP. Absolute paths and .. are refused, so use plain relative paths.

## 7. Acceptance
How the builder will verify: the command to run, the expected output, the files that must exist.
