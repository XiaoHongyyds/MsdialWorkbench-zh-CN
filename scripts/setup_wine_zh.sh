#!/usr/bin/env bash
set -euo pipefail

# Initialize a 64-bit Wine prefix with .NET Framework 4.8, Chinese fonts,
# and automatic HiDPI/XWayland scaling for running the localized MS-DIAL 5
# and MS-FINDER Windows WPF GUIs on Linux.

WINEPREFIX="${WINEPREFIX:-$HOME/.wine-msdial-zh}"
export WINEPREFIX
export WINEARCH=win64
# Use C.UTF-8 to avoid WineHQ Bug #47277 (WPF infinite loop under zh_CN.UTF-8).
# All UI strings in our localized builds are already compiled as UTF-8 BAML / UTF-16 C#.
export LC_ALL=C.UTF-8
export LANG=C.UTF-8
export WINEDEBUG="${WINEDEBUG:-fixme-all}"

if ! command -v wine >/dev/null 2>&1; then
  echo "[错误] 未检测到 wine。请先安装："
  echo "  sudo apt update && sudo apt install -y wine winetricks"
  exit 1
fi

if ! command -v winetricks >/dev/null 2>&1; then
  echo "[错误] 未检测到 winetricks。请先安装："
  echo "  sudo apt update && sudo apt install -y winetricks"
  exit 1
fi

# Locate wineserver (append directory to PATH so /usr/bin/wine wrapper stays preferred)
WINESERVER="${WINESERVER:-}"
if [ -z "$WINESERVER" ] || [ ! -x "$WINESERVER" ]; then
  if command -v wineserver >/dev/null 2>&1; then
    WINESERVER="$(command -v wineserver)"
  else
    for cand in \
      /usr/lib/x86_64-linux-gnu/wine/wineserver \
      /usr/lib/wine/wineserver \
      /usr/libexec/wine/wineserver; do
      if [ -x "$cand" ]; then
        WINESERVER="$cand"
        break
      fi
    done
  fi
fi

if [ -z "$WINESERVER" ] || [ ! -x "$WINESERVER" ]; then
  echo "[错误] 未找到 wineserver 可执行文件，请检查 Wine 安装。"
  exit 1
fi

export WINESERVER
export PATH="$PATH:$(dirname "$WINESERVER")"
echo "[信息] 使用 wine=$(command -v wine), wineserver=$WINESERVER"

# Auto-detect Wine DPI for HiDPI / GNOME xwayland-native-scaling
if [ -z "${WINE_DPI:-}" ]; then
  WINE_DPI=96
  if command -v xrandr >/dev/null 2>&1; then
    PRIMARY_W="$(xrandr --query 2>/dev/null | awk '/ connected primary/{match($0, /[0-9]+x[0-9]+/); if (RSTART) {split(substr($0, RSTART, RLENGTH), a, "x"); print a[1]; exit}}')"
    if [ -n "${PRIMARY_W:-}" ] && [ "$PRIMARY_W" -ge 3840 ] 2>/dev/null; then
      WINE_DPI=192
    fi
  fi
fi
DPI_HEX="$(printf '%08x' "$WINE_DPI")"
echo "[信息] 目标 Wine DPI: $WINE_DPI (0x$DPI_HEX)"

echo "[1/4] 初始化 64 位 Wine 前缀: $WINEPREFIX"
mkdir -p "$WINEPREFIX"
WINEDLLOVERRIDES="mscoree,mshtml=" wineboot --init
"$WINESERVER" -w

echo "[2/4] 检查并安装 .NET Framework 4.8 (dotnet48)..."
if [ -f "$WINEPREFIX/drive_c/windows/dotnet48.installed.workaround" ] && \
   [ -f "$WINEPREFIX/drive_c/windows/Microsoft.NET/Framework64/v4.0.30319/mscorlib.dll" ]; then
  echo "  已检测到 dotnet48 安装标记，跳过重复安装。"
else
  winetricks -q dotnet48
  "$WINESERVER" -w
fi

echo "[3/4] 链接本机中文字体到 Wine Fonts 目录..."
WINE_FONTS="$WINEPREFIX/drive_c/windows/Fonts"
mkdir -p "$WINE_FONTS"

link_font() {
  local src="$1"
  local dst="$2"
  if [ -n "$src" ] && [ -f "$src" ]; then
    ln -sf "$src" "$WINE_FONTS/$dst"
    echo "  已链接: $dst <- $src"
  fi
}

# Preserve exact source file extensions
SIMHEI=$(fc-match -f '%{file}' 'SimHei' 2>/dev/null || true)
SIMSUN=$(fc-match -f '%{file}' 'SimSun' 2>/dev/null || true)
NOTO_SC=$(fc-match -f '%{file}' 'Noto Sans CJK SC' 2>/dev/null || true)
SRC_SERIF=$(fc-match -f '%{file}' 'Source Han Serif SC VF' 2>/dev/null || true)

[ -n "$SIMHEI" ] && link_font "$SIMHEI" "SimHei.ttf"
[ -n "$SIMSUN" ] && link_font "$SIMSUN" "SimSun.$(basename "$SIMSUN" | awk -F. '{print $NF}')"
[ -n "$NOTO_SC" ] && link_font "$NOTO_SC" "$(basename "$NOTO_SC")"
[ -n "$SRC_SERIF" ] && link_font "$SRC_SERIF" "$(basename "$SRC_SERIF")"

echo "[4/4] 写入 Windows 中文字体与高分屏 DPI 注册表..."
REG_FILE="$(mktemp --suffix=.reg)"
SIMSUN_FILE=""
[ -n "$SIMSUN" ] && [ -f "$SIMSUN" ] && SIMSUN_FILE="SimSun.$(basename "$SIMSUN" | awk -F. '{print $NF}')"

SIMSUN_REG_LINE=""
if [ -n "$SIMSUN_FILE" ]; then
  SIMSUN_REG_LINE="\"SimSun & NSimSun (TrueType)\"=\"${SIMSUN_FILE}\""
fi

{
  printf 'Windows Registry Editor Version 5.00\r\n\r\n'
  printf '[HKEY_CURRENT_USER\\Control Panel\\Desktop]\r\n'
  printf '"LogPixels"=dword:%s\r\n\r\n' "$DPI_HEX"
  printf '[HKEY_LOCAL_MACHINE\\System\\CurrentControlSet\\Hardware Profiles\\Current\\Software\\Fonts]\r\n'
  printf '"LogPixels"=dword:%s\r\n\r\n' "$DPI_HEX"
  printf '[HKEY_LOCAL_MACHINE\\Software\\Microsoft\\Windows NT\\CurrentVersion\\Fonts]\r\n'
  printf '"SimHei (TrueType)"="SimHei.ttf"\r\n'
  [ -n "$SIMSUN_REG_LINE" ] && printf '%s\r\n' "$SIMSUN_REG_LINE"
  printf '"Noto Sans CJK SC (TrueType)"="NotoSansCJK-Regular.ttc"\r\n\r\n'
  printf '[HKEY_LOCAL_MACHINE\\Software\\Microsoft\\Windows NT\\CurrentVersion\\FontSubstitutes]\r\n'
  printf '"MS Shell Dlg"="SimHei"\r\n'
  printf '"MS Shell Dlg 2"="SimHei"\r\n'
  printf '"Segoe UI"="SimHei"\r\n'
  printf '"Tahoma"="SimHei"\r\n'
  printf '"Arial"="SimHei"\r\n'
  printf '"Calibri"="SimHei"\r\n'
  printf '"Microsoft YaHei"="SimHei"\r\n'
  printf '"Microsoft YaHei UI"="SimHei"\r\n\r\n'
  printf '[HKEY_CURRENT_USER\\Software\\Wine\\Fonts\\Replacements]\r\n'
  printf '"MS Shell Dlg"="SimHei"\r\n'
  printf '"MS Shell Dlg 2"="SimHei"\r\n'
  printf '"Segoe UI"="SimHei"\r\n'
  printf '"Tahoma"="SimHei"\r\n'
  printf '"Arial"="SimHei"\r\n'
  printf '"Calibri"="SimHei"\r\n'
  printf '"Microsoft YaHei"="SimHei"\r\n'
  printf '"Microsoft YaHei UI"="SimHei"\r\n'
} > "$REG_FILE"

wine regedit "$REG_FILE"
rm -f "$REG_FILE"
"$WINESERVER" -w

echo "[完成] Wine 中文环境已配置完成 ($WINEPREFIX, DPI=$WINE_DPI)。"
echo "提示：如需调整界面缩放比例，可在启动时传入 WINE_DPI=144 / 192 / 240。"
echo "提示：请在 Wine 下运行 MS-DIAL / MS-FINDER 时，尽量确保质谱数据目录使用纯英文路径。"
