/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import static org.junit.Assert.*;

import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Base64;
import java.util.Collections;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.Test;

public class ProxyClientAndPacketTest {

  private static final ProxyClient.SocketProtector ALLOW_PROTECT =
      new ProxyClient.SocketProtector() {
        @Override
        public boolean protect(Socket socket) {
          return true;
        }

        @Override
        public boolean protect(DatagramSocket socket) {
          return true;
        }
      };

  private static final ProxyClient.AddressResolver LOOPBACK_RESOLVER =
      host -> new InetAddress[] {InetAddress.getByName("127.0.0.1")};

  private static int ip(int a, int b, int c, int d) {
    return ((a & 0xFF) << 24) | ((b & 0xFF) << 16) | ((c & 0xFF) << 8) | (d & 0xFF);
  }

  @Test
  public void ipPacketChecksumsWraparoundAndReservedRanges() {
    int src = ip(10, 77, 0, 2);
    int dst = ip(93, 184, 216, 34);
    byte[] opts = new byte[] {0x02, 0x04, 0x04, (byte) 0xD8, 0x01, 0x03, 0x03, 0x07};
    byte[] payload = "hello".getBytes(StandardCharsets.US_ASCII);
    byte[] tcpPkt =
        IpPacket.buildTcpPacket(
            src,
            dst,
            51234,
            443,
            0xFFFFFFF0,
            0x00000010,
            IpPacket.TCP_SYN | IpPacket.TCP_ACK,
            65535,
            opts,
            payload,
            0,
            payload.length);

    assertTrue(IpPacket.isTcp(tcpPkt, tcpPkt.length));
    assertTrue(IpPacket.verifyIpv4HeaderChecksum(tcpPkt, IpPacket.ihlBytes(tcpPkt)));
    assertTrue(
        IpPacket.verifyTcpChecksum(
            tcpPkt, IpPacket.ihlBytes(tcpPkt), IpPacket.totalLength(tcpPkt)));
    assertEquals(7, IpPacket.parseTcpWindowScale(tcpPkt, 20, tcpPkt.length));

    byte[] noWsPkt =
        IpPacket.buildTcpPacket(
            src, dst, 51234, 443, 1, 0, IpPacket.TCP_SYN, 65535, null, null, 0, 0);
    assertEquals(-1, IpPacket.parseTcpWindowScale(noWsPkt, 20, noWsPkt.length));

    byte[] udpPkt =
        IpPacket.buildUdpPacket(src, dst, 40000, 53, payload, 0, payload.length);
    assertTrue(IpPacket.isUdp(udpPkt, udpPkt.length));
    assertTrue(IpPacket.verifyIpv4HeaderChecksum(udpPkt, 20));
    assertTrue(IpPacket.verifyUdpChecksum(udpPkt, 20, udpPkt.length));

    byte[] icmp = IpPacket.buildIcmpUnreachable(udpPkt, udpPkt.length, 3, 3);
    assertNotNull(icmp);
    assertTrue(IpPacket.isIpv4(icmp, icmp.length));
    assertEquals(IpPacket.PROTO_ICMP, IpPacket.protocol(icmp));
    assertEquals(dst, IpPacket.srcIp(icmp));
    assertEquals(src, IpPacket.dstIp(icmp));
    assertEquals(3, icmp[20] & 0xFF);
    assertEquals(3, icmp[21] & 0xFF);
    assertEquals(0, IpPacket.checksum(icmp, 20, icmp.length - 20));

    // Modular 32-bit wraparound arithmetic
    assertTrue(IpPacket.seqLt(0xFFFFFFF0, 0x00000010));
    assertTrue(IpPacket.seqGt(0x00000010, 0xFFFFFFF0));
    assertEquals(32, IpPacket.seqDiff(0x00000010, 0xFFFFFFF0));
    assertEquals(-32, IpPacket.seqDiff(0xFFFFFFF0, 0x00000010));

    assertTrue(IpPacket.isReservedOrVpnInternal(ip(10, 77, 0, 1)));
    assertTrue(IpPacket.isReservedOrVpnInternal(ip(172, 29, 246, 1)));
    assertTrue(IpPacket.isReservedOrVpnInternal(ip(172, 29, 247, 2)));
    assertTrue(IpPacket.isReservedOrVpnInternal(ip(198, 18, 254, 1)));
    assertTrue(IpPacket.isReservedOrVpnInternal(ip(127, 0, 0, 1)));
    assertTrue(IpPacket.isReservedOrVpnInternal(ip(224, 0, 0, 251)));
    assertFalse(IpPacket.isReservedOrVpnInternal(ip(1, 1, 1, 1)));
    assertFalse(IpPacket.isReservedOrVpnInternal(ip(191, 102, 136, 112)));
  }

  @Test
  public void socks5NoAuthAuthBadAuthAndAllReplyAtypes() throws Exception {
    for (int replyAtyp : new int[] {0x01, 0x03, 0x04}) {
      try (ServerSocket ss = new ServerSocket(0, 8, InetAddress.getByName("127.0.0.1"))) {
        Thread server =
            new Thread(
                () -> {
                  try (Socket c = ss.accept()) {
                    DataInputStream din = new DataInputStream(c.getInputStream());
                    OutputStream out = c.getOutputStream();
                    int ver = din.readUnsignedByte();
                    int nmethods = din.readUnsignedByte();
                    byte[] methods = new byte[nmethods];
                    din.readFully(methods);
                    assertEquals(0x05, ver);
                    out.write(new byte[] {0x05, 0x00});
                    out.flush();

                    byte[] req = new byte[10];
                    din.readFully(req);
                    assertEquals(0x05, req[0]);
                    assertEquals(0x01, req[1]);
                    assertEquals(0x01, req[3]);
                    if (replyAtyp == 0x01) {
                      out.write(new byte[] {0x05, 0x00, 0x00, 0x01, 127, 0, 0, 1, 0x1F, (byte) 0x90});
                    } else if (replyAtyp == 0x03) {
                      out.write(new byte[] {0x05, 0x00, 0x00, 0x03, 4, 't', 'e', 's', 't', 0, 80});
                    } else {
                      byte[] rep = new byte[22];
                      rep[0] = 0x05;
                      rep[3] = 0x04;
                      rep[19] = 1;
                      rep[21] = 80;
                      out.write(rep);
                    }
                    out.flush();

                    byte[] buf = new byte[4];
                    din.readFully(buf);
                    out.write(buf);
                    out.flush();
                  } catch (IOException ignored) {
                  }
                });
        server.start();

        ProxyPolicy.ProxyEntry proxy =
            ProxyPolicy.ProxyEntry.create(
                "NoAuth", ProxyPolicy.PROTOCOL_SOCKS5, false, "127.0.0.1", ss.getLocalPort(), "", "");
        try (ProxyClient.TcpTunnel tunnel =
            ProxyClient.connectTcp(
                proxy, ip(1, 1, 1, 1), 443, 3000, ALLOW_PROTECT, LOOPBACK_RESOLVER)) {
          tunnel.out.write("PING".getBytes(StandardCharsets.US_ASCII));
          tunnel.out.flush();
          byte[] echo = new byte[4];
          new DataInputStream(tunnel.in).readFully(echo);
          assertEquals("PING", new String(echo, StandardCharsets.US_ASCII));
        }
        server.join(2000);
      }
    }

    // Authenticated SOCKS5 (RFC 1929) + bad password rejection
    try (ServerSocket ss = new ServerSocket(0, 8, InetAddress.getByName("127.0.0.1"))) {
      Thread server =
          new Thread(
              () -> {
                for (int round = 0; round < 2; round++) {
                  try (Socket c = ss.accept()) {
                    DataInputStream din = new DataInputStream(c.getInputStream());
                    OutputStream out = c.getOutputStream();
                    din.readUnsignedByte(); // 0x05
                    int nmethods = din.readUnsignedByte();
                    din.readFully(new byte[nmethods]);
                    out.write(new byte[] {0x05, 0x02});
                    out.flush();

                    int authVer = din.readUnsignedByte();
                    assertEquals(0x01, authVer);
                    int ulen = din.readUnsignedByte();
                    byte[] u = new byte[ulen];
                    din.readFully(u);
                    int plen = din.readUnsignedByte();
                    byte[] p = new byte[plen];
                    din.readFully(p);
                    boolean ok =
                        "5mdqkq".equals(new String(u, StandardCharsets.UTF_8))
                            && "KC7Xsq".equals(new String(p, StandardCharsets.UTF_8));
                    out.write(new byte[] {0x01, (byte) (ok ? 0x00 : 0x01)});
                    out.flush();
                    if (!ok) continue;

                    din.readFully(new byte[10]);
                    out.write(new byte[] {0x05, 0x00, 0x00, 0x01, 0, 0, 0, 0, 0, 0});
                    out.flush();
                    out.write("AUTH-OK".getBytes(StandardCharsets.US_ASCII));
                    out.flush();
                  } catch (IOException ignored) {
                  }
                }
              });
      server.start();

      ProxyPolicy.ProxyEntry good =
          ProxyPolicy.ProxyEntry.create(
              "GoodAuth",
              ProxyPolicy.PROTOCOL_SOCKS5,
              false,
              "127.0.0.1",
              ss.getLocalPort(),
              "5mdqkq",
              "KC7Xsq");
      try (ProxyClient.TcpTunnel t =
          ProxyClient.connectTcp(
              good, ip(8, 8, 8, 8), 443, 3000, ALLOW_PROTECT, LOOPBACK_RESOLVER)) {
        byte[] msg = new byte[7];
        new DataInputStream(t.in).readFully(msg);
        assertEquals("AUTH-OK", new String(msg, StandardCharsets.US_ASCII));
      }

      ProxyPolicy.ProxyEntry bad =
          ProxyPolicy.ProxyEntry.create(
              "BadAuth",
              ProxyPolicy.PROTOCOL_SOCKS5,
              false,
              "127.0.0.1",
              ss.getLocalPort(),
              "5mdqkq",
              "wrong");
      try {
        ProxyClient.connectTcp(
            bad, ip(8, 8, 8, 8), 443, 3000, ALLOW_PROTECT, LOOPBACK_RESOLVER);
        fail("Expected auth failure");
      } catch (IOException expected) {
        assertTrue(expected.getMessage().contains("socks5_auth_failed"));
      }
      server.join(2000);
    }

    // protect() failure must fail closed
    ProxyClient.SocketProtector denyProtect =
        new ProxyClient.SocketProtector() {
          @Override
          public boolean protect(Socket socket) {
            return false;
          }

          @Override
          public boolean protect(DatagramSocket socket) {
            return false;
          }
        };
    try {
      ProxyPolicy.ProxyEntry p =
          ProxyPolicy.ProxyEntry.create(
              "Deny", ProxyPolicy.PROTOCOL_SOCKS5, false, "127.0.0.1", 1080, "", "");
      ProxyClient.connectTcp(p, ip(1, 1, 1, 1), 80, 1000, denyProtect, LOOPBACK_RESOLVER);
      fail("Expected protect failure");
    } catch (IOException expected) {
      assertTrue(expected.getMessage().contains("protect"));
    }
  }

  @Test
  public void socks5UdpAssociateAndWrapUnwrap() throws Exception {
    try (DatagramSocket udpRelay = new DatagramSocket(0, InetAddress.getByName("127.0.0.1"));
        ServerSocket tcpCtrl = new ServerSocket(0, 4, InetAddress.getByName("127.0.0.1"))) {
      int relayPort = udpRelay.getLocalPort();
      Thread ctrlServer =
          new Thread(
              () -> {
                try (Socket c = tcpCtrl.accept()) {
                  DataInputStream din = new DataInputStream(c.getInputStream());
                  OutputStream out = c.getOutputStream();
                  din.readUnsignedByte();
                  int nmethods = din.readUnsignedByte();
                  din.readFully(new byte[nmethods]);
                  out.write(new byte[] {0x05, 0x00});
                  out.flush();
                  byte[] req = new byte[10];
                  din.readFully(req);
                  assertEquals(0x03, req[1]);
                  out.write(
                      new byte[] {
                        0x05,
                        0x00,
                        0x00,
                        0x01,
                        0,
                        0,
                        0,
                        0,
                        (byte) (relayPort >>> 8),
                        (byte) (relayPort & 0xFF)
                      });
                  out.flush();
                  // Echo one UDP packet via relay
                  byte[] buf = new byte[512];
                  DatagramPacket dp = new DatagramPacket(buf, buf.length);
                  udpRelay.receive(dp);
                  ProxyClient.UnwrappedUdp in =
                      ProxyClient.unwrapUdpDatagram(dp.getData(), dp.getLength());
                  assertNotNull(in);
                  assertEquals(ip(1, 1, 1, 1), in.srcIp);
                  assertEquals(53, in.srcPort);
                  byte[] reply =
                      ProxyClient.wrapUdpDatagram(
                          in.srcIp, in.srcPort, "DNS-RESP".getBytes(StandardCharsets.US_ASCII), 0, 8);
                  udpRelay.send(
                      new DatagramPacket(reply, reply.length, dp.getAddress(), dp.getPort()));
                  Thread.sleep(200);
                } catch (Exception ignored) {
                }
              });
      ctrlServer.start();

      ProxyPolicy.ProxyEntry proxy =
          ProxyPolicy.ProxyEntry.create(
              "SocksUdp",
              ProxyPolicy.PROTOCOL_SOCKS5,
              false,
              "127.0.0.1",
              tcpCtrl.getLocalPort(),
              "",
              "");
      try (ProxyClient.Socks5UdpSession assoc =
          ProxyClient.openSocks5UdpAssociate(proxy, 3000, ALLOW_PROTECT, LOOPBACK_RESOLVER)) {
        assoc.sendTo(ip(1, 1, 1, 1), 53, "DNS-Q".getBytes(StandardCharsets.US_ASCII), 0, 5);
        byte[] rx = new byte[512];
        DatagramPacket rxPkt = new DatagramPacket(rx, rx.length);
        assoc.udpSocket.setSoTimeout(3000);
        assoc.udpSocket.receive(rxPkt);
        ProxyClient.UnwrappedUdp out =
            ProxyClient.unwrapUdpDatagram(rxPkt.getData(), rxPkt.getLength());
        assertNotNull(out);
        assertEquals("DNS-RESP", new String(out.payload, StandardCharsets.US_ASCII));
      }
      ctrlServer.join(2000);
    }

    // Fragmented SOCKS5 UDP must be dropped
    byte[] frag = ProxyClient.wrapUdpDatagram(ip(1, 1, 1, 1), 53, new byte[] {1, 2}, 0, 2);
    frag[2] = 0x01;
    assertNull(ProxyClient.unwrapUdpDatagram(frag, frag.length));
  }

  @Test
  public void httpConnectBasicAuth407AndOverReadPayloadPreservation() throws Exception {
    try (ServerSocket ss = new ServerSocket(0, 8, InetAddress.getByName("127.0.0.1"))) {
      AtomicReference<String> seenAuth = new AtomicReference<>("");
      Thread server =
          new Thread(
              () -> {
                for (int i = 0; i < 2; i++) {
                  try (Socket c = ss.accept()) {
                    String hdr = ProxyClient.readHttpHeadersExact(c.getInputStream(), 8192);
                    boolean hasAuth = hdr.contains("Proxy-Authorization: Basic ");
                    if (hasAuth) {
                      for (String line : hdr.split("\r\n")) {
                        if (line.startsWith("Proxy-Authorization: Basic ")) {
                          seenAuth.set(line.substring("Proxy-Authorization: Basic ".length()));
                        }
                      }
                      // Coalesce HTTP headers + immediate payload in a single TCP write
                      byte[] combined =
                          ("HTTP/1.1 200 Connection Established\r\nProxy-Agent: test\r\n\r\n"
                                  + "SERVER-BANNER")
                              .getBytes(StandardCharsets.US_ASCII);
                      c.getOutputStream().write(combined);
                      c.getOutputStream().flush();
                    } else {
                      c.getOutputStream()
                          .write(
                              "HTTP/1.1 407 Proxy Authentication Required\r\n\r\n"
                                  .getBytes(StandardCharsets.US_ASCII));
                      c.getOutputStream().flush();
                    }
                  } catch (IOException ignored) {
                  }
                }
              });
      server.start();

      ProxyPolicy.ProxyEntry noCreds =
          ProxyPolicy.ProxyEntry.create(
              "HttpNoAuth",
              ProxyPolicy.PROTOCOL_HTTP_HTTPS,
              false,
              "127.0.0.1",
              ss.getLocalPort(),
              "",
              "");
      try {
        ProxyClient.connectTcp(
            noCreds, ip(93, 184, 216, 34), 443, 3000, ALLOW_PROTECT, LOOPBACK_RESOLVER);
        fail("Expected 407");
      } catch (ProxyClient.HttpStatusException e) {
        assertEquals(407, e.statusCode);
      }

      ProxyPolicy.ProxyEntry withCreds =
          ProxyPolicy.ProxyEntry.create(
              "HttpAuth",
              ProxyPolicy.PROTOCOL_HTTP_HTTPS,
              false,
              "127.0.0.1",
              ss.getLocalPort(),
              "alice",
              "secret");
      try (ProxyClient.TcpTunnel tunnel =
          ProxyClient.connectTcp(
              withCreds, ip(93, 184, 216, 34), 443, 3000, ALLOW_PROTECT, LOOPBACK_RESOLVER)) {
        String expectedB64 =
            Base64.getEncoder().encodeToString("alice:secret".getBytes(StandardCharsets.UTF_8));
        assertEquals(expectedB64, seenAuth.get());
        byte[] banner = new byte["SERVER-BANNER".length()];
        new DataInputStream(tunnel.in).readFully(banner);
        assertEquals("SERVER-BANNER", new String(banner, StandardCharsets.US_ASCII));
      }
      server.join(2000);
    }
  }

  @Test
  public void routerTcpLifecycleOverlapDuplicateSynAndPortReuse() throws Exception {
    AtomicInteger acceptedConnections = new AtomicInteger();
    try (ServerSocket ss = new ServerSocket(0, 8, InetAddress.getByName("127.0.0.1"))) {
      Thread server =
          new Thread(
              () -> {
                for (int i = 0; i < 2; i++) {
                  try (Socket c = ss.accept()) {
                    acceptedConnections.incrementAndGet();
                    DataInputStream din = new DataInputStream(c.getInputStream());
                    OutputStream out = c.getOutputStream();
                    din.readUnsignedByte();
                    int nm = din.readUnsignedByte();
                    din.readFully(new byte[nm]);
                    out.write(new byte[] {0x05, 0x00});
                    out.flush();
                    din.readFully(new byte[10]);
                    out.write(new byte[] {0x05, 0x00, 0x00, 0x01, 0, 0, 0, 0, 0, 0});
                    out.flush();

                    ByteArrayOutputStream rx = new ByteArrayOutputStream();
                    byte[] buf = new byte[64];
                    int n;
                    while ((n = c.getInputStream().read(buf)) >= 0) {
                      rx.write(buf, 0, n);
                    }
                    out.write(("ECHO:" + rx.toString(StandardCharsets.US_ASCII))
                        .getBytes(StandardCharsets.US_ASCII));
                    out.flush();
                  } catch (IOException ignored) {
                  }
                }
              });
      server.start();

      ProxyPolicy.ProxyEntry proxy =
          ProxyPolicy.ProxyEntry.create(
              "MuxSocks",
              ProxyPolicy.PROTOCOL_SOCKS5,
              false,
              "127.0.0.1",
              ss.getLocalPort(),
              "",
              "");
      BlockingQueue<byte[]> toTun = new LinkedBlockingQueue<>();
      BlockingQueue<byte[]> toCharon = new LinkedBlockingQueue<>();
      TunProxyMux.PacketSink sink =
          new TunProxyMux.PacketSink() {
            @Override
            public void toTun(byte[] packet, int len) {
              toTun.offer(Arrays.copyOf(packet, len));
            }

            @Override
            public void toCharon(byte[] packet, int len) {
              toCharon.offer(Arrays.copyOf(packet, len));
            }
          };
      TunProxyMux.RouteLookup lookup =
          new TunProxyMux.RouteLookup() {
            @Override
            public TunProxyMux.RouteMatch resolveIpv4(
                int proto, int srcIp, int srcPort, int dstIp, int dstPort, boolean isTcpSyn) {
              return new TunProxyMux.RouteMatch(10123, proxy);
            }

            @Override
            public boolean isProxiedIpv6(
                int proto, byte[] srcIp, int srcPort, byte[] dstIp, int dstPort) {
              return true;
            }
          };

      try (TunProxyMux.Router router =
          new TunProxyMux.Router(sink, lookup, ALLOW_PROTECT, LOOPBACK_RESOLVER, null)) {
        int appIp = ip(10, 77, 0, 2);
        int dstIp = ip(93, 184, 216, 34);
        int appPort = 45000;
        int dstPort = 80;
        int appIsn = 0xFFFFFFFC; // forces 32-bit wraparound after SYN + payload!

        byte[] synOpts = new byte[] {0x01, 0x03, 0x03, 0x04};
        byte[] syn =
            IpPacket.buildTcpPacket(
                appIp, dstIp, appPort, dstPort, appIsn, 0, IpPacket.TCP_SYN, 65535, synOpts, null, 0, 0);
        // Send SYN twice (duplicate SYN retransmit) -> must only dial once!
        router.onTunPacket(syn, syn.length);
        router.onTunPacket(syn, syn.length);

        byte[] synAck = toTun.poll(3, TimeUnit.SECONDS);
        assertNotNull(synAck);
        assertEquals(IpPacket.TCP_SYN | IpPacket.TCP_ACK, IpPacket.tcpFlags(synAck, 20));
        assertEquals(appIsn + 1, IpPacket.tcpAck(synAck, 20));
        int muxSeq = IpPacket.tcpSeq(synAck, 20);
        assertEquals(1, acceptedConnections.get());

        // Send ACK for SYN-ACK
        byte[] ack =
            IpPacket.buildTcpPacket(
                appIp,
                dstIp,
                appPort,
                dstPort,
                appIsn + 1,
                muxSeq + 1,
                IpPacket.TCP_ACK,
                1024,
                null,
                null,
                0,
                0);
        router.onTunPacket(ack, ack.length);

        // Send "HELLO" (crossing 32-bit wraparound)
        byte[] p1 = "HELLO".getBytes(StandardCharsets.US_ASCII);
        byte[] data1 =
            IpPacket.buildTcpPacket(
                appIp,
                dstIp,
                appPort,
                dstPort,
                appIsn + 1,
                muxSeq + 1,
                IpPacket.TCP_PSH | IpPacket.TCP_ACK,
                1024,
                null,
                p1,
                0,
                p1.length);
        router.onTunPacket(data1, data1.length);
        byte[] ack1 = toTun.poll(3, TimeUnit.SECONDS);
        assertNotNull(ack1);
        assertEquals(appIsn + 1 + 5, IpPacket.tcpAck(ack1, 20));

        // Overlapping retransmit: seq starts 2 bytes earlier ("LO_WORLD") -> only "_WORLD" forwarded
        byte[] p2 = "LO_WORLD".getBytes(StandardCharsets.US_ASCII);
        byte[] data2 =
            IpPacket.buildTcpPacket(
                appIp,
                dstIp,
                appPort,
                dstPort,
                appIsn + 1 + 3,
                muxSeq + 1,
                IpPacket.TCP_PSH | IpPacket.TCP_ACK,
                1024,
                null,
                p2,
                0,
                p2.length);
        router.onTunPacket(data2, data2.length);
        byte[] ack2 = toTun.poll(3, TimeUnit.SECONDS);
        assertNotNull(ack2);
        assertEquals(appIsn + 1 + 11, IpPacket.tcpAck(ack2, 20));

        // Send FIN from app so server reads EOF and sends ECHO:HELLO_WORLD
        byte[] fin =
            IpPacket.buildTcpPacket(
                appIp,
                dstIp,
                appPort,
                dstPort,
                appIsn + 1 + 11,
                muxSeq + 1,
                IpPacket.TCP_FIN | IpPacket.TCP_ACK,
                1024,
                null,
                null,
                0,
                0);
        router.onTunPacket(fin, fin.length);

        StringBuilder receivedFromMux = new StringBuilder();
        boolean sawFinFromMux = false;
        int rcvNextFromMux = muxSeq + 1;
        long deadline = System.currentTimeMillis() + 4000;
        while (System.currentTimeMillis() < deadline && !sawFinFromMux) {
          byte[] pkt = toTun.poll(1, TimeUnit.SECONDS);
          if (pkt == null) break;
          int flags = IpPacket.tcpFlags(pkt, 20);
          int hdrLen = IpPacket.tcpHeaderLen(pkt, 20);
          int payLen = pkt.length - 20 - hdrLen;
          if (payLen > 0) {
            receivedFromMux.append(
                new String(pkt, 20 + hdrLen, payLen, StandardCharsets.US_ASCII));
            rcvNextFromMux = IpPacket.tcpSeq(pkt, 20) + payLen;
          }
          if ((flags & IpPacket.TCP_FIN) != 0) {
            sawFinFromMux = true;
            rcvNextFromMux = IpPacket.tcpSeq(pkt, 20) + payLen + 1;
          }
          if (payLen > 0 || (flags & IpPacket.TCP_FIN) != 0) {
            byte[] ackBack =
                IpPacket.buildTcpPacket(
                    appIp,
                    dstIp,
                    appPort,
                    dstPort,
                    appIsn + 1 + 12,
                    rcvNextFromMux,
                    IpPacket.TCP_ACK,
                    1024,
                    null,
                    null,
                    0,
                    0);
            router.onTunPacket(ackBack, ackBack.length);
          }
        }
        assertEquals("ECHO:HELLO_WORLD", receivedFromMux.toString());
        assertTrue(sawFinFromMux);

        // Second connection on same 4-tuple with new ISN (port reuse)
        byte[] syn2 =
            IpPacket.buildTcpPacket(
                appIp, dstIp, appPort, dstPort, 5000, 0, IpPacket.TCP_SYN, 65535, null, null, 0, 0);
        router.onTunPacket(syn2, syn2.length);
        byte[] synAck2 = toTun.poll(3, TimeUnit.SECONDS);
        assertNotNull(synAck2);
        assertEquals(IpPacket.TCP_SYN | IpPacket.TCP_ACK, IpPacket.tcpFlags(synAck2, 20));
        assertEquals(5001, IpPacket.tcpAck(synAck2, 20));
        assertTrue(toCharon.isEmpty());
      }
      server.join(2000);
    }
  }

  @Test
  public void routerFailClosedRstIpv6DropQuicIcmpDnsFallbackAndReload() throws Exception {
    // Find an unused port that immediately refuses connections
    int deadPort;
    try (ServerSocket tmp = new ServerSocket(0, 1, InetAddress.getByName("127.0.0.1"))) {
      deadPort = tmp.getLocalPort();
    }

    ProxyPolicy.ProxyEntry deadSocks =
        ProxyPolicy.ProxyEntry.create(
            "DeadSocks", ProxyPolicy.PROTOCOL_SOCKS5, false, "127.0.0.1", deadPort, "", "");
    ProxyPolicy.ProxyEntry httpProxy =
        ProxyPolicy.ProxyEntry.create(
            "HttpOnly", ProxyPolicy.PROTOCOL_HTTP_HTTPS, false, "127.0.0.1", deadPort, "", "");

    BlockingQueue<byte[]> toTun = new LinkedBlockingQueue<>();
    BlockingQueue<byte[]> toCharon = new LinkedBlockingQueue<>();
    TunProxyMux.PacketSink sink =
        new TunProxyMux.PacketSink() {
          @Override
          public void toTun(byte[] packet, int len) {
            toTun.offer(Arrays.copyOf(packet, len));
          }

          @Override
          public void toCharon(byte[] packet, int len) {
            toCharon.offer(Arrays.copyOf(packet, len));
          }
        };

    AtomicReference<TunProxyMux.RouteMatch> activeRoute =
        new AtomicReference<>(new TunProxyMux.RouteMatch(20001, deadSocks));
    TunProxyMux.RouteLookup lookup =
        new TunProxyMux.RouteLookup() {
          @Override
          public TunProxyMux.RouteMatch resolveIpv4(
              int proto, int srcIp, int srcPort, int dstIp, int dstPort, boolean isTcpSyn) {
            return activeRoute.get();
          }

          @Override
          public boolean isProxiedIpv6(
              int proto, byte[] srcIp, int srcPort, byte[] dstIp, int dstPort) {
            return activeRoute.get() != null;
          }
        };

    try (TunProxyMux.Router router =
        new TunProxyMux.Router(sink, lookup, ALLOW_PROTECT, LOOPBACK_RESOLVER, null)) {
      int appIp = ip(10, 77, 0, 2);
      int dstIp = ip(1, 1, 1, 1);

      // 1. Dead proxy -> TCP SYN fails closed with RST, never leaks to charon
      byte[] syn =
          IpPacket.buildTcpPacket(
              appIp, dstIp, 50001, 443, 100, 0, IpPacket.TCP_SYN, 65535, null, null, 0, 0);
      router.onTunPacket(syn, syn.length);
      byte[] rst = toTun.poll(3, TimeUnit.SECONDS);
      assertNotNull(rst);
      assertTrue((IpPacket.tcpFlags(rst, 20) & IpPacket.TCP_RST) != 0);
      assertTrue(toCharon.isEmpty());

      // 2. VPN-internal destination (10.77.0.1:443) bypasses proxy straight to charon
      byte[] vpnInternal =
          IpPacket.buildTcpPacket(
              appIp, ip(10, 77, 0, 1), 50002, 443, 1, 0, IpPacket.TCP_SYN, 65535, null, null, 0, 0);
      router.onTunPacket(vpnInternal, vpnInternal.length);
      assertNotNull(toCharon.poll(1, TimeUnit.SECONDS));

      // 3. IPv6 from proxied UID is dropped; IPv6 from non-proxied UID passes to charon
      byte[] v6 = new byte[60];
      v6[0] = 0x60;
      IpPacket.putU16(v6, 4, 20);
      v6[6] = IpPacket.PROTO_TCP;
      IpPacket.putU16(v6, 40, 50003);
      IpPacket.putU16(v6, 42, 443);
      router.onTunPacket(v6, v6.length);
      assertTrue(toCharon.isEmpty());
      assertTrue(toTun.isEmpty());

      activeRoute.set(null);
      router.onTunPacket(v6, v6.length);
      assertNotNull(toCharon.poll(1, TimeUnit.SECONDS));

      // 4. QUIC UDP/443 on HTTP proxy generates ICMPv4 Port Unreachable (type=3, code=3)
      activeRoute.set(new TunProxyMux.RouteMatch(20001, httpProxy));
      byte[] quic = IpPacket.buildUdpPacket(appIp, dstIp, 50004, 443, new byte[20], 0, 20);
      router.onTunPacket(quic, quic.length);
      byte[] icmp = toTun.poll(2, TimeUnit.SECONDS);
      assertNotNull(icmp);
      assertEquals(IpPacket.PROTO_ICMP, IpPacket.protocol(icmp));
      assertEquals(3, icmp[20] & 0xFF);
      assertEquals(3, icmp[21] & 0xFF);
      assertTrue(toCharon.isEmpty());
    }

    // 5. SOCKS5 DNS UDP ASSOCIATE rejection -> transparent RFC 1035 DNS-over-TCP fallback
    //    AND HTTP CONNECT :53 403 -> ICMPv4 Port Unreachable
    try (ServerSocket socksDns = new ServerSocket(0, 8, InetAddress.getByName("127.0.0.1"));
        ServerSocket httpDns = new ServerSocket(0, 8, InetAddress.getByName("127.0.0.1"))) {
      Thread socksThread =
          new Thread(
              () -> {
                for (int i = 0; i < 2; i++) {
                  try (Socket c = socksDns.accept()) {
                    DataInputStream din = new DataInputStream(c.getInputStream());
                    OutputStream out = c.getOutputStream();
                    din.readUnsignedByte();
                    int nm = din.readUnsignedByte();
                    din.readFully(new byte[nm]);
                    out.write(new byte[] {0x05, 0x00});
                    out.flush();
                    byte[] req = new byte[10];
                    din.readFully(req);
                    if (req[1] == 0x03) {
                      // Reject UDP ASSOCIATE (command not supported)
                      out.write(new byte[] {0x05, 0x07, 0x00, 0x01, 0, 0, 0, 0, 0, 0});
                      out.flush();
                    } else if (req[1] == 0x01) {
                      // Accept CONNECT :53 and echo RFC 1035 TCP DNS
                      out.write(new byte[] {0x05, 0x00, 0x00, 0x01, 0, 0, 0, 0, 0, 0});
                      out.flush();
                      int qLen = din.readUnsignedShort();
                      byte[] q = new byte[qLen];
                      din.readFully(q);
                      byte[] ans = new byte[] {0x12, 0x34, (byte) 0x81, (byte) 0x80};
                      out.write(new byte[] {0, (byte) ans.length});
                      out.write(ans);
                      out.flush();
                    }
                  } catch (IOException ignored) {
                  }
                }
              });
      Thread httpThread =
          new Thread(
              () -> {
                try (Socket c = httpDns.accept()) {
                  ProxyClient.readHttpHeadersExact(c.getInputStream(), 8192);
                  c.getOutputStream()
                      .write("HTTP/1.1 403 Forbidden\r\n\r\n".getBytes(StandardCharsets.US_ASCII));
                  c.getOutputStream().flush();
                } catch (IOException ignored) {
                }
              });
      socksThread.start();
      httpThread.start();

      ProxyPolicy.ProxyEntry socksProxy =
          ProxyPolicy.ProxyEntry.create(
              "SocksDnsFallback",
              ProxyPolicy.PROTOCOL_SOCKS5,
              false,
              "127.0.0.1",
              socksDns.getLocalPort(),
              "",
              "");
      ProxyPolicy.ProxyEntry http403Proxy =
          ProxyPolicy.ProxyEntry.create(
              "HttpDns403",
              ProxyPolicy.PROTOCOL_HTTP_HTTPS,
              false,
              "127.0.0.1",
              httpDns.getLocalPort(),
              "",
              "");

      toTun.clear();
      toCharon.clear();
      activeRoute.set(new TunProxyMux.RouteMatch(20002, socksProxy));
      try (TunProxyMux.Router router =
          new TunProxyMux.Router(sink, lookup, ALLOW_PROTECT, LOOPBACK_RESOLVER, null)) {
        byte[] dnsQ = IpPacket.buildUdpPacket(ip(10, 77, 0, 2), ip(1, 1, 1, 1), 51000, 53, new byte[] {0x12, 0x34, 1, 0}, 0, 4);
        router.onTunPacket(dnsQ, dnsQ.length);
        byte[] dnsResp = toTun.poll(4, TimeUnit.SECONDS);
        assertNotNull(dnsResp);
        assertTrue(IpPacket.isUdp(dnsResp, dnsResp.length));
        assertEquals(53, IpPacket.srcPort(dnsResp, 20));
        assertEquals(51000, IpPacket.dstPort(dnsResp, 20));
        assertEquals(0x12, dnsResp[28] & 0xFF);
        assertEquals(0x34, dnsResp[29] & 0xFF);

        // HTTP CONNECT :53 rejected with 403 -> ICMPv4 Port Unreachable
        activeRoute.set(new TunProxyMux.RouteMatch(20003, http403Proxy));
        byte[] dnsHttpQ = IpPacket.buildUdpPacket(ip(10, 77, 0, 2), ip(8, 8, 8, 8), 51001, 53, new byte[] {0x56, 0x78, 1, 0}, 0, 4);
        router.onTunPacket(dnsHttpQ, dnsHttpQ.length);
        byte[] icmp = toTun.poll(4, TimeUnit.SECONDS);
        assertNotNull(icmp);
        assertEquals(IpPacket.PROTO_ICMP, IpPacket.protocol(icmp));
        assertEquals(3, icmp[20] & 0xFF);
        assertEquals(3, icmp[21] & 0xFF);

        // closeSessionsForUids removes only targeted UID sessions
        router.closeSessionsForUids(Collections.singleton(20002));
        assertEquals(0, router.activeTcpCount());
        assertEquals(0, router.activeUdpCount());
      }
      socksThread.join(2000);
      httpThread.join(2000);
    }
  }
}
