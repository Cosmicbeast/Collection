# Pixel Budget | WhiteBox

Source: https://whitebox.ac/problems/transform-image

---

Description

Solutions

Submissions

Solvers

43

# Pixel Budget

Easy+ 2.5

Exclusive

10s

256 MB

Basics

Data Structures

Anthropic

+1

Interviewed at **Anthropic**? Share your experience, earn coins.

Statement

Implement `ImageTransformer`, which holds a set of images and applies edit operations to them.

You are given a sequence of grayscale images and a list of **edit scripts**. Each edit script is a sequence of named operations applied to one image to produce a new one. Your task is to apply each script and output the resulting image.

Image Format

All images are grayscale. Each pixel is an integer in `[0, 255]`. Images are represented as `H x W` grids of integers. Pixel values are **clamped** to `[0, 255]` after every operation.

Operations

Each operation takes the current image as input and produces a new image of the same dimensions. Operations are applied in the order listed in the script. The output image is the result after all operations have been applied.

| Name | Arguments |
|---|---|
| `BRIGHTNESS` | `d` (integer) |
| `FLIP_H` | *(none)* |
| `FLIP_V` | *(none)* |
| `CROP` | `r c h w` |
| `ROTATE_90` | *(none)* |
| `THRESHOLD` | `t` (integer) |

- **`BRIGHTNESS d`**: Add `d` to every pixel.
- **`FLIP_H`**: Flip the image horizontally (mirror left-right).
- **`FLIP_V`**: Flip the image vertically (mirror top-bottom).
- **`CROP r c h w`**: Extract the `h x w` sub-image starting at row `r`, column `c`. All subsequent operations use this smaller image.
- **`ROTATE_90`**: Rotate the image 90° clockwise.
- **`THRESHOLD t`**: Set each pixel to `255` if it is `≥ t`, else `0`.

Input Format

Text

```
N
<image_0>
<image_1>
...
<image_(N-1)>
S
<script_0>
<script_1>
...
<script_(S-1)>
```

Each image is given as:

Text

```
H W
<row 0>
<row 1>
...
<row H-1>
```

Each script is given as:

Text

```
img_index K
op_1 [args]
op_2 [args]
...
op_K [args]
```

where `img_index` is the 0-indexed image to apply the script to, and `K` is the number of operations.

Output Format

For each script (in order), output the resulting image:

Text

```
H W
<row 0>
...
<row H-1>
```

with a blank line between images.

Notes

- Clamping is applied after each operation individually, not once at the end.
- `ROTATE_90` clockwise means row `r`, column `c` maps to row `c`, column `(H-1-r)` in the new image (new dimensions are `W x H`).
- Scripts are independent: each starts from the original image at `img_index`, not from the result of a previous script.
- Pixel values in output rows are space-separated.

Constraints

- `1 ≤ N ≤ 20`
- `1 ≤ S ≤ 50`
- `1 ≤ H, W ≤ 128`
- `1 ≤ K ≤ 20`
- `CROP` is always given valid arguments: `r + h ≤ H` and `c + w ≤ W` at the time of the crop.
- No script produces an image smaller than `1 x 1`.

Examples

Example 1

Input

```
1
4 4
100 120 130 140
80 90 100 110
60 70 80 90
40 50 60 70
2
0 2
BRIGHTNESS 30
FLIP_V
0 1
THRESHOLD 100
```

Output

```
4 4
70 80 90 100
90 100 110 120
110 120 130 140
130 150 160 170

4 4
255 255 255 255
0 0 255 255
0 0 0 0
0 0 0 0
```

Hints

1. 1 Nudge Show (hint 1 of 3)
2. Approach After the nudge
3. Key idea After the approach

Each hint you open is noted in your memory, so a solve after it counts as assisted.

Accepted

44

/54

Acceptance

81%

Next up

Ok Garmin, save video

Similar problem

Easy+ 2.5

Crafter

Similar problem

Easy+ 2

Vector (Easy version)

Similar problem

Normal 3

C++ 17

Whiteboard

Execute

Submit

6,117

![Profile](https://img.clerk.com/eyJ0eXBlIjoicHJveHkiLCJzcmMiOiJodHRwczovL2ltYWdlcy5jbGVyay5kZXYvb2F1dGhfZ2l0aHViL2ltZ18zSHAzRnczRmh5OUxGMDRMc09Hd2ZGTFhzd1gifQ)

1

2

3

4

5

6

7

8

9

10

#include

<

bits/stdc++.h

>

using

namespace

std;

int

main

(

)

{

ios::sync_with_stdio

(

false

)

;

cin.tie

(

nullptr

)

;

return

0

;

}

Testcase

Test Result

Console

Tsuki

Pro

Case 1

Case 2

+ Case 3

Input

```
1
4 4
100 120 130 140
80 90 100 110
60 70 80 90
40 50 60 70
2
0 2
BRIGHTNESS 30
FLIP_V
0 1
THRESHOLD 100
```

Expected output

```
4 4
70 80 90 100
90 100 110 120
110 120 130 140
130 150 160 170

4 4
255 255 255 255
0 0 255 255
0 0 0 0
0 0 0 0
```
