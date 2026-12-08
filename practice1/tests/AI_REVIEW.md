
# AI Code Review – Seminar 1: Build your own JPEG

## 1. AI prompts used

### Code review prompt

> Review my Python code for Seminar 1 (Build your own JPEG). Identify potential bugs, edge cases, code quality issues and inefficiencies. Prioritize actual problems over stylistic preferences and explain why each suggestion matters.

### Unit testing prompt

> Generate three unit tests using pytest for my Python implementation. Test representative functions, check their correctness and explain what each test verifies.

## 2. Code review findings

After reviewing the implementation, the AI identified the following potential improvements:

- **Script structure:** The exercise code runs directly when the file is executed or imported. This makes it difficult to import individual classes for unit testing.
- **Huffman coding:** Empty inputs and sequences containing only one unique symbol are not properly handled.
- **Input validation:** Several functions assume that the inputs have the correct dimensions and format without explicitly validating them.

## 3. Unit tests

Three unit tests were selected to check the correctness of representative functions:

| Test | Function | Purpose |
|---|---|---|
| Test 1 | Zigzag and inverse zigzag | Check that an 8×8 matrix can be converted into a zigzag sequence and reconstructed correctly. |
| Test 2 | RLE encoding and decoding | Verify that a sequence can be encoded and decoded without losing information. |
| Test 3 | DCT encoding and decoding | Verify that an 8×8 block can be transformed and reconstructed with negligible numerical error. |

The tests were implemented using pytest and executed successfully. All three tests passed.

## 4. Evaluation of AI suggestions

| AI suggestion | Decision | Reason |
|---|---|---|
| Prevent exercise code from executing when the file is imported | Rejected for this seminar | The script is designed to execute the exercises sequentially. Changing its structure was not necessary for the current implementation. |
| Handle empty input in Huffman coding | Rejected | This edge case was outside the scope of the seminar's main compression workflow. |
| Handle sequences containing only one unique Huffman symbol | Rejected | Additional edge-case handling was not necessary for the demonstration of Huffman coding in this seminar. |

## 5. Final reflection

The AI review helped identify potential edge cases and improvements in the implementation. However, not every suggestion was implemented, since some were beyond the scope of the seminar. The three selected tests focus on verifying the correctness of the main functions through reconstruction and comparison with the original input. All three tests passed, confirming the expected behaviour of the tested functions. The AI suggestions were evaluated critically rather than accepted automatically.
