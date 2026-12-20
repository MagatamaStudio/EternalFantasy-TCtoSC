# Eternal Fantasy 汉化工具链说明

本目录包含《エターナルファンタジー》（*Eternal Fantasy*，CIRCUS 引擎 `ef` / `0x466A`）的文本与图像**解包 / 导出 / 导入 / 回封**工具链。

---

## 目录结构

* `_tools/mes_tool.py`：`.mes` 剧情/系统脚本导出与回封工具（669/669 文件已通过字节级往返校验，支持精确重算跳转表）。
* `_tools/battle_dat_tool.py`：`AdvData/battle/BattleSetting/*.dat` 战斗配置表解码与回封工具（6/6 文件已通过字节级往返校验）。
* `_tools/msg_tool/msg_tool.exe`：`.CRX` 图片与 `.PCK` 封包的导出、导入、解包与重打包工具。
* `一键工具.bat`：交互式一键批处理菜单，支持自动防呆备份、错误日志落盘、批量导出/解包与全量回封。
* `work/`（运行 bat 时自动创建）：存放导出后的 JSON、TXT、PNG、解包后的 PCK 目录，以及错误日志（`work/logs/`）。
* `backup/`（运行 bat 回封前自动创建）：按需备份原始 `AdvData` 文件。

> 说明：早期用于单独处理 `music` / `map_battle` / `btl_tutorial` 的 `日文脚本工具.bat` 功能已被新版 `一键工具.bat` 完全覆盖，统一使用 `一键工具.bat` 即可。

---

## 使用方式一：一键菜单（推荐）

双击运行根目录下的 `一键工具.bat`，按数字或字母菜单选择操作：

1. **导出全部 `.mes` 脚本** → `work/mes_json/`（可选择 `auto` / `gbk` / `cp932`，留空默认 `auto`）
2. **回封全部 `.mes` 脚本** ← `work/mes_json/`（默认输出 `gbk`，与当前 `game.exe` 的 `黑体` + `GB2312_CHARSET` 一致）
3. **解码 `BattleSetting/*.dat`** → `work/battle_txt/`（留空默认 `auto`）
4. **回封 `BattleSetting/*.dat`** ← `work/battle_txt/`
5. **导出单个或全部 `.CRX` 图片** → `work/img_png/`
6. **回封单个或全部 `.CRX` 图片** ← `work/img_png/`
7. **解包单个 `.PCK` 封包** → `work/pck_unpacked/`
8. **重打包单个 `.PCK` 封包** ← `work/pck_unpacked/`
9. **备份原始资源** → `backup/AdvData/`
* **`A` 全量一键回封**：写回前自动防呆检查备份，并依次回封 `.mes` 与 `BattleSetting`。
* **`E` 全量一键导出**：按指定编码依次导出全部 `.mes` 与 `BattleSetting`。

### 防呆与错误日志说明
* **写回前自动防呆**：执行 `.mes` 或 `BattleSetting` 回封前，会自动检查 `backup\AdvData\MES` 是否存在（不存在时提示自动备份），并校验对应的 `work\mes_json\*.json` / `work\battle_txt\*.txt` 是否存在，避免空跑或误覆盖。
* **错误提示与日志落盘**：批量导出/回封 `.mes` 时若出现失败文件，终端会直接打印 `[失败] 文件名` 并统计跳过数量；详细报错信息会自动写入：
  * `work\logs\mes_export_errors.log`
  * `work\logs\mes_import_errors.log`

---

## 使用方式二：命令行手动调用

### 1. `.mes` 脚本（剧情 / 系统文本）

```powershell
# 导出（已有繁体中文的脚本用 gbk，剩余日文脚本用 cp932）
python _tools\mes_tool.py export AdvData\MES\s000120arc01.mes work\mes_json\s000120arc01.json --encoding gbk
python _tools\mes_tool.py export AdvData\MES\btl_tutorial.mes work\mes_json\btl_tutorial.json --encoding cp932

# 编辑 JSON 中每个条目的 "message" 字段后回封
python _tools\mes_tool.py import AdvData\MES\s000120arc01.mes work\mes_json\s000120arc01.json AdvData\MES\s000120arc01.mes --out-encoding gbk
```

### 2. `BattleSetting/*.dat`（战斗配置表）

```powershell
# 批量解码为 UTF-8 文本（日文文件可改用 --encoding cp932）
python _tools\battle_dat_tool.py decode-dir AdvData\battle\BattleSetting work\battle_txt --encoding gbk

# 批量编码回 .dat
python _tools\battle_dat_tool.py encode-dir work\battle_txt AdvData\battle\BattleSetting --encoding gbk
```

### 3. `.CRX` 图片

```powershell
# 导出为 PNG
.\_tools\msg_tool\msg_tool.exe export -t circus-crx AdvData\GRP\SYSTEM\title_chip.CRX work\img_png\title_chip.png

# 导入修改后的 PNG 回封为 CRX
.\_tools\msg_tool\msg_tool.exe import -t circus-crx AdvData\GRP\SYSTEM\title_chip.CRX work\img_png\title_chip.png AdvData\GRP\SYSTEM\title_chip.CRX
```

### 4. `.PCK` 封包

```powershell
# 解包
.\_tools\msg_tool\msg_tool.exe unpack -t circus-pck AdvData\GRP\TITLE_SD_1.PCK work\pck_unpacked\TITLE_SD_1

# 修改内部 CRX 后重打包（注意指向解包出的内层子目录，如 MKPCK）
.\_tools\msg_tool\msg_tool.exe pack -t circus-pck work\pck_unpacked\TITLE_SD_1\MKPCK AdvData\GRP\TITLE_SD_1.PCK
```

---

## 解包与封包思路（技术原理）

### 1. 引擎识别与现状分析
* **引擎**：通过 `game.exe` 版本信息（`CompanyName: CIRCUS`、`ProductName: エターナルファンタジー`、`OriginalFilename: EF.EXE`）、导入表（`d3d9.dll` / `d3dx9_43.dll` / `DSOUND.dll`）以及 `AdvData/` 资源魔数（`CRXG`、`XPCM`），确认为 **CIRCUS 自研引擎**（`ef` / `0x466A` 分支）。
* **字体与编码现状**：检查 `game.exe` 的 `CreateFontA` 调用点后确认，5 处字体创建均已改为 **`黑体` + `0x86`（`GB2312_CHARSET`）**，且 669 个 `.mes` 中已有 635 个为 GBK 繁体中文（31 个为 CP932 日文，3 个无文本/极小文件），`BattleItemData.dat` / `BattleMagicInit.dat` 也已是 GBK。因此无需额外编写转码 Hook DLL，回封文本统一使用 `gbk` 即可。

### 2. `.mes` 剧情/系统脚本（自研 `_tools/mes_tool.py`）
* **文件结构**：`[u32 跳转数量 N]` + `[N × u32 跳转偏移表]` + `[代码区]`（跳转偏移相对于 `code_start = 4 + N * 4`）。
* **代码区指令**：前 3 字节为版本标识（`0x466A`）+ 1 字节标志；随后按 `ef` 操作码表线性切分：
  * `0x00..0x28`：`[op][u8][u8]`（3 字节）
  * `0x29`：`[op]`（1 字节）
  * `0x2A..0x2F`：`[op][u8][cstr\0]`
  * `0x30..0x4A`：`[op][cstr\0]`（`0x46` 为明文文本）
  * `0x4B..0x4E`：`[op][enc_cstr\0]`（加密文本，`0x4C` 为人名，解密为 `(b + 0x20) & 0xFF`，加密为 `(b - 0x20) & 0xFF`）
  * `0x4F..0xFF`：`[op][u16 × 4]`（9 字节）
* **避坑点**：现成工具 `msg-tool` 在回封部分文件（如 `s000120arc01.mes`、`btl_tutorial.mes`）时会报错 `Can't map an offset inside a changed section`，原因是这些文件的跳转表直接指向加密文本指令（`0x4D`）首字节；同时其 `import` 阶段会忽略 `-e gbk` 并按 Shift-JIS 输出警告。`_tools/mes_tool.py` 改为按 token 记录 `old_offset -> new_offset` 映射表，回封时精确重算每一条跳转偏移，669/669 文件通过字节级无损往返校验。

### 3. `AdvData/battle/BattleSetting/*.dat` 战斗配置表（自研 `_tools/battle_dat_tool.py`）
* **文件结构**：前两行为明文 ASCII 头（如 `CNV_BATTLE`、`ITEMDATA`、`CASTOFF`、`UNST` 等）；从第 3 行起，每行除换行符（`CR`/`LF`）外的每个字节均做了 `+1` 偏移混淆。
* **解包/回封方式**：逐行对第 3 行及之后的非换行字节做 `-1`（解包）或 `+1`（回封）模 256 运算，6/6 文件通过字节级无损往返校验。

### 4. `.CRX` 图片与 `.PCK` 封包（复用 `msg_tool.exe`）
* **`.CRX` 图片**：排查 `AdvData/` 下全部 4,137 个 `.CRX` 文件，均为 `CRXG v2`（`bpp=0` 24 位或 `bpp=1` 32 位，`flags=1`，内部为 zlib `78 DA` 压缩），完全在 `msg-tool` 支持范围内，直接用 `export/import -t circus-crx` 转换 PNG 与回封。
* **`.PCK` 封包**：文件头为 `[u32 数量][N × (offset, size) 索引表][文件名区][数据区]`，直接用 `msg-tool` 的 `unpack/pack -t circus-pck` 处理；注意重打包时输入目录需指向解包后的内层子目录（如 `MKPCK`）。

---

## 注意事项

* **编码说明**：当前 `game.exe` 的 5 处 `CreateFontA` 已改为 `黑体` + `0x86`（`GB2312_CHARSET`），因此回封文本统一使用 `gbk` 即可正常显示中文。
* **为什么 `.mes` 不用 `msg-tool` 回封**：`msg-tool` 在处理部分跳转表直接指向文本指令首字节（`0x4D`）的文件（如 `s000120arc01.mes`、`btl_tutorial.mes`）时会报错 `Can't map an offset inside a changed section`，且 `import` 阶段会忽略 `-e gbk`；改用 `_tools/mes_tool.py` 可避免这些问题。
* **实机验证**：如果修改后的文本长度与原文差异较大，回封后建议进游戏过一遍对应剧情与选项，确认换行与分支跳转正常。