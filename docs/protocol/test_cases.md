# Serial protocol test cases

| ID | Input/condition | Expected result |
|---|---|---|
| P-01 | Valid 14-byte frame | Decode all fields |
| P-02 | Frame split across reads | Buffer and decode after completion |
| P-03 | Two frames in one read | Decode both |
| P-04 | Noise before `>` | Discard noise and recover |
| P-05 | Invalid status | Reject candidate |
| P-06 | Invalid weight type | Reject candidate |
| P-07 | Invalid CR/LF | Reject candidate |
| P-08 | Invalid numeric field | Reject candidate |
| P-09 | Truncated frame | Wait for more bytes |
| P-10 | Real indicator output | Compare raw bytes and decoded fields with manual/display |

The first nine cases can be automated with synthetic data. P-10 requires the actual Rover 5 and verified wiring.
