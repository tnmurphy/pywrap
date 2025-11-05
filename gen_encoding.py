#!/usr/bin/env python3
"""
Generate a random mapping file that can be used to disguise python code.

Writes to a filename that is supplied as the first parameter.
"""

import random
import sys

random.seed()


from_ = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/()."\\'


def shuffle_string(original: str):
    to = ""
    r = [i for i in range(0, len(original))]
    random.shuffle(r)
    for pos in r:
        to += original[pos]
    return to


to = shuffle_string(from_)

print(f"{to=}")

filename = sys.argv[1]
with open(filename, "w") as f:
    f.write(from_ + "\n")
    f.write(to + "\n")
