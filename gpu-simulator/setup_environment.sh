#!/bin/bash
# Copyright (c) 2025 Timothy Rogers, Purdue University
# All rights reserved.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
# Redistributions of source code must retain the above copyright notice, this
# list of conditions and the following disclaimer.
# Redistributions in binary form must reproduce the above copyright notice, this
# list of conditions and the following disclaimer in the documentation and/or
# other materials provided with the distribution.
# Neither the name of The University of British Columbia nor the names of its
# contributors may be used to endorse or promote products derived from this
# software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
# ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
# WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
# DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
# FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
# DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
# SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
# CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
# OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

# Helper functions
# Usage: location=$(get_script_location)
function get_script_location {
    if test -n "$BASH" ; then SCRIPT_LOC=$BASH_SOURCE
    elif test -n "$ZSH_NAME" ; then SCRIPT_LOC=${(%):-%x}
    else
        echo "WARNING this script only tested with bash and zsh, use with caution with your shell at $SHELL"
        if test -n "$TMOUT"; then SCRIPT_LOC=${.sh.file}
        elif test ${0##*/} = dash; then x=$(lsof -p $$ -Fn0 | tail -1); SCRIPT_LOC=${x#n}
        elif test -n "$FISH_VERSION" ; then SCRIPT_LOC=(status current-filename)
        else echo "ERROR unknown shell, cannot determine script location" && return 1
        fi
    fi
    echo "$SCRIPT_LOC"
}

# Get the location of this script when sourcing
SCRIPT_LOC=$(get_script_location) || (echo "ERROR getting script location" && return 1)

export ACCELSIM_SETUP_ENVIRONMENT_WAS_RUN=
export ACCELSIM_ROOT="$( cd "$( dirname "$SCRIPT_LOC" )" && pwd )"

# Help the user out by setting the default CUDA_INSTALL_PATH, if it is not already set
if [ -z "$CUDA_INSTALL_PATH" ]; then
    DEFAULT_CUDA_PATH="/usr/local/cuda"
    if [ ! -d "$DEFAULT_CUDA_PATH" ]; then
        echo "Error: Default CUDA installation directory ($DEFAULT_CUDA_PATH) does not exist."
        echo "Please set CUDA_INSTALL_PATH to your CUDA installation directory."
        return 1
    fi
    echo "CUDA_INSTALL_PATH is not set, setting it to $DEFAULT_CUDA_PATH"
    export CUDA_INSTALL_PATH=$DEFAULT_CUDA_PATH
fi

if [ $# = '1' ] ;
then
    export ACCELSIM_CONFIG=$1
else
    export ACCELSIM_CONFIG=release
fi

ln -sf $ACCELSIM_ROOT/build/$ACCELSIM_CONFIG/compile_commands.json $ACCELSIM_ROOT/../

# GPGPU-Sim is part of this repository and is never cloned. Always use the
# in-tree copy, even if GPGPUSIM_ROOT was set by another checkout.
if [ ! -d "$ACCELSIM_ROOT/gpgpu-sim" ]; then
    echo "ERROR: $ACCELSIM_ROOT/gpgpu-sim not found. It is part of this repository; restore it from git."
    return 1
fi
if [ -n "$GPGPUSIM_ROOT" ] && [ ! "$GPGPUSIM_ROOT" -ef "$ACCELSIM_ROOT/gpgpu-sim" ]; then
    echo "WARNING: ignoring GPGPUSIM_ROOT=$GPGPUSIM_ROOT, using $ACCELSIM_ROOT/gpgpu-sim"
fi
source $ACCELSIM_ROOT/gpgpu-sim/setup_environment $ACCELSIM_CONFIG || return 1

if [ ! -d "$ACCELSIM_ROOT/extern/pybind11" ] ; then
    git clone --depth 1 -b master https://github.com/pybind/pybind11.git $ACCELSIM_ROOT/extern/pybind11
fi

export PYTHONPATH=$ACCELSIM_ROOT/build/$ACCELSIM_CONFIG:$PYTHONPATH

echo "Using GPGPU-Sim in $GPGPUSIM_ROOT"

echo "Accel-Sim setup succeeded."
export ACCELSIM_SETUP_ENVIRONMENT_WAS_RUN=1
