"""C02 的输入和输出均为 IPv4 数据报，不含链路层帧头。"""

from .codec import TTLExpired, decode_ipv4, decrement_ttl, encode_ipv4, header_checksum
from .fragmentation import FragmentationNeeded, fragment_packet, plan_fragments
from .adapter import Ipv4Fragmenter
from .nat import StaticNAT
from .napt import NAPT
from .icmp import build_icmp_error, icmp_checksum
from .reassembly import FragmentConflict, Reassembler

__all__ = [
    "StaticNAT",
    "NAPT",
    "build_icmp_error", "icmp_checksum",
    "Ipv4Fragmenter", "FragmentConflict", "Reassembler",
    "TTLExpired", "decode_ipv4", "decrement_ttl", "encode_ipv4", "header_checksum",
    "FragmentationNeeded", "fragment_packet", "plan_fragments",
]
