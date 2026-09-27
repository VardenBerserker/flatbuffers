#!/usr/bin/env python3
#
# Copyright 2026 Google Inc. All rights reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Ratchet for Safe Buffers in include/flatbuffers/flexbuffers.h.

Compiles tests/flexbuffers_test.cpp with clang and -Wunsafe-buffer-usage,
and counts the distinct source locations in flexbuffers.h reported as
[-Wunsafe-buffer-usage] (unsafe pointer arithmetic and buffer access; the
libc-call and container subgroups are not counted, so the result does not
depend on the clang version). Fails if the count rises above MAX_LOCATIONS.
Warnings in other headers are ignored: this is a ratchet for flexbuffers.h
only, not a -Werror.

Usage: check_flexbuffers_unsafe_buffers.py [clang++]
"""

import pathlib
import re
import subprocess
import sys

# The remaining sites are the bodies of the audited helpers:
# reader_internal::Advance (x2), reader_internal::Retreat,
# Builder::Advance, and Verifier::PtrAt. Lower this when one goes away.
MAX_LOCATIONS = 5

ROOT = pathlib.Path(__file__).resolve().parent.parent
WARNING = re.compile(
    r"^(?P<file>[^:\n]*flexbuffers\.h):(?P<line>\d+):(?P<col>\d+): "
    r"warning: .*\[-Wunsafe-buffer-usage\]$",
    re.MULTILINE,
)


def main():
  cxx = sys.argv[1] if len(sys.argv) > 1 else "clang++"
  cmd = [
      cxx, "-std=c++17", "-fsyntax-only", "-Wunsafe-buffer-usage",
      "-I", str(ROOT / "include"), "-I", str(ROOT / "tests"), "-I",
      str(ROOT), str(ROOT / "tests" / "flexbuffers_test.cpp")
  ]
  result = subprocess.run(cmd, capture_output=True, text=True)
  if result.returncode != 0:
    print(result.stderr)
    print("error: compilation failed")
    return 1
  locations = sorted({(int(m.group("line")), int(m.group("col")))
                      for m in WARNING.finditer(result.stderr)})
  for line, col in locations:
    print("flexbuffers.h:%d:%d" % (line, col))
  print("%d unsafe buffer location(s) in flexbuffers.h, maximum %d" %
        (len(locations), MAX_LOCATIONS))
  if len(locations) > MAX_LOCATIONS:
    print("error: new unsafe buffer usage in flexbuffers.h")
    return 1
  return 0


if __name__ == "__main__":
  sys.exit(main())
