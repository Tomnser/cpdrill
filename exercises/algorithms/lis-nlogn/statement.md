A hiker took $n$ photos on a mountain trip, in this order; photo $i$ was taken at altitude
$h_i$. For an exhibition they want to pick some of the photos, **keeping their original order**,
such that every picked photo was taken strictly higher than the one picked before it. The
picked photos do not have to be consecutive in the trip.

Print the largest number of photos such an exhibition can show.

## Input

The first line contains $n$. The second line contains $h_1, \dots, h_n$.

## Output

One integer: the maximum number of photos.

## Constraints

- $1 \le n \le 2 \cdot 10^5$
- $-10^9 \le h_i \le 10^9$ (altitudes are relative to a reference point)
