#!/bin/sh
# Golden Gate for Z690, step 4: copy the checked image into the GoldenGate partition (asks for a typed confirmation).
W=$HOME/gg-hao-work
sudo /usr/bin/caffeinate -i /Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14 -I "$W/write_gg_partition.py" --apply 2>&1 | tee "$W/logs/write.log"
