#!/usr/bin/env bash
set -euo pipefail

# Initialize a 64-bit Wine prefix with .NET Framework 4.8 and Chinese fonts
# for running the localized MS-DIAL 5 and MS-FINDER Windows WPF GUIs on Linux.

WINEPREFIX="${WINEPREFIX:-$HOME/.wine-msdial-zh}"
export WINEPREFIX
export WINEARCH=win64
export LANG=zh_CN.UTF-8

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

echo "[1/4] 初始化 64 位 Wine 前缀: $WINEPREFIX"
mkdir -p "$WINEPREFIX"
wineboot --init
wineserver -w

echo "[2/4] 安装 .NET Framework 4.8 (dotnet48) 与核心字体..."
winetricks -q dotnet48

echo "[3/4] 链接本机中文字体到 Wine Fonts 目录..."
WINE_FONTS="$WINEPREFIX/drive_c/windows/Fonts"
mkdir -p "$WINE_FONTS"

link_font() {
  local src="$1"
  local dst="$2"
  if [ -f "$src" ]; then
    ln -sf "$src" "$WINE_FONTS/$dst"
    echo "  已链接: $dst <- $src"
  fi
}

# Detect installed fonts dynamically
SIMHEI=$(fc-match -f '%{file}' 'SimHei' 2>/dev/null || true)
SIMSUN=$(fc-match -f '%{file}' 'SimSun' 2>/dev/null || true)
NOTO_SC=$(fc-match -f '%{file}' 'Noto Sans CJK SC' 2>/dev/null || true)
SRC_SERIF=$(fc-match -f '%{file}' 'Source Han Serif SC VF' 2>/dev/null || true)

[ -n "$SIMHEI" ] && link_font "$SIMHEI" "simhei.ttf"
[ -n "$SIMSUN" ] && link_font "$SIMSUN" "simsun.ttc"
[ -n "$NOTO_SC" ] && link_font "$NOTO_SC" "NotoSansCJK-Regular.ttc"
[ -n "$SRC_SERIF" ] && link_font "$SRC_SERIF" "SourceHanSerifSC-VF.otf"

echo "[4/4] 写入 Windows 中文字体替换注册表..."
REG_FILE="$(mktemp --suffix=.reg)"
cat > "$REG_FILE" <<'EOF'
Windows Registry Editor Version 5.00

[HKEY_LOCAL_MACHINE\Software\Microsoft\Windows NT\CurrentVersion\FontSubstitutes]
"MS Shell Dlg"="SimHei"
"MS Shell Dlg 2"="SimHei"
"Segoe UI"="SimHei"
"Tahoma"="SimHei"
"Arial"="SimHei"
"Calibri"="SimHei"
"Microsoft YaHei"="SimHei"
"Microsoft YaHei UI"="SimHei"

[HKEY_CURRENT_USER\Software\Wine\Fonts\Replacements]
"MS Shell Dlg"="SimHei"
"MS Shell Dlg 2"="SimHei"
"Segoe UI"="SimHei"
"Tahoma"="SimHei"
"Arial"="SimHei"
"Calibri"="SimHei"
"Microsoft YaHei"="SimHei"
"Microsoft YaHei UI"="SimHei"
EOF

wine regedit "$REG_FILE"
rm -f "$REG_FILE"
wineserver -w

echo "[完成] Wine 中文环境已配置完成 ($WINEPREFIX)。"
echo "提示：请在 Wine 下运行 MS-DIAL / MS-FINDER 时，尽量确保质谱数据目录使用纯英文路径。"
