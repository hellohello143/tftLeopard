# Calibration segment validation

New profile admission requires nonnegative JSON integer microseconds for start/end boundaries and retains ordered half-open nonoverlapping intervals. Standard integer profiles are unchanged. Previously tolerated integral JSON floats (e.g. 10.0), fractional values, booleans and nonfinite values must be corrected by the profile author; existing receipts are not rewritten. This aligns with the integer-microsecond decoder clock and the independent elapsed timestamp advisory.

Seven generated controls cover a valid interval and rejection of fractional, boolean, float-encoded, infinite and NaN endpoints. No recognition threshold or elapsed-clock arithmetic was changed.
