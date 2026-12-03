#!/usr/bin/env python3
# vim: fileencoding=utf8
#{{{ License header: MIT
# Copyright (c) 2016 Till Maas <opensource@till.name>
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
# THE SOFTWARE.
#}}}

# generic hash checking tool

import binascii
import hashlib
import sys


BUFFERSIZE = 2 ** 21  # 2 MiB


def get_lengthmap():
    """
    Map length of binary checksum to name of known hashlib algorithms in
    lowercase
    """
    lengthmap = {}
    for algorithm in sorted(hashlib.algorithms_guaranteed):
        hashlength = hashlib.new(algorithm).digest_size
        # Skip variable-length algorithms like shake_128 / shake_256
        if hashlength == 0:
            continue
        lengthmap.setdefault(hashlength, []).append(algorithm)
    return lengthmap


lengthmap = get_lengthmap()


def checkfile(checksum, filename, known_algorithm=None):
    """
    ascii checksum

    filename: Filename with binary indicator
    leading asterisk means binary, leading space means text
    """
    try:
        binary_checksum = binascii.unhexlify(checksum)
    except (binascii.Error, ValueError):
        return False

    hashers = {}
    if known_algorithm is None:
        for algorithm in lengthmap.get(len(binary_checksum), []):
            hasher = hashlib.new(algorithm)
            hashers[hasher] = algorithm
    else:
        known_algorithm = known_algorithm.lower()
        hasher = hashlib.new(known_algorithm)
        hashers[hasher] = known_algorithm

    if not filename:
        return False
    filename = filename[1:]  # remove binary indicator

    try:
        with open(filename, "rb") as ifile:
            while True:
                data = ifile.read(BUFFERSIZE)
                if not data:
                    break
                for hasher in hashers:
                    hasher.update(data)
    except OSError:
        return False

    result = []
    for hasher, algorithm in hashers.items():
        calculated = hasher.digest()
        if calculated == binary_checksum:
            check = "GOOD"
            extra = ""
        else:
            check = "BAD"
            extra = f" {calculated.hex()} != {binary_checksum.hex()}"
        result.append(f"{check} {algorithm}: {filename}{extra}")
    return result


if __name__ == "__main__":
    bad_lines = 0
    with open(sys.argv[1], "r", encoding="utf-8") as ifile:
        for line in ifile:
            line = line.rstrip("\r\n")
            result = None
            if "  " in line or " *" in line:
                try:
                    checksum, filename = line.split(" ", 1)
                    result = checkfile(checksum, filename)
                except ValueError:
                    pass
            elif " = " in line:
                # example: MD5 (/dev/null) = d41d8cd98f00b204e9800998ecf8427e
                try:
                    algorithm = line.split(" ", 1)[0]
                    checksum = line.rsplit(" ", 1)[1]
                    filename = line[len(algorithm) + len(" ("):
                                    -(len(checksum) + len(") = "))]
                    # Add binary indicator to filename
                    filename = "*" + filename
                    result = checkfile(checksum, filename,
                                       known_algorithm=algorithm)
                except ValueError:
                    pass
            if result:
                print("\n".join(result))
                continue
            bad_lines += 1

    if bad_lines > 1:
        print(f"{bad_lines} lines ignored")
