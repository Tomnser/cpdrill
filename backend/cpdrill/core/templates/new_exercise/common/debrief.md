<!-- CPDRILL-PLACEHOLDER: replace this example debrief, then delete this line. -->

## Key idea

The sum of two values up to $10^{18}$ fits in a signed 64-bit integer ($< 9.2 \cdot 10^{18}$).

## Pitfalls

- `int` overflows above about $2.1 \cdot 10^9$.

## Related

- `__int128` when even 64 bits are not enough.
