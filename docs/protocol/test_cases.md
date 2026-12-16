# Serial protocol test cases

`Auto` rows are automated in `tests/`. `HW` rows need the real indicator and are run through
`tests/acceptance` (opt-in) or by hand. Record evidence in `sample_captures/`.

| ID | Input / condition | Expected result | Automated by |
|---|---|---|---|
| P-01 | Valid 14-byte frame | All fields decoded; exact `Decimal` | `test_decodes_valid_frame_with_exact_decimal` |
| P-02 | Frame split across reads | Buffered, decoded when complete | `test_fragmented_frame_is_buffered_across_calls`, `test_byte_by_byte_feed_yields_exactly_one_frame` |
| P-03 | Two frames in one read | Both decoded, in order | `test_several_frames_in_one_chunk_keep_their_order` |
| P-04 | Noise before `>` | Noise discarded and counted | `test_noise_before_frame_is_discarded` |
| P-05 | Invalid status | Candidate rejected | `test_rejects_damaged_structure` |
| P-06 | Invalid weight type | Candidate rejected | `test_rejects_damaged_structure` |
| P-07 | Invalid CR/LF | Candidate rejected | `test_rejects_damaged_structure` |
| P-08 | Invalid numeric field (`1e5`, `1_000`, `NaN`, ...) | Candidate rejected | `test_rejects_anything_that_is_not_plain_decimal_notation` |
| P-09 | Truncated frame | Wait for more bytes | `test_fragmented_frame_is_buffered_across_calls` |
| P-11 | Non-ASCII / control bytes in data fields | Rejected, **no exception** | `test_rejects_non_ascii_or_control_bytes_in_data_fields`, `test_does_not_crash_on_non_ascii_bytes_and_counts_them` |
| P-12 | Truncated frame followed by a valid one | Valid frame recovered | `test_truncated_frame_followed_by_valid_frame_resynchronises` |
| P-13 | Stray `>` inside noise | Next real frame not lost | `test_stray_start_marker_in_noise_does_not_lose_the_next_frame` |
| P-14 | Random chunking of frames and junk | Same frames; every byte accounted for | `test_random_chunking_never_loses_frames_and_accounts_for_every_byte` |
| P-15 | Negative value | Decoded with sign | `test_accepts_plain_decimal_numbers` |
| P-16 | Unknown or one-character unit | Preserved without padding | `test_documented_unit_tokens_are_preserved_without_padding`, `test_undocumented_unit_is_preserved_not_guessed` |
| P-17 | Frames → eligibility policy | Only stable `kg` accepted | `tests/integration/test_frame_pipeline.py` |
| M-01 | Monitor groups a frame on one line | One line per frame | `test_read_burst_groups_a_whole_frame_into_one_line` |
| M-02 | Adapter unplugged during capture | Exit code 1, log kept | `tests/integration/test_serial_monitor_pty.py` |
| M-03 | Port missing / busy / permission denied | Clear message; `dialout` hint | `test_main_turns_device_errors_into_exit_code_1`, `test_permission_denied_adds_the_dialout_hint` |
| P-10 / HW-06 | Real indicator output (`Cont`) | Raw bytes and decoded fields match the display | `tests/acceptance/test_hardware_capture.py` (opt-in) |
| HW-07..10 | Change load, empty platform, motion, stable | Observe `S`, `M`, `U` as applicable (never force overload) | manual, with capture |
| HW-11 | Hold `→0←` 1 s (unit key) *only if permitted by the organiser* | Frame unit changes; JJWS refuses it | manual, with capture |
| HW-12 | Press `→T←` (tare) | Weight type `N` appears | manual, with capture |
| HW-13 | `dA = tArE` | Document what the type byte contains | manual, with capture |
