summary.json is the independent check, not a distance from a joint to itself.

axis is the distance, in pixels, from a measured joint to the middle of the
part pixels around it. Mean 0.54, max 1.55, on 199 joints. 17 are between
1.0 and 1.55. The north ankles are 1.12 because the boot is two pixels wide
and the blade sits on one side.

avg is the distance to the skeleton taken from the other of the north and
south views of the same step. Mean 3.01, max 12.89, on 216 joints. The max
is the extended wrist on east frame 188. That arm is drawn out to a glove,
so it is not the short arm the north pose projects.

25 joints are inferred. None of the 224 joints is on the stick, on the face,
or crossed with the other leg.

The 18-frame colour score was not rerun. It is still the v07 number,
0.570 wrong-colour and 0.563 IoU. Run 1 remains 0.287 and 0.786.
Frame 290 in that fit is 0.697 and 0.408, against run 1's 0.246 and 0.772.
