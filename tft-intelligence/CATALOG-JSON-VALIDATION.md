# Strict catalog JSONL output

The catalog builder rejects non-finite floating point values, including nested NaN and Infinity, instead of writing non-standard JSON. Failure leaves an existing catalog unchanged and removes the staging file. The read path validates each row in the bounded response before emitting any JSONL and rejects non-finite values already present in legacy payloads. This bounds the number of buffered rows, not their total byte size.

Generated checks cover all three non-finite inputs and a legacy overflowed JSON number, with a valid-output control. The existing source-root and streaming tests also pass. An authorized local catalog with 5,647 records rebuilt byte-for-byte identically to the prior database. No database or source records are included here.
