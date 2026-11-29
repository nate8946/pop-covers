#!/bin/bash
# Run on your Mac:  cd ~/PopByNumbers/repo && bash run_pending.sh
cd ~/PopByNumbers/repo || exit 1
for n in "sombr" "Tyla" "KATSEYE" "Sienna Spiro" "Alex Warren" "Tones And I" "Ruth B." "Christina Perri" "Ava Max" "Gigi Perez" "Carly Rae Jepsen"; do
  python3 test_photo_sources.py "$n"; sleep 20
done
