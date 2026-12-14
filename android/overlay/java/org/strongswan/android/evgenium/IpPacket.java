/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import java.net.InetAddress;
import java.net.UnknownHostException;

/**
 * Pure-Java IPv4 / TCP / UDP / ICMPv4 / minimal IPv6 packet parser, builder, and checksum helper.
 * Uses modular 32-bit signed-difference arithmetic for TCP sequence and acknowledgment numbers.
 */
public final class IpPacket {
  public static final int PROTO_ICMP = 1;
  public static final int PROTO_TCP = 6;
  public static final int PROTO_UDP = 17;

  public static final int TCP_FIN = 0x01;
  public static final int TCP_SYN = 0x02;
  public static final int TCP_RST = 0x04;
  public static final int TCP_PSH = 0x08;
  public static final int TCP_ACK = 0x10;
  public static final int TCP_URG = 0x20;

  private IpPacket() {}

  public static int version(byte[] buf, int len) {
    if (buf == null || len < 1 || buf.length < len) return -1;
    return (buf[0] >>> 4) & 0x0F;
  }

  public static int u16(byte[] buf, int off) {
    return ((buf[off] & 0xFF) << 8) | (buf[off + 1] & 0xFF);
  }

  public static void putU16(byte[] buf, int off, int value) {
    buf[off] = (byte) ((value >>> 8) & 0xFF);
    buf[off + 1] = (byte) (value & 0xFF);
  }

  public static int i32(byte[] buf, int off) {
    return ((buf[off] & 0xFF) << 24)
        | ((buf[off + 1] & 0xFF) << 16)
        | ((buf[off + 2] & 0xFF) << 8)
        | (buf[off + 3] & 0xFF);
  }

  public static void putI32(byte[] buf, int off, int value) {
    buf[off] = (byte) ((value >>> 24) & 0xFF);
    buf[off + 1] = (byte) ((value >>> 16) & 0xFF);
    buf[off + 2] = (byte) ((value >>> 8) & 0xFF);
    buf[off + 3] = (byte) (value & 0xFF);
  }

  public static boolean isIpv4(byte[] buf, int len) {
    if (buf == null || len < 20 || buf.length < len) return false;
    if (((buf[0] >>> 4) & 0x0F) != 4) return false;
    int ihl = ihlBytes(buf);
    if (ihl < 20 || ihl > len) return false;
    int totalLen = totalLength(buf);
    return totalLen >= ihl && totalLen <= len;
  }

  public static int ihlBytes(byte[] buf) {
    return (buf[0] & 0x0F) * 4;
  }

  public static int totalLength(byte[] buf) {
    return u16(buf, 2);
  }

  public static int protocol(byte[] buf) {
    return buf[9] & 0xFF;
  }

  public static int srcIp(byte[] buf) {
    return i32(buf, 12);
  }

  public static int dstIp(byte[] buf) {
    return i32(buf, 16);
  }

  public static boolean isFragmented(byte[] buf) {
    return (u16(buf, 6) & 0x3FFF) != 0;
  }

  public static boolean isTcp(byte[] buf, int len) {
    if (!isIpv4(buf, len) || protocol(buf) != PROTO_TCP || isFragmented(buf)) return false;
    int ihl = ihlBytes(buf);
    int totalLen = totalLength(buf);
    if (totalLen < ihl + 20) return false;
    int tcpHdrLen = tcpHeaderLen(buf, ihl);
    return tcpHdrLen >= 20 && ihl + tcpHdrLen <= totalLen;
  }

  public static boolean isUdp(byte[] buf, int len) {
    if (!isIpv4(buf, len) || protocol(buf) != PROTO_UDP || isFragmented(buf)) return false;
    int ihl = ihlBytes(buf);
    int totalLen = totalLength(buf);
    if (totalLen < ihl + 8) return false;
    int udpLen = udpLength(buf, ihl);
    return udpLen >= 8 && ihl + udpLen <= totalLen;
  }

  public static int srcPort(byte[] buf, int ihl) {
    return u16(buf, ihl);
  }

  public static int dstPort(byte[] buf, int ihl) {
    return u16(buf, ihl + 2);
  }

  public static int tcpSeq(byte[] buf, int ihl) {
    return i32(buf, ihl + 4);
  }

  public static int tcpAck(byte[] buf, int ihl) {
    return i32(buf, ihl + 8);
  }

  public static int tcpHeaderLen(byte[] buf, int ihl) {
    return ((buf[ihl + 12] >>> 4) & 0x0F) * 4;
  }

  public static int tcpFlags(byte[] buf, int ihl) {
    return buf[ihl + 13] & 0xFF;
  }

  public static int tcpWindow(byte[] buf, int ihl) {
    return u16(buf, ihl + 14);
  }

  /**
   * Parses RFC 7323 TCP Window Scale option from TCP header options.
   * Returns shift count clamped to [0, 14], or -1 if no WS option is present.
   */
  public static int parseTcpWindowScale(byte[] buf, int ihl, int totalLen) {
    int hdrLen = tcpHeaderLen(buf, ihl);
    int optStart = ihl + 20;
    int optEnd = Math.min(totalLen, ihl + hdrLen);
    int pos = optStart;
    while (pos < optEnd) {
      int kind = buf[pos] & 0xFF;
      if (kind == 0) {
        break; // End of Option List
      }
      if (kind == 1) {
        pos++; // NOP
        continue;
      }
      if (pos + 1 >= optEnd) break;
      int optLen = buf[pos + 1] & 0xFF;
      if (optLen < 2 || pos + optLen > optEnd) break;
      if (kind == 3 && optLen == 3) {
        int shift = buf[pos + 2] & 0xFF;
        return Math.min(14, shift);
      }
      pos += optLen;
    }
    return -1;
  }

  public static int udpLength(byte[] buf, int ihl) {
    return u16(buf, ihl + 4);
  }

  public static boolean isIpv6(byte[] buf, int len) {
    if (buf == null || len < 40 || buf.length < len) return false;
    if (((buf[0] >>> 4) & 0x0F) != 6) return false;
    int payloadLen = u16(buf, 4);
    return 40 + payloadLen <= len;
  }

  public static int ipv6NextHeader(byte[] buf) {
    return buf[6] & 0xFF;
  }

  public static byte[] ipv6SrcAddr(byte[] buf) {
    byte[] out = new byte[16];
    System.arraycopy(buf, 8, out, 0, 16);
    return out;
  }

  public static byte[] ipv6DstAddr(byte[] buf) {
    byte[] out = new byte[16];
    System.arraycopy(buf, 24, out, 0, 16);
    return out;
  }

  // Modular 32-bit TCP sequence number comparisons
  public static boolean seqLt(int a, int b) {
    return (a - b) < 0;
  }

  public static boolean seqLe(int a, int b) {
    return (a - b) <= 0;
  }

  public static boolean seqGt(int a, int b) {
    return (a - b) > 0;
  }

  public static boolean seqGe(int a, int b) {
    return (a - b) >= 0;
  }

  public static int seqDiff(int a, int b) {
    return a - b;
  }

  public static boolean verifyIpv4HeaderChecksum(byte[] buf, int ihl) {
    return checksum(buf, 0, ihl) == 0;
  }

  public static boolean verifyTcpChecksum(byte[] buf, int ihl, int totalLen) {
    int tcpLen = totalLen - ihl;
    if (tcpLen < 20) return false;
    return transportChecksum(srcIp(buf), dstIp(buf), PROTO_TCP, buf, ihl, tcpLen) == 0;
  }

  public static boolean verifyUdpChecksum(byte[] buf, int ihl, int totalLen) {
    int udpLen = udpLength(buf, ihl);
    if (udpLen < 8 || ihl + udpLen > totalLen) return false;
    if (u16(buf, ihl + 6) == 0) return true; // Optional in IPv4
    return transportChecksum(srcIp(buf), dstIp(buf), PROTO_UDP, buf, ihl, udpLen) == 0;
  }

  public static int checksum(byte[] buf, int off, int len) {
    return finishChecksum(checksumSum(0L, buf, off, len));
  }

  public static int transportChecksum(
      int srcIp, int dstIp, int proto, byte[] buf, int off, int len) {
    long sum = 0;
    sum += ((srcIp >>> 16) & 0xFFFFL) + (srcIp & 0xFFFFL);
    sum += ((dstIp >>> 16) & 0xFFFFL) + (dstIp & 0xFFFFL);
    sum += (proto & 0xFFL);
    sum += (len & 0xFFFFL);
    sum = checksumSum(sum, buf, off, len);
    return finishChecksum(sum);
  }

  private static long checksumSum(long sum, byte[] buf, int off, int len) {
    int i = 0;
    while (i + 1 < len) {
      sum += ((buf[off + i] & 0xFFL) << 8) | (buf[off + i + 1] & 0xFFL);
      i += 2;
    }
    if (i < len) {
      sum += (buf[off + i] & 0xFFL) << 8;
    }
    return sum;
  }

  private static int finishChecksum(long sum) {
    while ((sum >>> 16) != 0) {
      sum = (sum & 0xFFFFL) + (sum >>> 16);
    }
    return (~((int) sum)) & 0xFFFF;
  }

  public static byte[] buildTcpPacket(
      int srcIp,
      int dstIp,
      int srcPort,
      int dstPort,
      int seq,
      int ack,
      int flags,
      int window,
      byte[] options,
      byte[] payload,
      int payloadOff,
      int payloadLen) {
    int optLen = options == null ? 0 : options.length;
    if ((optLen & 3) != 0) {
      throw new IllegalArgumentException("TCP options must be 4-byte aligned");
    }
    int safePayloadLen = payload == null ? 0 : Math.max(0, payloadLen);
    int tcpHdrLen = 20 + optLen;
    int totalLen = 20 + tcpHdrLen + safePayloadLen;
    byte[] pkt = new byte[totalLen];

    // IPv4 header
    pkt[0] = 0x45; // v4, IHL=5
    pkt[1] = 0x00;
    putU16(pkt, 2, totalLen);
    putU16(pkt, 4, 0);
    putU16(pkt, 6, 0x4000); // Don't Fragment
    pkt[8] = 64; // TTL
    pkt[9] = PROTO_TCP;
    putU16(pkt, 10, 0);
    putI32(pkt, 12, srcIp);
    putI32(pkt, 16, dstIp);
    putU16(pkt, 10, checksum(pkt, 0, 20));

    // TCP header
    int t = 20;
    putU16(pkt, t, srcPort);
    putU16(pkt, t + 2, dstPort);
    putI32(pkt, t + 4, seq);
    putI32(pkt, t + 8, ack);
    pkt[t + 12] = (byte) ((tcpHdrLen / 4) << 4);
    pkt[t + 13] = (byte) (flags & 0x3F);
    putU16(pkt, t + 14, Math.max(0, Math.min(65535, window)));
    putU16(pkt, t + 16, 0);
    putU16(pkt, t + 18, 0);
    if (optLen > 0) {
      System.arraycopy(options, 0, pkt, t + 20, optLen);
    }
    if (safePayloadLen > 0) {
      System.arraycopy(payload, payloadOff, pkt, t + tcpHdrLen, safePayloadLen);
    }
    int tcpSum = transportChecksum(srcIp, dstIp, PROTO_TCP, pkt, t, tcpHdrLen + safePayloadLen);
    putU16(pkt, t + 16, tcpSum);
    return pkt;
  }

  public static byte[] buildUdpPacket(
      int srcIp,
      int dstIp,
      int srcPort,
      int dstPort,
      byte[] payload,
      int payloadOff,
      int payloadLen) {
    int safeLen = payload == null ? 0 : Math.max(0, payloadLen);
    int udpLen = 8 + safeLen;
    int totalLen = 20 + udpLen;
    byte[] pkt = new byte[totalLen];

    // IPv4 header
    pkt[0] = 0x45;
    pkt[1] = 0x00;
    putU16(pkt, 2, totalLen);
    putU16(pkt, 4, 0);
    putU16(pkt, 6, 0x4000);
    pkt[8] = 64;
    pkt[9] = PROTO_UDP;
    putU16(pkt, 10, 0);
    putI32(pkt, 12, srcIp);
    putI32(pkt, 16, dstIp);
    putU16(pkt, 10, checksum(pkt, 0, 20));

    // UDP header
    int u = 20;
    putU16(pkt, u, srcPort);
    putU16(pkt, u + 2, dstPort);
    putU16(pkt, u + 4, udpLen);
    putU16(pkt, u + 6, 0);
    if (safeLen > 0) {
      System.arraycopy(payload, payloadOff, pkt, u + 8, safeLen);
    }
    int udpSum = transportChecksum(srcIp, dstIp, PROTO_UDP, pkt, u, udpLen);
    if (udpSum == 0) udpSum = 0xFFFF;
    putU16(pkt, u + 6, udpSum);
    return pkt;
  }

  /**
   * Builds an ICMPv4 Destination Unreachable message (e.g., type=3, code=3 Port Unreachable)
   * quoting the original IPv4 header + up to 8 bytes of original payload per RFC 792.
   */
  public static byte[] buildIcmpUnreachable(byte[] origPacket, int origLen, int type, int code) {
    if (!isIpv4(origPacket, origLen)) return null;
    int origIhl = ihlBytes(origPacket);
    int origTotal = totalLength(origPacket);
    int quoteLen = Math.min(origTotal, origIhl + 8);
    int icmpLen = 8 + quoteLen;
    int totalLen = 20 + icmpLen;
    byte[] pkt = new byte[totalLen];

    int srcIp = dstIp(origPacket);
    int dstIp = srcIp(origPacket);

    pkt[0] = 0x45;
    pkt[1] = 0x00;
    putU16(pkt, 2, totalLen);
    putU16(pkt, 4, 0);
    putU16(pkt, 6, 0x4000);
    pkt[8] = 64;
    pkt[9] = PROTO_ICMP;
    putU16(pkt, 10, 0);
    putI32(pkt, 12, srcIp);
    putI32(pkt, 16, dstIp);
    putU16(pkt, 10, checksum(pkt, 0, 20));

    int c = 20;
    pkt[c] = (byte) (type & 0xFF);
    pkt[c + 1] = (byte) (code & 0xFF);
    putU16(pkt, c + 2, 0);
    putI32(pkt, c + 4, 0);
    System.arraycopy(origPacket, 0, pkt, c + 8, quoteLen);
    putU16(pkt, c + 2, checksum(pkt, c, icmpLen));
    return pkt;
  }

  public static int ipv4ToInt(byte[] addr) {
    if (addr == null || addr.length != 4) {
      throw new IllegalArgumentException("Expected 4-byte IPv4 address");
    }
    return i32(addr, 0);
  }

  public static byte[] intToIpv4Bytes(int ip) {
    return new byte[] {
      (byte) ((ip >>> 24) & 0xFF),
      (byte) ((ip >>> 16) & 0xFF),
      (byte) ((ip >>> 8) & 0xFF),
      (byte) (ip & 0xFF)
    };
  }

  public static InetAddress intToInet4(int ip) {
    try {
      return InetAddress.getByAddress(intToIpv4Bytes(ip));
    } catch (UnknownHostException e) {
      throw new IllegalStateException(e);
    }
  }

  public static String intToIpv4String(int ip) {
    return ((ip >>> 24) & 0xFF)
        + "."
        + ((ip >>> 16) & 0xFF)
        + "."
        + ((ip >>> 8) & 0xFF)
        + "."
        + (ip & 0xFF);
  }

  /**
   * Returns true for VPN-internal, loopback, multicast, or unspecified/broadcast IPv4 addresses:
   * 10.77.0.0/24, 172.29.246.0/30, 172.29.247.0/30, 198.18.254.0/30, 127.0.0.0/8, 224.0.0.0/4.
   */
  public static boolean isReservedOrVpnInternal(int ip) {
    if ((ip & 0xFFFFFF00) == 0x0A4D0000) return true; // 10.77.0.0/24
    if ((ip & 0xFFFFFFFC) == 0xAC1DF600) return true; // 172.29.246.0/30
    if ((ip & 0xFFFFFFFC) == 0xAC1DF700) return true; // 172.29.247.0/30
    if ((ip & 0xFFFFFFFC) == 0xC612FE00) return true; // 198.18.254.0/30
    if ((ip & 0xFF000000) == 0x7F000000) return true; // 127.0.0.0/8
    if ((ip & 0xF0000000) == 0xE0000000) return true; // 224.0.0.0/4 (multicast)
    return ip == 0 || ip == -1;
  }
}
