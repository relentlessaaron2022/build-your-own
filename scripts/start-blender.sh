#!/usr/bin/env bash
# Installs (if missing) and starts headless Blender with the BlenderMCP add-on,
# so Claude Code's "blender" MCP server can drive it on localhost:9876.
# Safe to run repeatedly.
set -euo pipefail

BLENDER_VER=4.2.23
BLENDER_SERIES=4.2
MCP_COMMIT=7f31a46   # ahujasid/blender-mcp; keep in sync with .mcp.json
PORT=9876
LOG=${BLENDER_LOG:-/tmp/blender-mcp.log}

# 1. Blender
if ! command -v blender >/dev/null; then
  tmp=$(mktemp -d)
  base="https://download.blender.org/release/Blender${BLENDER_SERIES}"
  curl -sSfL "$base/blender-${BLENDER_VER}-linux-x64.tar.xz" -o "$tmp/b.tar.xz"
  curl -sSfL "$base/blender-${BLENDER_VER}.sha256" | grep linux-x64.tar.xz | awk '{print $1"  '"$tmp"'/b.tar.xz"}' | sha256sum -c -
  tar -xf "$tmp/b.tar.xz" -C /opt && rm -rf "$tmp"
  ln -sf "/opt/blender-${BLENDER_VER}-linux-x64/blender" /usr/local/bin/blender
fi

# 2. Software OpenGL + virtual display
if [ ! -e /usr/lib/x86_64-linux-gnu/libEGL.so.1 ] || ! command -v xvfb-run >/dev/null; then
  apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq xvfb libegl1 libgl1 libgl1-mesa-dri \
    libglx-mesa0 libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 >/dev/null
fi

# 3. BlenderMCP add-on, pinned
ADDONS="$HOME/.config/blender/${BLENDER_SERIES}/scripts/addons"
if [ ! -f "$ADDONS/blender_mcp.py" ]; then
  mkdir -p "$ADDONS"
  curl -sSfL "https://raw.githubusercontent.com/ahujasid/blender-mcp/${MCP_COMMIT}/addon.py" -o "$ADDONS/blender_mcp.py"
  blender -b --factory-startup --python-expr \
    "import bpy; bpy.ops.preferences.addon_enable(module='blender_mcp'); bpy.ops.wm.save_userpref()" >/dev/null 2>&1
fi

# 4. Launch (skip if already listening, or if only installing)
if [ "${1:-}" = "--install-only" ]; then echo "Blender + BlenderMCP installed"; exit 0; fi
if (echo > /dev/tcp/127.0.0.1/$PORT) 2>/dev/null; then
  echo "Blender MCP already running on :$PORT"; exit 0
fi
LIBGL_ALWAYS_SOFTWARE=1 nohup xvfb-run -a -s "-screen 0 1920x1080x24" blender >"$LOG" 2>&1 &
for _ in $(seq 1 60); do
  if (echo > /dev/tcp/127.0.0.1/$PORT) 2>/dev/null; then echo "Blender MCP ready on :$PORT"; exit 0; fi
  sleep 1
done
echo "Blender did not open :$PORT; see $LOG" >&2; exit 1
