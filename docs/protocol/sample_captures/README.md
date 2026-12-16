# Sample captures

Store **anonymised** captures of real indicator output here. They become the test fixtures
that prove the decoder against the real Rover 5 (P-10). Never include competitor data.

## Capture sheet (copy one per session)

| Field | Value |
|---|---|
| Date / time (UTC) | |
| Indicator model and firmware (`u` parameter) | Rover 5 / |
| Scale capacity, `E` (verification interval) | |
| Adapter model | |
| Serial port | |
| `ot` / `b` / `dA` settings | Cont / ___ / ___ |
| Load condition | empty / stable known mass / motion / ... |
| Raw capture file | `serial_YYYYMMDDTHHMMSSZ.log` |
| Expected (display) | |
| Observed (decoded) | |
| Notes | |

Create captures with:

```bash
jjws-serial-monitor --port /dev/ttyUSB0 --baud 9600 --log-dir docs/protocol/sample_captures
```

The root `.gitignore` ignores `*.log`; once a capture is reviewed and anonymised, rename it
(e.g. `stable_75kg.capture.txt`) so it can be committed on purpose.
