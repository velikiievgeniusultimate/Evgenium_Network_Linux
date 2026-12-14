/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;

/**
 * Pure-Java policy model and JSON serializer for named per-app proxy servers.
 * Passwords are never serialized in plaintext; callers supply a {@link SecretCodec}.
 */
public final class ProxyPolicy {
  public static final int MAX_PROXIES = 64;
  public static final String PROTOCOL_SOCKS5 = "socks5";
  public static final String PROTOCOL_HTTP_HTTPS = "http_https";
  public static final int MAX_NAME_CP = 64;
  public static final int MAX_HOST_LEN = 255;
  public static final int MAX_CRED_UTF8_BYTES = 255;

  public interface SecretCodec {
    String seal(String plaintext) throws Exception;

    String unseal(String sealed) throws Exception;
  }

  public static final class ProxyEntry {
    public final String id;
    public final String name;
    public final String protocol;
    public final boolean useTls;
    public final String host;
    public final int port;
    public final String username;
    public final String password;

    public ProxyEntry(
        String id,
        String name,
        String protocol,
        boolean useTls,
        String host,
        int port,
        String username,
        String password) {
      this.id = (id == null || id.trim().isEmpty())
          ? UUID.randomUUID().toString().toLowerCase(Locale.ROOT)
          : normalizeId(id);
      this.name = normalizeName(name);
      this.protocol = normalizeProtocol(protocol);
      this.useTls = PROTOCOL_HTTP_HTTPS.equals(this.protocol) && useTls;
      this.host = normalizeHost(host);
      this.port = normalizePort(port);
      this.username = normalizeUsername(username);
      this.password = normalizePassword(password);
    }

    public static ProxyEntry create(
        String name,
        String protocol,
        boolean useTls,
        String host,
        int port,
        String username,
        String password) {
      return new ProxyEntry(
          UUID.randomUUID().toString().toLowerCase(Locale.ROOT),
          name,
          protocol,
          useTls,
          host,
          port,
          username,
          password);
    }

    public boolean hasCredentials() {
      return !username.isEmpty() || !password.isEmpty();
    }

    public String protocolLabel() {
      if (PROTOCOL_SOCKS5.equals(protocol)) {
        return "SOCKS5";
      }
      return useTls ? "HTTPS (TLS)" : "HTTP/HTTPS";
    }

    @Override
    public boolean equals(Object o) {
      if (this == o) return true;
      if (!(o instanceof ProxyEntry)) return false;
      ProxyEntry that = (ProxyEntry) o;
      return useTls == that.useTls
          && port == that.port
          && id.equals(that.id)
          && name.equals(that.name)
          && protocol.equals(that.protocol)
          && host.equals(that.host)
          && username.equals(that.username)
          && password.equals(that.password);
    }

    @Override
    public int hashCode() {
      return Objects.hash(id, name, protocol, useTls, host, port, username, password);
    }
  }

  public static final class State {
    public final List<ProxyEntry> proxies;

    public State(List<ProxyEntry> proxies) {
      if (proxies == null) {
        this.proxies = Collections.emptyList();
        return;
      }
      if (proxies.size() > MAX_PROXIES) {
        throw new IllegalArgumentException(
            "Достигнут предел количества прокси (" + MAX_PROXIES + ").");
      }
      List<ProxyEntry> copy = new ArrayList<>(proxies.size());
      Set<String> seenIds = new LinkedHashSet<>();
      Set<String> seenNames = new LinkedHashSet<>();
      for (ProxyEntry entry : proxies) {
        if (entry == null) {
          throw new IllegalArgumentException("Запись прокси не может быть пустой.");
        }
        if (!seenIds.add(entry.id)) {
          throw new IllegalArgumentException("Повторяющийся идентификатор прокси: " + entry.id);
        }
        String lowerName = entry.name.toLowerCase(Locale.ROOT);
        if (!seenNames.add(lowerName)) {
          throw new IllegalArgumentException(
              "Прокси с именем «" + entry.name + "» уже существует.");
        }
        copy.add(entry);
      }
      this.proxies = Collections.unmodifiableList(copy);
    }

    public static State defaults() {
      return new State(Collections.emptyList());
    }

    public ProxyEntry findById(String id) {
      if (id == null || id.isEmpty()) return null;
      for (ProxyEntry entry : proxies) {
        if (entry.id.equals(id)) return entry;
      }
      return null;
    }

    public ProxyEntry findByNameIgnoreCase(String name) {
      if (name == null) return null;
      String needle = name.trim();
      if (needle.isEmpty()) return null;
      for (ProxyEntry entry : proxies) {
        if (entry.name.equalsIgnoreCase(needle)) return entry;
      }
      return null;
    }

    public State upsert(ProxyEntry entry) {
      if (entry == null) {
        throw new IllegalArgumentException("Запись прокси не может быть пустой.");
      }
      for (ProxyEntry existing : proxies) {
        if (!existing.id.equals(entry.id) && existing.name.equalsIgnoreCase(entry.name)) {
          throw new IllegalArgumentException(
              "Прокси с именем «" + entry.name + "» уже существует.");
        }
      }
      List<ProxyEntry> next = new ArrayList<>(proxies.size() + 1);
      boolean replaced = false;
      for (ProxyEntry existing : proxies) {
        if (existing.id.equals(entry.id)) {
          next.add(entry);
          replaced = true;
        } else {
          next.add(existing);
        }
      }
      if (!replaced) {
        if (next.size() >= MAX_PROXIES) {
          throw new IllegalArgumentException(
              "Достигнут предел количества прокси (" + MAX_PROXIES + ").");
        }
        next.add(entry);
      }
      return new State(next);
    }

    public State removeById(String id) {
      if (id == null || id.isEmpty()) return this;
      List<ProxyEntry> next = new ArrayList<>(proxies.size());
      boolean removed = false;
      for (ProxyEntry existing : proxies) {
        if (existing.id.equals(id)) {
          removed = true;
        } else {
          next.add(existing);
        }
      }
      return removed ? new State(next) : this;
    }

    /**
     * Deterministic fingerprint over all proxy fields without embedding plaintext passwords.
     */
    public String fingerprint() {
      StringBuilder raw = new StringBuilder();
      for (int i = 0; i < proxies.size(); i++) {
        ProxyEntry e = proxies.get(i);
        byte[] pwBytes = e.password.getBytes(StandardCharsets.UTF_8);
        if (i > 0) raw.append('\n');
        raw.append(e.id)
            .append('|')
            .append(e.name)
            .append('|')
            .append(e.protocol)
            .append('|')
            .append(e.useTls)
            .append('|')
            .append(e.host)
            .append('|')
            .append(e.port)
            .append('|')
            .append(e.username)
            .append('|')
            .append(pwBytes.length)
            .append('|')
            .append(sha256Hex(pwBytes));
      }
      return "px=" + sha256Hex(raw.toString().getBytes(StandardCharsets.UTF_8));
    }

    public String toJsonString(SecretCodec codec) throws Exception {
      StringBuilder sb = new StringBuilder();
      sb.append("{\n");
      sb.append("  \"schema\": 1,\n");
      sb.append("  \"proxies\": [");
      if (!proxies.isEmpty()) sb.append('\n');
      for (int i = 0; i < proxies.size(); i++) {
        ProxyEntry e = proxies.get(i);
        String sealedPassword = "";
        if (!e.password.isEmpty()) {
          if (codec == null) {
            throw new IllegalStateException("SecretCodec is required to serialize password.");
          }
          sealedPassword = codec.seal(e.password);
          if (sealedPassword == null) sealedPassword = "";
        }
        sb.append("    {\n");
        sb.append("      \"id\": ");
        appendJsonString(sb, e.id);
        sb.append(",\n");
        sb.append("      \"name\": ");
        appendJsonString(sb, e.name);
        sb.append(",\n");
        sb.append("      \"protocol\": ");
        appendJsonString(sb, e.protocol);
        sb.append(",\n");
        sb.append("      \"use_tls\": ").append(e.useTls).append(",\n");
        sb.append("      \"host\": ");
        appendJsonString(sb, e.host);
        sb.append(",\n");
        sb.append("      \"port\": ").append(e.port).append(",\n");
        sb.append("      \"username\": ");
        appendJsonString(sb, e.username);
        sb.append(",\n");
        sb.append("      \"sealed_password\": ");
        appendJsonString(sb, sealedPassword);
        sb.append("\n    }");
        if (i + 1 < proxies.size()) sb.append(',');
        sb.append('\n');
      }
      sb.append(proxies.isEmpty() ? "]\n" : "  ]\n");
      sb.append("}\n");
      return sb.toString();
    }

    @Override
    public boolean equals(Object o) {
      if (this == o) return true;
      if (!(o instanceof State)) return false;
      return proxies.equals(((State) o).proxies);
    }

    @Override
    public int hashCode() {
      return proxies.hashCode();
    }
  }

  public static State fromJson(String json, SecretCodec codec) {
    if (json == null || json.trim().isEmpty()) {
      return State.defaults();
    }
    try {
      Object parsed = new JsonReader(json).parseValue();
      if (!(parsed instanceof Map)) {
        return State.defaults();
      }
      @SuppressWarnings("unchecked")
      Map<String, Object> root = (Map<String, Object>) parsed;
      Object schemaObj = root.get("schema");
      if (schemaObj instanceof Number && ((Number) schemaObj).intValue() != 1) {
        return State.defaults();
      }
      Object proxiesObj = root.get("proxies");
      if (!(proxiesObj instanceof List)) {
        return State.defaults();
      }
      @SuppressWarnings("unchecked")
      List<Object> list = (List<Object>) proxiesObj;
      List<ProxyEntry> entries = new ArrayList<>();
      Set<String> seenIds = new LinkedHashSet<>();
      Set<String> seenNames = new LinkedHashSet<>();
      for (Object item : list) {
        if (entries.size() >= MAX_PROXIES) break;
        if (!(item instanceof Map)) continue;
        @SuppressWarnings("unchecked")
        Map<String, Object> map = (Map<String, Object>) item;
        try {
          String id = asString(map.get("id"));
          String name = asString(map.get("name"));
          String protocol = asString(map.get("protocol"));
          boolean useTls = asBoolean(map.get("use_tls"));
          String host = asString(map.get("host"));
          int port = asInt(map.get("port"));
          String username = asString(map.get("username"));
          String sealedPassword = asString(map.get("sealed_password"));
          String password = "";
          if (!sealedPassword.isEmpty() && codec != null) {
            try {
              String unsealed = codec.unseal(sealedPassword);
              password = unsealed == null ? "" : unsealed;
            } catch (Exception ignored) {
              // Keystore reset or corrupted ciphertext: keep entry without password.
              password = "";
            }
          }
          ProxyEntry entry = new ProxyEntry(id, name, protocol, useTls, host, port, username, password);
          String lowerName = entry.name.toLowerCase(Locale.ROOT);
          if (seenIds.contains(entry.id) || seenNames.contains(lowerName)) {
            continue;
          }
          seenIds.add(entry.id);
          seenNames.add(lowerName);
          entries.add(entry);
        } catch (IllegalArgumentException ignored) {
        }
      }
      return new State(entries);
    } catch (Exception ignored) {
      return State.defaults();
    }
  }

  public static String normalizeId(String raw) {
    String id = raw == null ? "" : raw.trim().toLowerCase(Locale.ROOT);
    if (!id.matches("^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$")) {
      throw new IllegalArgumentException("Некорректный идентификатор прокси.");
    }
    return id;
  }

  public static String normalizeName(String raw) {
    String name = raw == null ? "" : raw.trim();
    int cp = name.codePointCount(0, name.length());
    if (cp < 1 || cp > MAX_NAME_CP) {
      throw new IllegalArgumentException(
          "Укажите название прокси (от 1 до " + MAX_NAME_CP + " символов).");
    }
    for (int i = 0; i < name.length(); ) {
      int codePoint = name.codePointAt(i);
      if (Character.isISOControl(codePoint)) {
        throw new IllegalArgumentException("Название прокси содержит недопустимые символы.");
      }
      i += Character.charCount(codePoint);
    }
    return name;
  }

  public static String normalizeProtocol(String raw) {
    String p = raw == null ? "" : raw.trim().toLowerCase(Locale.ROOT);
    if (PROTOCOL_SOCKS5.equals(p)) return PROTOCOL_SOCKS5;
    if (PROTOCOL_HTTP_HTTPS.equals(p)) return PROTOCOL_HTTP_HTTPS;
    throw new IllegalArgumentException("Поддерживаются только протоколы SOCKS5 и HTTP/HTTPS.");
  }

  public static String normalizeHost(String raw) {
    String host = raw == null ? "" : raw.trim();
    if (host.isEmpty()) {
      throw new IllegalArgumentException("Укажите адрес (IP или домен) прокси.");
    }
    for (int i = 0; i < host.length(); i++) {
      char ch = host.charAt(i);
      if (Character.isWhitespace(ch)
          || Character.isISOControl(ch)
          || ch == '@'
          || ch == '/'
          || ch == '?'
          || ch == '#') {
        throw new IllegalArgumentException("Некорректный адрес прокси.");
      }
    }
    if (host.startsWith("[") || host.endsWith("]")) {
      if (!(host.startsWith("[") && host.endsWith("]")) || host.length() < 4) {
        throw new IllegalArgumentException("Некорректный IPv6-адрес прокси.");
      }
      String inner = host.substring(1, host.length() - 1);
      if (!isValidIpv6(inner)) {
        throw new IllegalArgumentException("Некорректный IPv6-адрес прокси.");
      }
      if (inner.length() > MAX_HOST_LEN) {
        throw new IllegalArgumentException("Адрес прокси слишком длинный.");
      }
      return inner;
    }
    if (host.length() > MAX_HOST_LEN) {
      throw new IllegalArgumentException("Адрес прокси слишком длинный.");
    }
    if (host.indexOf(':') >= 0) {
      if (!isValidIpv6(host)) {
        throw new IllegalArgumentException("Некорректный IPv6-адрес прокси (порт вводите в отдельном поле).");
      }
      return host;
    }
    if (isValidIpv4(host)) {
      return host;
    }
    if (isAllDigitsAndDots(host)) {
      throw new IllegalArgumentException("Некорректный IPv4-адрес прокси.");
    }
    if (!isValidHostname(host)) {
      throw new IllegalArgumentException("Некорректное доменное имя прокси.");
    }
    return host;
  }

  public static int normalizePort(int port) {
    if (port < 1 || port > 65535) {
      throw new IllegalArgumentException("Порт должен быть от 1 до 65535.");
    }
    return port;
  }

  public static String normalizeUsername(String raw) {
    String u = raw == null ? "" : raw.trim();
    validateCredString(u, "Логин");
    return u;
  }

  public static String normalizePassword(String raw) {
    // Do NOT trim passwords: leading/trailing spaces may be significant.
    String p = raw == null ? "" : raw;
    validateCredString(p, "Пароль");
    return p;
  }

  private static void validateCredString(String value, String fieldLabel) {
    for (int i = 0; i < value.length(); i++) {
      char ch = value.charAt(i);
      if (ch == '\r' || ch == '\n' || ch == '\0') {
        throw new IllegalArgumentException(fieldLabel + " содержит недопустимые символы.");
      }
    }
    if (value.getBytes(StandardCharsets.UTF_8).length > MAX_CRED_UTF8_BYTES) {
      throw new IllegalArgumentException(
          fieldLabel + " слишком длинный (максимум " + MAX_CRED_UTF8_BYTES + " байт UTF-8).");
    }
  }

  private static boolean isAllDigitsAndDots(String s) {
    for (int i = 0; i < s.length(); i++) {
      char c = s.charAt(i);
      if ((c < '0' || c > '9') && c != '.') return false;
    }
    return true;
  }

  static boolean isValidIpv4(String s) {
    String[] octets = s.split("\\.", -1);
    if (octets.length != 4) return false;
    for (String octet : octets) {
      if (octet.isEmpty() || octet.length() > 3) return false;
      for (int i = 0; i < octet.length(); i++) {
        char c = octet.charAt(i);
        if (c < '0' || c > '9') return false;
      }
      if (octet.length() > 1 && octet.charAt(0) == '0') return false;
      int n = Integer.parseInt(octet);
      if (n < 0 || n > 255) return false;
    }
    return true;
  }

  static boolean isValidIpv6(String s) {
    if (s.isEmpty() || s.indexOf(' ') >= 0) return false;
    int doubleColon = s.indexOf("::");
    if (doubleColon >= 0) {
      if (s.indexOf("::", doubleColon + 2) >= 0) return false;
      String left = s.substring(0, doubleColon);
      String right = s.substring(doubleColon + 2);
      int leftGroups = left.isEmpty() ? 0 : countIpv6Groups(left, !right.isEmpty());
      if (leftGroups < 0) return false;
      int rightGroups = right.isEmpty() ? 0 : countIpv6Groups(right, false);
      if (rightGroups < 0) return false;
      return leftGroups + rightGroups < 8;
    }
    return countIpv6Groups(s, false) == 8;
  }

  private static int countIpv6Groups(String part, boolean forbidIpv4Tail) {
    String[] groups = part.split(":", -1);
    int total = 0;
    for (int i = 0; i < groups.length; i++) {
      String g = groups[i];
      if (g.isEmpty()) return -1;
      if (g.indexOf('.') >= 0) {
        if (forbidIpv4Tail || i != groups.length - 1 || !isValidIpv4(g)) return -1;
        total += 2;
      } else {
        if (g.length() > 4) return -1;
        for (int j = 0; j < g.length(); j++) {
          char c = g.charAt(j);
          boolean hex = (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F');
          if (!hex) return -1;
        }
        total += 1;
      }
    }
    return total;
  }

  static boolean isValidHostname(String s) {
    if (s.isEmpty() || s.length() > MAX_HOST_LEN) return false;
    if (s.startsWith(".") || s.endsWith(".")) return false;
    String[] labels = s.split("\\.", -1);
    for (int i = 0; i < labels.length; i++) {
      String label = labels[i];
      if (label.isEmpty() || label.length() > 63) return false;
      if (label.startsWith("-") || label.endsWith("-")) return false;
      for (int j = 0; j < label.length(); j++) {
        char c = label.charAt(j);
        boolean ok = (c >= 'a' && c <= 'z')
            || (c >= 'A' && c <= 'Z')
            || (c >= '0' && c <= '9')
            || c == '-';
        if (!ok) return false;
      }
    }
    if (labels.length > 1) {
      String tld = labels[labels.length - 1];
      boolean allDigits = true;
      for (int j = 0; j < tld.length(); j++) {
        char c = tld.charAt(j);
        if (c < '0' || c > '9') {
          allDigits = false;
          break;
        }
      }
      if (allDigits) return false;
    }
    return true;
  }

  private static String sha256Hex(byte[] data) {
    try {
      byte[] digest = MessageDigest.getInstance("SHA-256").digest(data);
      char[] hex = new char[digest.length * 2];
      final char[] digits = "0123456789abcdef".toCharArray();
      for (int i = 0; i < digest.length; i++) {
        int b = digest[i] & 0xFF;
        hex[i * 2] = digits[b >>> 4];
        hex[i * 2 + 1] = digits[b & 0x0F];
      }
      return new String(hex);
    } catch (Exception e) {
      throw new IllegalStateException(e);
    }
  }

  private static void appendJsonString(StringBuilder sb, String s) {
    sb.append('"');
    for (int i = 0; i < s.length(); i++) {
      char ch = s.charAt(i);
      switch (ch) {
        case '"':
          sb.append("\\\"");
          break;
        case '\\':
          sb.append("\\\\");
          break;
        case '\b':
          sb.append("\\b");
          break;
        case '\f':
          sb.append("\\f");
          break;
        case '\n':
          sb.append("\\n");
          break;
        case '\r':
          sb.append("\\r");
          break;
        case '\t':
          sb.append("\\t");
          break;
        default:
          if (ch < 0x20) {
            sb.append(String.format(Locale.ROOT, "\\u%04x", (int) ch));
          } else {
            sb.append(ch);
          }
      }
    }
    sb.append('"');
  }

  private static String asString(Object o) {
    return o instanceof String ? (String) o : "";
  }

  private static boolean asBoolean(Object o) {
    return o instanceof Boolean && (Boolean) o;
  }

  private static int asInt(Object o) {
    return o instanceof Number ? ((Number) o).intValue() : -1;
  }

  private static final class JsonReader {
    private final String s;
    private int pos;

    JsonReader(String s) {
      this.s = s;
    }

    Object parseValue() {
      skipWs();
      if (pos >= s.length()) throw new IllegalArgumentException("Unexpected EOF");
      char ch = s.charAt(pos);
      if (ch == '{') return parseObject();
      if (ch == '[') return parseArray();
      if (ch == '"') return parseString();
      if (ch == 't' || ch == 'f') return parseBoolean();
      if (ch == 'n') return parseNull();
      if (ch == '-' || (ch >= '0' && ch <= '9')) return parseNumber();
      throw new IllegalArgumentException("Unexpected char: " + ch);
    }

    private Map<String, Object> parseObject() {
      expect('{');
      Map<String, Object> map = new LinkedHashMap<>();
      skipWs();
      if (peek('}')) {
        pos++;
        return map;
      }
      while (true) {
        skipWs();
        String key = parseString();
        skipWs();
        expect(':');
        Object val = parseValue();
        map.put(key, val);
        skipWs();
        if (peek(',')) {
          pos++;
        } else if (peek('}')) {
          pos++;
          return map;
        } else {
          throw new IllegalArgumentException("Expected ',' or '}'");
        }
      }
    }

    private List<Object> parseArray() {
      expect('[');
      List<Object> list = new ArrayList<>();
      skipWs();
      if (peek(']')) {
        pos++;
        return list;
      }
      while (true) {
        list.add(parseValue());
        skipWs();
        if (peek(',')) {
          pos++;
        } else if (peek(']')) {
          pos++;
          return list;
        } else {
          throw new IllegalArgumentException("Expected ',' or ']'");
        }
      }
    }

    private String parseString() {
      expect('"');
      StringBuilder out = new StringBuilder();
      while (pos < s.length()) {
        char ch = s.charAt(pos++);
        if (ch == '"') return out.toString();
        if (ch == '\\') {
          if (pos >= s.length()) throw new IllegalArgumentException("Unterminated escape");
          char esc = s.charAt(pos++);
          switch (esc) {
            case '"':
            case '\\':
            case '/':
              out.append(esc);
              break;
            case 'b':
              out.append('\b');
              break;
            case 'f':
              out.append('\f');
              break;
            case 'n':
              out.append('\n');
              break;
            case 'r':
              out.append('\r');
              break;
            case 't':
              out.append('\t');
              break;
            case 'u':
              if (pos + 4 > s.length()) throw new IllegalArgumentException("Invalid unicode escape");
              int code = Integer.parseInt(s.substring(pos, pos + 4), 16);
              out.append((char) code);
              pos += 4;
              break;
            default:
              throw new IllegalArgumentException("Invalid escape: " + esc);
          }
        } else {
          out.append(ch);
        }
      }
      throw new IllegalArgumentException("Unterminated string");
    }

    private Boolean parseBoolean() {
      if (s.startsWith("true", pos)) {
        pos += 4;
        return Boolean.TRUE;
      }
      if (s.startsWith("false", pos)) {
        pos += 5;
        return Boolean.FALSE;
      }
      throw new IllegalArgumentException("Invalid boolean");
    }

    private Object parseNull() {
      if (s.startsWith("null", pos)) {
        pos += 4;
        return null;
      }
      throw new IllegalArgumentException("Invalid null");
    }

    private Number parseNumber() {
      int start = pos;
      if (s.charAt(pos) == '-') pos++;
      while (pos < s.length()) {
        char c = s.charAt(pos);
        if ((c >= '0' && c <= '9') || c == '.' || c == 'e' || c == 'E' || c == '+' || c == '-') {
          pos++;
        } else {
          break;
        }
      }
      String token = s.substring(start, pos);
      if (token.indexOf('.') >= 0 || token.indexOf('e') >= 0 || token.indexOf('E') >= 0) {
        return Double.valueOf(token);
      }
      return Long.valueOf(token);
    }

    private void skipWs() {
      while (pos < s.length()) {
        char c = s.charAt(pos);
        if (c == ' ' || c == '\t' || c == '\r' || c == '\n') pos++;
        else break;
      }
    }

    private boolean peek(char expected) {
      return pos < s.length() && s.charAt(pos) == expected;
    }

    private void expect(char expected) {
      if (pos >= s.length() || s.charAt(pos) != expected) {
        throw new IllegalArgumentException("Expected '" + expected + "'");
      }
      pos++;
    }
  }
}
