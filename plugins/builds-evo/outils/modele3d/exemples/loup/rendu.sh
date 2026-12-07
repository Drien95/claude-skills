#!/bin/bash
# Lance un outil Blender sans écran dans la VM du PC : bpy 5.3 (Python 3.13) + EGL local pour Workbench.
export LD_LIBRARY_PATH=$HOME/egl/root/usr/lib/x86_64-linux-gnu
export __EGL_VENDOR_LIBRARY_DIRS=$HOME/egl/root/usr/share/glvnd/egl_vendor.d
exec $HOME/b313/bin/python "$@"
