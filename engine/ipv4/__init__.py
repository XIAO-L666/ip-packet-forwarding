"""C02 的输入和输出均为 IPv4 数据报，不含链路层帧头。"""

from .codec import TTLExpired, decode_ipv4, decrement_ttl, encode_ipv4, header_checksum
from .fragmentation import FragmentationNeeded, fragment_packet, plan_fragments
from .adapter import Ipv4Fragmenter
from .reassembly import FragmentConflict, Reassembler

__all__ = [
    "Ipv4Fragmenter", "FragmentConflict", "Reassembler",
    "TTLExpired", "decode_ipv4", "decrement_ttl", "encode_ipv4", "header_checksum",
    "FragmentationNeeded", "fragment_packet", "plan_fragments",
]
