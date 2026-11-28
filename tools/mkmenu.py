#!/usr/bin/env python3
"""Generate a localized KolibriOS menu.dat from the english master.

The localized menu keeps the structure of the original file (sections marked
with '#', one button per line) but stores the caption as UTF-8 and terminates
the caption with a NUL byte, so that the kernel stops the rendering exactly at
the end of the caption and the '|' separator stays outside of the visible
area of the menu button.
"""

import argparse
import sys

# The caption of a menu button is 176 pixels wide, the menu button itself is
# 198 pixels wide and the icon takes another 22 pixels.
CAPTION_WIDTH = 168

ZH = {
    "MAIN": "主菜单",
    "Welcome": "欢迎",
    "Demos": "演示",
    "2D Demos": "2D 演示",
    "3D Demos": "3D 演示",
    "Graphics": "图形",
    "Multimedia": "多媒体",
    "Development": "开发",
    "System": "系统",
    "Data processing": "数据处理",
    "Network": "网络",
    "Other": "其他",
    "Game Center": "游戏中心",
    "System panel": "系统面板",
    "Documentation": "文档",
    "Search": "搜索",
    "Run": "运行",
    "Shut down": "关机",
    "DEMOS": "演示",
    "Fractal": "分形图",
    "Eyes": "眼睛",
    "Tube": "管道",
    "Plasma": "等离子",
    "Spiral": "螺旋",
    "Moveback": "回放",
    "TranTest": "透明测试",
    "Web": "网页",
    "FireWork": "烟花",
    "UnvWater": "水波",
    "Buddhabrot": "曼德博集合",
    "3D": "三维",
    "Crown Screensaver": "皇冠屏保",
    "Labyrinth": "迷宫",
    "Cube": "立方体",
    "Ray tracing": "光线追踪",
    "View3DS": "三维查看器",
    "Gears": "齿轮",
    "Waved area": "波浪",
    "GRAPHICS": "图形",
    "Kolibri Image Viewer": "Kolibri 图片查看器",
    "zSea Image Viewer": "zSea 图片查看器",
    "Animage": "动画制作",
    "IconEdit": "图标编辑",
    "Image Filtering": "图像处理",
    "Palitra": "调色板",
    "Pipet": "管道",
    "MULTIMEDIA": "多媒体",
    "Pixie Audio": "Pixie 音频",
    "MidAMP": "MidAMP 播放器",
    "Toy piano": "电子琴",
    "Fplay Video": "Fplay 播放器",
    "DEV": "开发",
    "Flat Assembler": "Flat 汇编器",
    "Example.asm": "示例程序",
    "Debugger mtdbg": "调试器 mtdbg",
    "Debugger koldbg": "调试器 koldbg",
    "Debug Board": "调试面板",
    "KPack Archiver": "KPack 压缩器",
    "Diff Tool": "差异比较",
    "Shared resources": "共享资源",
    "Base Converter": "进制转换",
    "Charsets Viewer": "字符集查看",
    "Key SCAN-codes": "扫描码表",
    "EMUL": "模拟器",
    "DOSBox": "DOSBox",
    "e80 (ZX Spectrum)": "e80 (ZX Spectrum)",
    "FCE Ultra (NES)": "FCE Ultra (NES)",
    "DGEN (Sega)": "DGEN (Sega)",
    "Gameboy Color": "Game Boy 彩色",
    "ZSNES": "ZSNES",
    "ScummVM": "ScummVM",
    "SYSTEM": "系统",
    "File Managers": "文件管理器",
    "Accessibility": "辅助功能",
    "Hotkeys": "热键",
    "Clipboard viewer": "剪贴板查看",
    "Calendar": "日历",
    "Online update": "在线更新",
    "Process manager": "进程管理器",
    "Terminal": "终端",
    "Save ramdisk": "保存内存盘",
    "Shell": "命令行",
    "Virtual disks": "虚拟磁盘",
    "FM": "文件管理",
    "Eolite": "Eolite",
    "KFM2": "KFM2",
    "KFAR": "KFAR",
    "fNav": "fNav",
    "NDN": "NDN",
    "Classic KFM": "经典 KFM",
    "ACCESSIBILITY": "辅助功能",
    "Screen magnifier": "屏幕放大镜",
    "Screen keyboard": "屏幕键盘",
    "DATA PROCESSING": "数据处理",
    "Calculator": "计算器",
    "Calculator+": "计算器+",
    "Tinypad": "记事本",
    "CodeEdit": "代码编辑器",
    "Table processor": "表格处理",
    "Graph builder": "图表构建",
    "Hex editor": "十六进制编辑器",
    "Unarchiver Unz": "解压工具 Unz",
    "NETWORK": "网络",
    "Clients": "客户端",
    "Servers": "服务器",
    "Network devices": "网络设备",
    "Network status": "网络状态",
    "CLIENTS": "客户端",
    "IRC": "IRC",
    "FTP": "FTP",
    "TFTP": "TFTP",
    "Ping": "Ping",
    "Telnet": "Telnet",
    "Synergy": "Synergy",
    "DNS lookup": "DNS 查询",
    "VNC Viewer": "VNC 查看器",
    "HTTPGet": "HTTPGet",
    "Downloader": "下载器",
    "WebView Browser": "WebView 浏览器",
    "NetSurf": "NetSurf",
    "SERVERS": "服务器",
    "OTHER": "其他",
    "Emulators*": "模拟器*",
    "Analog clock": "模拟时钟",
    "Binary clock": "二进制时钟",
    "FB2 Reader": "FB2 阅读器",
    "Timer": "计时器",
    "Screenshooter": "屏幕截图",
    "Easyshot": "简易截图",
    "RTF reader": "RTF 阅读器",
}

JA = {
    "MAIN": "メインメニュー",
    "Welcome": "ようこそ",
    "Demos": "デモ",
    "2D Demos": "2D デモ",
    "3D Demos": "3D デモ",
    "Graphics": "グラフィックス",
    "Multimedia": "マルチメディア",
    "Development": "開発",
    "System": "システム",
    "Data processing": "データ処理",
    "Network": "ネットワーク",
    "Other": "その他",
    "Game Center": "ゲームセンター",
    "System panel": "システムパネル",
    "Documentation": "ドキュメント",
    "Search": "検索",
    "Run": "実行",
    "Shut down": "シャットダウン",
    "DEMOS": "デモ",
    "Fractal": "フラクタル",
    "Eyes": "アイ",
    "Tube": "チューブ",
    "Plasma": "プラズマ",
    "Spiral": "スパイラル",
    "Moveback": "ムーブバック",
    "TranTest": "透明テスト",
    "Web": "ウェブ",
    "FireWork": "花火",
    "UnvWater": "水",
    "Buddhabrot": "ブッダブロット",
    "3D": "3D",
    "Crown Screensaver": "王冠スクリーンセーバー",
    "Labyrinth": "迷宮",
    "Cube": "キューブ",
    "Ray tracing": "レイトレーシング",
    "View3DS": "3DS ビューア",
    "Gears": "歯車",
    "Waved area": "波",
    "GRAPHICS": "グラフィックス",
    "Kolibri Image Viewer": "Kolibri 画像ビューア",
    "zSea Image Viewer": "zSea 画像ビューア",
    "Animage": "Animage",
    "IconEdit": "アイコン編集",
    "Image Filtering": "画像フィルタ",
    "Palitra": "パレット",
    "Pipet": "パイプ",
    "MULTIMEDIA": "マルチメディア",
    "Pixie Audio": "Pixie 音源",
    "MidAMP": "MidAMP",
    "Toy piano": "電子ピアノ",
    "Fplay Video": "Fplay プレーヤ",
    "DEV": "開発",
    "Flat Assembler": "Flat Assembler",
    "Example.asm": "サンプル",
    "Debugger mtdbg": "デバッガ mtdbg",
    "Debugger koldbg": "デバッガ koldbg",
    "Debug Board": "デバッグボード",
    "KPack Archiver": "KPack アーカイブ",
    "Diff Tool": "差分ツール",
    "Shared resources": "共有リソース",
    "Base Converter": "基数変換",
    "Charsets Viewer": "文字コードビューア",
    "Key SCAN-codes": "スキャンコード",
    "EMUL": "エミュレータ",
    "DOSBox": "DOSBox",
    "e80 (ZX Spectrum)": "e80 (ZX Spectrum)",
    "FCE Ultra (NES)": "FCE Ultra (NES)",
    "DGEN (Sega)": "DGEN (Sega)",
    "Gameboy Color": "ゲームボーイカラー",
    "ZSNES": "ZSNES",
    "ScummVM": "ScummVM",
    "SYSTEM": "システム",
    "File Managers": "ファイル管理",
    "Accessibility": "アクセシビリティ",
    "Hotkeys": "ホットキー",
    "Clipboard viewer": "クリップボード",
    "Calendar": "カレンダー",
    "Online update": "オンライン更新",
    "Process manager": "プロセス管理",
    "Terminal": "ターミナル",
    "Save ramdisk": "RAM ディスク保存",
    "Shell": "シェル",
    "Virtual disks": "仮想ディスク",
    "FM": "ファイル管理",
    "Eolite": "Eolite",
    "KFM2": "KFM2",
    "KFAR": "KFAR",
    "fNav": "fNav",
    "NDN": "NDN",
    "Classic KFM": "クラシック KFM",
    "ACCESSIBILITY": "アクセシビリティ",
    "Screen magnifier": "拡大鏡",
    "Screen keyboard": "スクリーンキーボード",
    "DATA PROCESSING": "データ処理",
    "Calculator": "電卓",
    "Calculator+": "電卓+",
    "Tinypad": "TinyPad",
    "CodeEdit": "コード編集",
    "Table processor": "表計算",
    "Graph builder": "グラフ作成",
    "Hex editor": "16進エディタ",
    "Unarchiver Unz": "展開ツール Unz",
    "NETWORK": "ネットワーク",
    "Clients": "クライアント",
    "Servers": "サーバ",
    "Network devices": "ネットワークデバイス",
    "Network status": "ネットワーク状態",
    "CLIENTS": "クライアント",
    "IRC": "IRC",
    "FTP": "FTP",
    "TFTP": "TFTP",
    "Ping": "Ping",
    "Telnet": "Telnet",
    "Synergy": "Synergy",
    "DNS lookup": "DNS 検索",
    "VNC Viewer": "VNC ビューア",
    "HTTPGet": "HTTPGet",
    "Downloader": "ダウンローダ",
    "WebView Browser": "WebView ブラウザ",
    "NetSurf": "NetSurf",
    "SERVERS": "サーバ",
    "OTHER": "その他",
    "Emulators*": "エミュレータ*",
    "Analog clock": "アナログ時計",
    "Binary clock": "バイナリクロック",
    "FB2 Reader": "FB2 リーダ",
    "Timer": "タイマ",
    "Screenshooter": "スクリーンショット",
    "Easyshot": "簡易スクリーンショット",
    "RTF reader": "RTF リーダ",
}


def parse_master(path):
    """Return the list of sections of the english menu."""
    with open(path, "rb") as handle:
        data = handle.read()
    sections = []
    current = None
    for raw in data.split(b"\r\n"):
        line = raw.decode("cp866")
        if not line:
            continue
        if line.startswith("#"):
            body = line[1:].strip()
            if not body or body.startswith("#"):
                continue
            number, _, title = body.partition(" ")
            title = title.strip()
            if title.startswith("****"):
                title = title[4:].strip()
            current = {"number": number, "title": title, "items": []}
            sections.append(current)
            continue
        if current is None or "|" not in line:
            continue
        head, _, tail = line.partition("|")
        fields = head.split(" ")
        icon = fields[0]
        caption = " ".join(fields[1:]).strip()
        marker = ""
        if caption.endswith(">"):
            caption = caption[:-1].strip()
            marker = ">"
        current["items"].append({"icon": icon, "caption": caption,
                                 "marker": marker, "path": tail.strip()})
    return sections


def build(sections, table):
    """Build the localized menu."""
    out = bytearray()
    for section in sections:
        title = table.get(section["title"], section["title"])
        out += ("#%s **** %s\r\n" % (section["number"], title)).encode("utf-8")
        for item in section["items"]:
            caption = table.get(item["caption"], item["caption"])
            if item["marker"]:
                caption += " " + item["marker"]
            out += ("%s %s" % (item["icon"], caption)).encode("utf-8")
            out += b"\x00"
            out += ("|" + item["path"]).encode("utf-8")
            out += b"\r\n"
    # the menu program looks for the '##' marker to find the end of the file
    out += b"##\r\n"
    return bytes(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--master", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--lang", required=True, choices=["zh_CN", "ja_JP"])
    args = parser.parse_args()

    table = ZH if args.lang == "zh_CN" else JA
    sections = parse_master(args.master)
    data = build(sections, table)
    with open(args.out, "wb") as handle:
        handle.write(data)
    print("%s: %d bytes, %d sections" % (args.out, len(data), len(sections)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
