#!/bin/sh
# Rebuilds every generated file from the Quran text. Run from this folder after: python3 set_root.py
set -e
cd q
ALLQ=1 python3 classify.py > /dev/null
ALLQ=0 python3 classify.py > /dev/null
ALLQ=1 python3 pairs.py > /dev/null
ALLQ=0 python3 pairs.py > /dev/null
python3 order.py > /dev/null
python3 sheets.py
cd ../mujam && python3 mkdata.py && python3 build.py
cd ../mujam2 && python3 mk.py && python3 build.py && python3 mkgroups.py
cd .. && python3 sync_dictionary.py
python3 app/build/build_app.py
echo done
