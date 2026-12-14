/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import android.content.Context;
import android.net.Network;
import android.net.VpnService;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.UnknownHostException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Base64;
import java.util.List;
import javax.net.ssl.SSLParameters;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.SSLSocketFactory;

/**
 * Protected outbound SOCKS5 (RFC 1928 / RFC 1929 / UDP ASSOCIATE) and HTTP/HTTPS CONNECT dialer.
 * Passwords and credentials are never logged.
 */
public final class ProxyClient {
  public static final int MAX_HTTP_HEADER_BYTES = 8192;

  public interface SocketProtector {
    boolean protect(Socket socket);

    boolean protect(DatagramSocket socket);
  }

  public interface AddressResolver {
    InetAddress[] resolve(String host) throws UnknownHostException;
  }

  public static final class HttpStatusException extends IOException {
    public final int statusCode;

    public HttpStatusException(int statusCode) {
      super("http_proxy_status_" + statusCode);
      this.statusCode = statusCode;
    }
  }

  public static final class TcpTunnel implements AutoCloseable {
    public final Socket socket;
    public final InputStream in;
    public final OutputStream out;

    TcpTunnel(Socket socket, InputStream in, OutputStream out) {
      this.socket = socket;
      this.in = in;
      this.out = out;
    }

    @Override
    public void close() {
      closeQuietly(socket);
    }
  }

  public static final class Socks5UdpSession implements AutoCloseable {
    public final Socket controlSocket;
    public final DatagramSocket udpSocket;
    public final InetAddress relayAddress;
    public final int relayPort;

    Socks5UdpSession(
        Socket controlSocket,
        DatagramSocket udpSocket,
        InetAddress relayAddress,
        int relayPort) {
      this.controlSocket = controlSocket;
      this.udpSocket = udpSocket;
      this.relayAddress = relayAddress;
      this.relayPort = relayPort;
    }

    public void sendTo(int dstIp, int dstPort, byte[] payload, int off, int len)
        throws IOException {
      byte[] wrapped = wrapUdpDatagram(dstIp, dstPort, payload, off, len);
      udpSocket.send(new DatagramPacket(wrapped, wrapped.length, relayAddress, relayPort));
    }

    @Override
    public void close() {
      closeQuietly(udpSocket);
      closeQuietly(controlSocket);
    }
  }

  public static final class UnwrappedUdp {
    public final int srcIp;
    public final int srcPort;
    public final byte[] payload;

    UnwrappedUdp(int srcIp, int srcPort, byte[] payload) {
      this.srcIp = srcIp;
      this.srcPort = srcPort;
      this.payload = payload;
    }
  }

  private ProxyClient() {}

  public static SocketProtector androidProtector(final VpnService vpnService) {
    return new SocketProtector() {
      @Override
      public boolean protect(Socket socket) {
        return vpnService.protect(socket);
      }

      @Override
      public boolean protect(DatagramSocket socket) {
        return vpnService.protect(socket);
      }
    };
  }

  public static AddressResolver androidResolver(final Context context) {
    final Context app = context.getApplicationContext() != null ? context.getApplicationContext() : context;
    return host -> {
      if (ProxyPolicy.isValidIpv4(host) || ProxyPolicy.isValidIpv6(host)) {
        return InetAddress.getAllByName(host);
      }
      Network physical = NetworkAccess.select(app);
      if (physical == null) {
        throw new UnknownHostException("no_physical_network");
      }
      return physical.getAllByName(host);
    };
  }

  public static TcpTunnel connectTcp(
      Context context,
      VpnService vpnService,
      ProxyPolicy.ProxyEntry proxy,
      int dstIp,
      int dstPort,
      int timeoutMs)
      throws IOException {
    return connectTcp(
        proxy,
        dstIp,
        dstPort,
        timeoutMs,
        androidProtector(vpnService),
        androidResolver(context));
  }

  public static TcpTunnel connectTcp(
      ProxyPolicy.ProxyEntry proxy,
      int dstIp,
      int dstPort,
      int timeoutMs,
      SocketProtector protector,
      AddressResolver resolver)
      throws IOException {
    if (proxy == null) throw new IOException("proxy_null");
    Socket socket = dialProtectedTcp(proxy, timeoutMs, protector, resolver);
    try {
      if (ProxyPolicy.PROTOCOL_SOCKS5.equals(proxy.protocol)) {
        handshakeSocks5Connect(socket, proxy, dstIp, dstPort, timeoutMs);
        socket.setSoTimeout(0);
        return new TcpTunnel(socket, socket.getInputStream(), socket.getOutputStream());
      } else if (ProxyPolicy.PROTOCOL_HTTP_HTTPS.equals(proxy.protocol)) {
        Socket active = handshakeHttpConnect(socket, proxy, dstIp, dstPort, timeoutMs);
        active.setSoTimeout(0);
        return new TcpTunnel(active, active.getInputStream(), active.getOutputStream());
      } else {
        throw new IOException("unsupported_proxy_protocol");
      }
    } catch (IOException e) {
      closeQuietly(socket);
      throw e;
    } catch (RuntimeException e) {
      closeQuietly(socket);
      throw new IOException("proxy_handshake_error", e);
    }
  }

  public static Socks5UdpSession openSocks5UdpAssociate(
      Context context,
      VpnService vpnService,
      ProxyPolicy.ProxyEntry proxy,
      int timeoutMs)
      throws IOException {
    return openSocks5UdpAssociate(
        proxy, timeoutMs, androidProtector(vpnService), androidResolver(context));
  }

  public static Socks5UdpSession openSocks5UdpAssociate(
      ProxyPolicy.ProxyEntry proxy,
      int timeoutMs,
      SocketProtector protector,
      AddressResolver resolver)
      throws IOException {
    if (proxy == null || !ProxyPolicy.PROTOCOL_SOCKS5.equals(proxy.protocol)) {
      throw new IOException("socks5_required");
    }
    Socket control = dialProtectedTcp(proxy, timeoutMs, protector, resolver);
    DatagramSocket udp = null;
    try {
      control.setSoTimeout(timeoutMs);
      InputStream in = control.getInputStream();
      OutputStream out = control.getOutputStream();
      DataInputStream din = new DataInputStream(in);
      socks5Authenticate(din, out, proxy);

      // CMD=0x03 (UDP ASSOCIATE), ATYP=0x01 (0.0.0.0:0)
      byte[] req = new byte[] {0x05, 0x03, 0x00, 0x01, 0, 0, 0, 0, 0, 0};
      out.write(req);
      out.flush();

      byte[] hdr = new byte[4];
      din.readFully(hdr);
      if (hdr[0] != 0x05 || hdr[1] != 0x00) {
        throw new IOException("socks5_udp_rep_" + (hdr[1] & 0xFF));
      }
      int atyp = hdr[3] & 0xFF;
      InetAddress relayAddr = readSocks5BoundAddress(din, atyp, control.getInetAddress(), resolver);
      int relayPort = din.readUnsignedShort();
      if (relayPort < 1 || relayPort > 65535) {
        throw new IOException("socks5_udp_bad_port");
      }

      udp = new DatagramSocket(null);
      udp.bind(new InetSocketAddress(0));
      if (!protector.protect(udp)) {
        throw new IOException("protect_udp_failed");
      }
      control.setSoTimeout(0);
      return new Socks5UdpSession(control, udp, relayAddr, relayPort);
    } catch (IOException e) {
      closeQuietly(udp);
      closeQuietly(control);
      throw e;
    } catch (RuntimeException e) {
      closeQuietly(udp);
      closeQuietly(control);
      throw new IOException("socks5_udp_error", e);
    }
  }

  public static byte[] wrapUdpDatagram(int dstIp, int dstPort, byte[] payload, int off, int len) {
    byte[] out = new byte[10 + len];
    out[0] = 0x00;
    out[1] = 0x00;
    out[2] = 0x00; // FRAG=0
    out[3] = 0x01; // IPv4
    out[4] = (byte) ((dstIp >>> 24) & 0xFF);
    out[5] = (byte) ((dstIp >>> 16) & 0xFF);
    out[6] = (byte) ((dstIp >>> 8) & 0xFF);
    out[7] = (byte) (dstIp & 0xFF);
    out[8] = (byte) ((dstPort >>> 8) & 0xFF);
    out[9] = (byte) (dstPort & 0xFF);
    if (len > 0) {
      System.arraycopy(payload, off, out, 10, len);
    }
    return out;
  }

  public static UnwrappedUdp unwrapUdpDatagram(byte[] packet, int len) {
    if (packet == null || len < 10) return null;
    if (packet[2] != 0x00) return null; // Drop fragmented SOCKS5 UDP replies
    int atyp = packet[3] & 0xFF;
    int pos = 4;
    int srcIp;
    if (atyp == 0x01) {
      if (len < 10) return null;
      srcIp = IpPacket.i32(packet, pos);
      pos += 4;
    } else if (atyp == 0x03) {
      int dlen = packet[pos++] & 0xFF;
      if (len < pos + dlen + 2) return null;
      String dom = new String(packet, pos, dlen, StandardCharsets.US_ASCII);
      pos += dlen;
      try {
        InetAddress a = InetAddress.getByName(dom);
        if (!(a instanceof Inet4Address)) return null;
        srcIp = IpPacket.ipv4ToInt(a.getAddress());
      } catch (UnknownHostException e) {
        return null;
      }
    } else if (atyp == 0x04) {
      // IPv6 source not representable in IPv4 TUN packet
      return null;
    } else {
      return null;
    }
    int srcPort = IpPacket.u16(packet, pos);
    pos += 2;
    int payloadLen = len - pos;
    if (payloadLen < 0) return null;
    byte[] payload = Arrays.copyOfRange(packet, pos, len);
    return new UnwrappedUdp(srcIp, srcPort, payload);
  }

  private static Socket dialProtectedTcp(
      ProxyPolicy.ProxyEntry proxy,
      int timeoutMs,
      SocketProtector protector,
      AddressResolver resolver)
      throws IOException {
    InetAddress[] resolved = resolver.resolve(proxy.host);
    if (resolved == null || resolved.length == 0) {
      throw new UnknownHostException("empty_proxy_resolve");
    }
    List<InetAddress> ordered = orderIpv4First(resolved);
    IOException lastErr = null;
    for (InetAddress addr : ordered) {
      Socket raw = new Socket();
      try {
        raw.bind(new InetSocketAddress(0));
        if (!protector.protect(raw)) {
          closeQuietly(raw);
          throw new IOException("protect_tcp_failed");
        }
        raw.connect(new InetSocketAddress(addr, proxy.port), timeoutMs);
        raw.setTcpNoDelay(true);
        raw.setSoTimeout(timeoutMs);
        return raw;
      } catch (IOException e) {
        closeQuietly(raw);
        lastErr = e;
        if ("protect_tcp_failed".equals(e.getMessage())) {
          throw e;
        }
      }
    }
    throw lastErr != null ? lastErr : new IOException("proxy_connect_failed");
  }

  static List<InetAddress> orderIpv4First(InetAddress[] addrs) {
    List<InetAddress> v4 = new ArrayList<>(addrs.length);
    List<InetAddress> v6 = new ArrayList<>(addrs.length);
    for (InetAddress a : addrs) {
      if (a == null) continue;
      if (a instanceof Inet4Address) v4.add(a);
      else v6.add(a);
    }
    v4.addAll(v6);
    return v4;
  }

  private static void socks5Authenticate(
      DataInputStream din, OutputStream out, ProxyPolicy.ProxyEntry proxy) throws IOException {
    if (proxy.hasCredentials()) {
      out.write(new byte[] {0x05, 0x02, 0x00, 0x02});
    } else {
      out.write(new byte[] {0x05, 0x01, 0x00});
    }
    out.flush();

    byte[] choice = new byte[2];
    din.readFully(choice);
    if (choice[0] != 0x05) {
      throw new IOException("socks5_bad_version");
    }
    int method = choice[1] & 0xFF;
    if (method == 0x00) {
      return;
    }
    if (method == 0x02) {
      if (!proxy.hasCredentials()) {
        throw new IOException("socks5_auth_required");
      }
      byte[] userBytes = proxy.username.getBytes(StandardCharsets.UTF_8);
      byte[] passBytes = proxy.password.getBytes(StandardCharsets.UTF_8);
      if (userBytes.length > 255 || passBytes.length > 255) {
        throw new IOException("socks5_cred_too_long");
      }
      byte[] auth = new byte[3 + userBytes.length + passBytes.length];
      auth[0] = 0x01; // RFC 1929 subnegotiation version
      auth[1] = (byte) userBytes.length;
      System.arraycopy(userBytes, 0, auth, 2, userBytes.length);
      auth[2 + userBytes.length] = (byte) passBytes.length;
      System.arraycopy(passBytes, 0, auth, 3 + userBytes.length, passBytes.length);
      out.write(auth);
      out.flush();

      byte[] authResp = new byte[2];
      din.readFully(authResp);
      if (authResp[1] != 0x00) {
        throw new IOException("socks5_auth_failed");
      }
      return;
    }
    throw new IOException("socks5_auth_rejected_" + method);
  }

  private static void handshakeSocks5Connect(
      Socket socket, ProxyPolicy.ProxyEntry proxy, int dstIp, int dstPort, int timeoutMs)
      throws IOException {
    socket.setSoTimeout(timeoutMs);
    DataInputStream din = new DataInputStream(socket.getInputStream());
    OutputStream out = socket.getOutputStream();
    socks5Authenticate(din, out, proxy);

    byte[] req = new byte[10];
    req[0] = 0x05;
    req[1] = 0x01; // CONNECT
    req[2] = 0x00;
    req[3] = 0x01; // IPv4
    req[4] = (byte) ((dstIp >>> 24) & 0xFF);
    req[5] = (byte) ((dstIp >>> 16) & 0xFF);
    req[6] = (byte) ((dstIp >>> 8) & 0xFF);
    req[7] = (byte) (dstIp & 0xFF);
    req[8] = (byte) ((dstPort >>> 8) & 0xFF);
    req[9] = (byte) (dstPort & 0xFF);
    out.write(req);
    out.flush();

    byte[] hdr = new byte[4];
    din.readFully(hdr);
    if (hdr[0] != 0x05) {
      throw new IOException("socks5_reply_bad_ver");
    }
    if (hdr[1] != 0x00) {
      throw new IOException("socks5_connect_rep_" + (hdr[1] & 0xFF));
    }
    int atyp = hdr[3] & 0xFF;
    drainSocks5BoundAddress(din, atyp);
  }

  private static void drainSocks5BoundAddress(DataInputStream din, int atyp) throws IOException {
    if (atyp == 0x01) {
      din.readFully(new byte[6]);
    } else if (atyp == 0x03) {
      int dlen = din.readUnsignedByte();
      din.readFully(new byte[dlen + 2]);
    } else if (atyp == 0x04) {
      din.readFully(new byte[18]);
    } else {
      throw new IOException("socks5_bad_atyp_" + atyp);
    }
  }

  private static InetAddress readSocks5BoundAddress(
      DataInputStream din, int atyp, InetAddress fallbackAddr, AddressResolver resolver)
      throws IOException {
    if (atyp == 0x01) {
      byte[] ip4 = new byte[4];
      din.readFully(ip4);
      InetAddress addr = InetAddress.getByAddress(ip4);
      return addr.isAnyLocalAddress() ? fallbackAddr : addr;
    } else if (atyp == 0x03) {
      int dlen = din.readUnsignedByte();
      byte[] dom = new byte[dlen];
      din.readFully(dom);
      String host = new String(dom, StandardCharsets.US_ASCII);
      InetAddress[] addrs = resolver.resolve(host);
      List<InetAddress> ordered = orderIpv4First(addrs);
      return ordered.isEmpty() ? fallbackAddr : ordered.get(0);
    } else if (atyp == 0x04) {
      byte[] ip6 = new byte[16];
      din.readFully(ip6);
      InetAddress addr = InetAddress.getByAddress(ip6);
      return addr.isAnyLocalAddress() ? fallbackAddr : addr;
    } else {
      throw new IOException("socks5_bad_atyp_" + atyp);
    }
  }

  private static Socket handshakeHttpConnect(
      Socket raw, ProxyPolicy.ProxyEntry proxy, int dstIp, int dstPort, int timeoutMs)
      throws IOException {
    Socket active = raw;
    if (proxy.useTls) {
      SSLSocketFactory factory = (SSLSocketFactory) SSLSocketFactory.getDefault();
      SSLSocket ssl = (SSLSocket) factory.createSocket(raw, proxy.host, proxy.port, true);
      SSLParameters params = ssl.getSSLParameters();
      params.setEndpointIdentificationAlgorithm("HTTPS");
      ssl.setSSLParameters(params);
      ssl.setSoTimeout(timeoutMs);
      ssl.startHandshake();
      active = ssl;
    } else {
      active.setSoTimeout(timeoutMs);
    }

    String target = IpPacket.intToIpv4String(dstIp) + ":" + dstPort;
    StringBuilder req = new StringBuilder(160);
    req.append("CONNECT ").append(target).append(" HTTP/1.1\r\n");
    req.append("Host: ").append(target).append("\r\n");
    if (proxy.hasCredentials()) {
      String rawCreds = proxy.username + ":" + proxy.password;
      String b64 = Base64.getEncoder().encodeToString(rawCreds.getBytes(StandardCharsets.UTF_8));
      req.append("Proxy-Authorization: Basic ").append(b64).append("\r\n");
    }
    req.append("\r\n");

    OutputStream out = active.getOutputStream();
    out.write(req.toString().getBytes(StandardCharsets.US_ASCII));
    out.flush();

    InputStream in = active.getInputStream();
    String headers = readHttpHeadersExact(in, MAX_HTTP_HEADER_BYTES);
    int statusCode = parseHttpStatusCode(headers);
    if (statusCode < 200 || statusCode >= 300) {
      throw new HttpStatusException(statusCode);
    }
    return active;
  }

  /**
   * Reads HTTP response headers up to "\r\n\r\n" without buffering past the header boundary,
   * preserving any pipelined/server-pushed payload bytes in the underlying socket InputStream.
   */
  static String readHttpHeadersExact(InputStream in, int maxBytes) throws IOException {
    ByteArrayOutputStream buf = new ByteArrayOutputStream(256);
    int state = 0; // 0: none, 1: \r, 2: \r\n, 3: \r\n\r
    while (buf.size() < maxBytes) {
      int b = in.read();
      if (b < 0) {
        throw new IOException("http_proxy_eof");
      }
      buf.write(b);
      if (b == '\r') {
        if (state == 0 || state == 2) state++;
        else state = 1;
      } else if (b == '\n') {
        if (state == 1) state = 2;
        else if (state == 3) {
          return buf.toString(StandardCharsets.ISO_8859_1.name());
        } else state = 0;
      } else {
        state = 0;
      }
    }
    throw new IOException("http_proxy_headers_too_large");
  }

  static int parseHttpStatusCode(String headers) throws IOException {
    int lineEnd = headers.indexOf("\r\n");
    String statusLine = lineEnd >= 0 ? headers.substring(0, lineEnd) : headers;
    int sp1 = statusLine.indexOf(' ');
    if (sp1 <= 0 || !statusLine.startsWith("HTTP/")) {
      throw new IOException("http_proxy_bad_status_line");
    }
    int sp2 = statusLine.indexOf(' ', sp1 + 1);
    String codeStr = sp2 > sp1 ? statusLine.substring(sp1 + 1, sp2) : statusLine.substring(sp1 + 1);
    try {
      return Integer.parseInt(codeStr.trim());
    } catch (NumberFormatException e) {
      throw new IOException("http_proxy_bad_status_code", e);
    }
  }

  static void closeQuietly(Socket s) {
    if (s != null) {
      try {
        s.close();
      } catch (IOException ignored) {
      }
    }
  }

  static void closeQuietly(DatagramSocket s) {
    if (s != null) {
      s.close();
    }
  }
}
