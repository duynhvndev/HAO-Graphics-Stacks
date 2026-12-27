#!/bin/sh
# HAO runtime input. Asks for the administrator password once (HAO reads protected files in Apple's image).
W=$HOME/gg-hao-work
export DEVELOPER_DIR=/Library/Developer/CommandLineTools; umask 022
python3.14 -I $W/z690-firstboot/activate_x299_runtime_variant.py --work $W --scratch $W 2>&1 | tee $W/logs/runtime.log
