# C01 · PC1 到 PC2 的 IPv4 报文样例

先用 small 做单包联调，再用 large 检查源端分片。每份 JSON 对应一份同名 .bin，二者表示同一个分片前的 IPv4 数据报。.bin 从 IPv4 首部开始，不含以太网帧头。

| 样例 | 载荷生成方式 | 载荷长度 B | IP 总长度 B | 首部校验和 |
| --- | --- | ---: | ---: | --- |
| small | Hello, IPv4! 的 UTF-8 字节，无换行 | 12 | 32 | 0xF48B |
| large | 从 0 开始，第 i 个字节为 i % 256 | 4000 | 4020 | 0xE4F6 |

## 读取约定

- 源地址 192.168.1.2，目的地址 192.168.3.2。初始 TTL 为 64，DF 和 MF 均为 0。协议号选用 253 作为实验值，载荷不含 TCP 或 UDP 首部。
- 二进制多字节字段均用网络字节序（大端）。ihl 按 32 位字计，5 表示 20 B。total_length 包含首部和载荷，单位为字节。fragment_offset 以 8 B 为单位。
- JSON 的 payload_base64 解码后仅为载荷。checksum 是首部校验和的十进制整数。packet_id 是样例标识，不写入二进制。线上标识字段为 identification。
- JSON 字段名暂供第 2 天与 B、D 核对。A 可对照首部字段展示。原始报文未分片，省略 parent_id。

## 联调预期

默认出口 MTU 1500 B。small 经过 R1、R2 后 TTL 依次为 63、62。large 在源端分为三片，载荷分别为 1480、1480、1040 B，偏移分别为 0、185、370，MF 分别为 1、1、0。重组后应逐字节还原 large.bin 的第 20 字节偏移起的全部内容。

从项目根目录运行 `python -m unittest discover -s tests -p test_c01.py -v` 可核对样例文件。该检查只验证输入数据，以上转发与分片结果是设计预期。
