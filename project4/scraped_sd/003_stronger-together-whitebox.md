# Stronger Together | WhiteBox

Source: https://whitebox.ac/problems/kmean-clustering

---

Description

Solutions

Submissions

Solvers

30

# Stronger Together

Normal 3

Exclusive

10s

256 MB

Basics

Math

Meta

+1

Interviewed at **Meta**? Share your experience, earn coins.

Statement

Implement **k-means clustering** from scratch.

You are given a set of 2D points and a target number of clusters `k`. Your task is to partition the points into `k` clusters by iteratively assigning points to their nearest centroid and recomputing centroids until convergence.

Input Format

Text

```
n k
x_1 y_1
x_2 y_2
...
x_n y_n
```

- `n` is the number of points.
- `k` is the number of clusters.
- Each subsequent line is a 2D point with floating-point coordinates.

Output Format

Text

```
c_1
c_2
...
c_n
```

- One line per point, in input order.
- `c_i` is the cluster label (0-indexed) assigned to point `i` after convergence.

Initialization

Centroids must be initialized using the first `k` points in the input, in order.

That is, centroid `j` is initialized to point `j` for `j = 0, 1, ..., k-1`.

Algorithm

Repeat the following until no point changes its assignment:

1. **Assign**: For each point, compute the Euclidean distance to every centroid. Assign the point to the cluster of the nearest centroid. If a point is equidistant to two or more centroids, assign it to the one with the **smallest index**.
2. **Update**: For each cluster, recompute its centroid as the arithmetic mean of all points currently assigned to it.

If a cluster has no points assigned to it after an assignment step, its centroid remains unchanged.

Behavioral Requirements

- You must not use any clustering library or built-in function.
- Distance must be computed as standard Euclidean distance (L2 norm). Do not use squared distance for assignment decisions; the ordering is the same, but be precise.
- The algorithm must terminate. It is guaranteed to converge for the given test cases.
- Output cluster labels must reflect the final stable assignment.

Notes

- Floating-point precision: use `double`. Output labels are integers, so precision loss only matters in centroid computation.
- You do not need to output centroids, only labels.

Hints

1. 1 Nudge Show (hint 1 of 3)
2. Approach After the nudge
3. Key idea After the approach

Each hint you open is noted in your memory, so a solve after it counts as assisted.

Accepted

31

/37

Acceptance

84%

Next up

Omniscient Reader's Viewpoint

Similar problem

Normal+ 4

You're naive.

Similar problem

Normal+ 4

Return by Death

Similar problem

Hard 5.5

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

Case 3

+ Case 4

Input

```
3 3
0.0 0.0
10.0 0.0
0.0 10.0
```

Expected output

```
0
1
2
```
