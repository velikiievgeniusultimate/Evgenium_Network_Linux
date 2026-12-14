/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import android.content.Context;
import android.util.AtomicFile;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.SortedSet;
import java.util.TreeMap;
import java.util.TreeSet;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Direct-bypass exclusions (out of VPN) for Android.
 * Supports simultaneous per-application exclusions and IPv4 address/CIDR exclusions,
 * plus toggleable base exclusions matching the Linux client model.
 * Never included in diagnostic reports.
 */
public final class ExclusionPolicy {
  public static final int MAX_CUSTOM_ENTRIES = 256;
  public static final String FILE_NAME = "exclusions.json";

  public static final String ROUTE_DIRECT = "direct";
  public static final String ROUTE_MAIN_VPN = "main_vpn";
  public static final String ROUTE_PROXY_PREFIX = "proxy:";

  public static final String BASE_APP_CAPTIVE_PORTAL = "applications:captive_portal";
  public static final String BASE_NET_LAN = "networks:lan";
  public static final String BASE_NET_LINKLOCAL = "networks:linklocal";
  public static final String BASE_NET_DISCOVERY = "networks:discovery";

  public static final class BaseRule {
    public final String key;
    public final String category;
    public final String label;
    public final String detail;
    public final List<String> values;

    BaseRule(String key, String category, String label, String detail, List<String> values) {
      this.key = key;
      this.category = category;
      this.label = label;
      this.detail = detail;
      this.values = Collections.unmodifiableList(values);
    }
  }

  public static final List<BaseRule> BASE_APPLICATIONS = Collections.unmodifiableList(Arrays.asList(
      new BaseRule(
          BASE_APP_CAPTIVE_PORTAL,
          "applications",
          "Системная проверка входа в Wi-Fi (Captive Portal)",
          "Страницы авторизации в публичных Wi-Fi сетях",
          Arrays.asList(
              "com.android.captiveportallogin",
              "com.google.android.captiveportallogin"))));

  public static final List<BaseRule> BASE_NETWORKS = Collections.unmodifiableList(Arrays.asList(
      new BaseRule(
          BASE_NET_LAN,
          "networks",
          "Устройства текущей локальной сети",
          "Подсеть текущего Wi-Fi / локального интерфейса",
          Collections.emptyList()),
      new BaseRule(
          BASE_NET_LINKLOCAL,
          "networks",
          "Устройства с автоматическим локальным адресом",
          "169.254.0.0/16",
          Collections.singletonList("169.254.0.0/16")),
      new BaseRule(
          BASE_NET_DISCOVERY,
          "networks",
          "Обнаружение устройств (mDNS, SSDP, LLMNR)",
          "Локальный multicast (224.0.0.0/4)",
          Collections.singletonList("224.0.0.0/4"))));

  private static final Set<String> VALID_BASE_KEYS = Collections.unmodifiableSet(new LinkedHashSet<>(
      Arrays.asList(BASE_APP_CAPTIVE_PORTAL, BASE_NET_LAN, BASE_NET_LINKLOCAL, BASE_NET_DISCOVERY)));

  private static final Pattern PACKAGE_PATTERN =
      Pattern.compile("^[a-zA-Z][a-zA-Z0-9_]*(\\.[a-zA-Z][a-zA-Z0-9_]*)+$");

  static final class Cidr {
    final long network; // unsigned 32-bit masked network address
    final int prefix;   // 0..32

    Cidr(long network, int prefix) {
      this.prefix = prefix;
      this.network = network & mask(prefix);
    }

    static long mask(int prefix) {
      return prefix == 0 ? 0L : (0xFFFFFFFFL << (32 - prefix)) & 0xFFFFFFFFL;
    }

    long end() {
      return (network | (~mask(prefix) & 0xFFFFFFFFL)) & 0xFFFFFFFFL;
    }

    boolean overlaps(Cidr other) {
      return this.network <= other.end() && other.network <= this.end();
    }

    boolean contains(Cidr other) {
      return this.prefix <= other.prefix && this.network <= other.network && this.end() >= other.end();
    }

    @Override
    public String toString() {
      return ((network >>> 24) & 0xFF) + "."
          + ((network >>> 16) & 0xFF) + "."
          + ((network >>> 8) & 0xFF) + "."
          + (network & 0xFF) + "/" + prefix;
    }
  }

  private static final List<Cidr> VPN_INTERNAL_RESERVED = Collections.unmodifiableList(Arrays.asList(
      parseCidrUnchecked("10.77.0.0/24"),
      parseCidrUnchecked("172.29.246.0/30"),
      parseCidrUnchecked("172.29.247.0/30"),
      parseCidrUnchecked("198.18.254.0/30")));

  private static final List<Cidr> SERVICE_ENDPOINTS_RESERVED = Collections.unmodifiableList(Arrays.asList(
      parseCidrUnchecked("195.209.211.163/32"),
      parseCidrUnchecked("38.180.164.67/32")));

  private static final List<Cidr> PROBE_DNS_RESERVED = Collections.unmodifiableList(Arrays.asList(
      parseCidrUnchecked("1.1.1.1/32"),
      parseCidrUnchecked("1.0.0.1/32"),
      parseCidrUnchecked("9.9.9.9/32")));

  private static final Cidr LOOPBACK_RESERVED = parseCidrUnchecked("127.0.0.0/8");

  public static final class State {
    public final List<String> applications;
    public final List<String> networks;
    public final Set<String> disabledBase;
    public final Map<String, String> appRoutes;

    public State(List<String> applications, List<String> networks, Set<String> disabledBase) {
      this(applications, networks, disabledBase, Collections.emptyMap());
    }

    public State(
        List<String> applications,
        List<String> networks,
        Set<String> disabledBase,
        Map<String, String> appRoutes) {
      this.applications = Collections.unmodifiableList(new ArrayList<>(applications));
      this.networks = Collections.unmodifiableList(new ArrayList<>(networks));
      this.disabledBase = Collections.unmodifiableSet(new TreeSet<>(disabledBase));
      Set<String> appSet = new LinkedHashSet<>(this.applications);
      Map<String, String> normalizedRoutes = new LinkedHashMap<>();
      if (appRoutes != null) {
        for (Map.Entry<String, String> entry : appRoutes.entrySet()) {
          String pkg = entry.getKey();
          String route = entry.getValue();
          if (pkg != null
              && appSet.contains(pkg)
              && isValidRoute(route)
              && !ROUTE_DIRECT.equals(route)) {
            normalizedRoutes.put(pkg, route);
          }
        }
      }
      this.appRoutes = Collections.unmodifiableMap(normalizedRoutes);
    }

    public static State defaults() {
      return new State(
          Collections.emptyList(),
          Collections.emptyList(),
          Collections.emptySet(),
          Collections.emptyMap());
    }

    public boolean isBaseEnabled(String key) {
      return !disabledBase.contains(key);
    }

    public String routeForApplication(String pkg) {
      if (pkg == null || !applications.contains(pkg)) {
        return ROUTE_MAIN_VPN;
      }
      String route = appRoutes.get(pkg);
      return route != null ? route : ROUTE_DIRECT;
    }

    public State setApplicationRoute(String pkg, String route) {
      if (!isValidRoute(route)) {
        throw new IllegalArgumentException("Некорректный маршрут для приложения.");
      }
      String normalizedPkg = normalizeApplication(pkg, null);
      LinkedHashSet<String> nextApps = new LinkedHashSet<>(applications);
      if (!nextApps.contains(normalizedPkg)) {
        if (nextApps.size() >= MAX_CUSTOM_ENTRIES) {
          throw new IllegalArgumentException(
              "Достигнут предел количества исключений приложений (" + MAX_CUSTOM_ENTRIES + ").");
        }
        nextApps.add(normalizedPkg);
      }
      Map<String, String> nextRoutes = new LinkedHashMap<>(appRoutes);
      if (ROUTE_DIRECT.equals(route)) {
        nextRoutes.remove(normalizedPkg);
      } else {
        nextRoutes.put(normalizedPkg, route);
      }
      return new State(new ArrayList<>(nextApps), networks, disabledBase, nextRoutes);
    }

    public State clearProxyReferences(String proxyId) {
      if (proxyId == null || proxyId.isEmpty()) {
        return this;
      }
      String target = ROUTE_PROXY_PREFIX + proxyId;
      Map<String, String> nextRoutes = new LinkedHashMap<>(appRoutes);
      boolean changed = false;
      for (Map.Entry<String, String> entry : nextRoutes.entrySet()) {
        if (target.equals(entry.getValue())) {
          entry.setValue(ROUTE_MAIN_VPN);
          changed = true;
        }
      }
      return changed ? new State(applications, networks, disabledBase, nextRoutes) : this;
    }

    public Map<String, String> proxyAssignedApps() {
      Map<String, String> out = new LinkedHashMap<>();
      for (String pkg : applications) {
        String route = routeForApplication(pkg);
        if (route.startsWith(ROUTE_PROXY_PREFIX)) {
          out.put(pkg, route.substring(ROUTE_PROXY_PREFIX.length()));
        }
      }
      return Collections.unmodifiableMap(out);
    }

    public State addApplication(String raw, String selfPackage) {
      String pkg = normalizeApplication(raw, selfPackage);
      LinkedHashSet<String> next = new LinkedHashSet<>(applications);
      if (!next.contains(pkg) && next.size() >= MAX_CUSTOM_ENTRIES) {
        throw new IllegalArgumentException("Достигнут предел количества исключений приложений (" + MAX_CUSTOM_ENTRIES + ").");
      }
      next.add(pkg);
      return new State(new ArrayList<>(next), networks, disabledBase, appRoutes);
    }

    public State removeApplication(String pkg) {
      List<String> next = new ArrayList<>();
      for (String item : applications) {
        if (!item.equals(pkg)) next.add(item);
      }
      Map<String, String> nextRoutes = new LinkedHashMap<>(appRoutes);
      nextRoutes.remove(pkg);
      return new State(next, networks, disabledBase, nextRoutes);
    }

    public State addNetwork(String raw) {
      String cidr = normalizeNetwork(raw);
      LinkedHashSet<String> next = new LinkedHashSet<>(networks);
      if (!next.contains(cidr) && next.size() >= MAX_CUSTOM_ENTRIES) {
        throw new IllegalArgumentException("Достигнут предел количества исключений IP/подсетей (" + MAX_CUSTOM_ENTRIES + ").");
      }
      next.add(cidr);
      return new State(applications, new ArrayList<>(next), disabledBase, appRoutes);
    }

    public State removeNetwork(String cidr) {
      List<String> next = new ArrayList<>();
      for (String item : networks) {
        if (!item.equals(cidr)) next.add(item);
      }
      return new State(applications, next, disabledBase, appRoutes);
    }

    public State setBaseEnabled(String key, boolean enabled) {
      if (!VALID_BASE_KEYS.contains(key)) {
        throw new IllegalArgumentException("Неизвестное базовое исключение.");
      }
      TreeSet<String> next = new TreeSet<>(disabledBase);
      if (enabled) next.remove(key);
      else next.add(key);
      return new State(applications, networks, next, appRoutes);
    }

    public SortedSet<String> effectiveExcludedApps(String selfPackage) {
      TreeSet<String> out = new TreeSet<>();
      for (String pkg : applications) {
        if (isAllowedApp(pkg, selfPackage) && ROUTE_DIRECT.equals(routeForApplication(pkg))) {
          out.add(pkg);
        }
      }
      for (BaseRule rule : BASE_APPLICATIONS) {
        if (isBaseEnabled(rule.key)) {
          for (String pkg : rule.values) {
            if (isAllowedApp(pkg, selfPackage)) out.add(pkg);
          }
        }
      }
      return out;
    }

    public List<String> effectiveExcludedNetworkList(List<String> connectedLanCidrs) {
      TreeSet<String> out = new TreeSet<>();
      for (String item : networks) {
        try {
          out.add(normalizeNetwork(item));
        } catch (IllegalArgumentException ignored) {
        }
      }
      if (isBaseEnabled(BASE_NET_LAN) && connectedLanCidrs != null) {
        for (String lan : connectedLanCidrs) {
          Cidr parsed = tryParseCidr(lan);
          if (parsed == null || parsed.prefix == 0) continue;
          List<Cidr> safe = subtractAll(parsed, allProtectedForLan());
          for (Cidr part : safe) {
            out.add(part.toString());
          }
        }
      }
      for (BaseRule rule : BASE_NETWORKS) {
        if (BASE_NET_LAN.equals(rule.key)) continue;
        if (isBaseEnabled(rule.key)) {
          out.addAll(rule.values);
        }
      }
      return new ArrayList<>(out);
    }

    /**
     * Returns space-separated IPv4 CIDRs for strongSwan VpnProfile.setExcludedSubnets,
     * or null when no subnets are excluded (strongSwan IPRangeSet.fromString("") returns null!).
     */
    public String effectiveExcludedSubnets(List<String> connectedLanCidrs) {
      List<String> list = effectiveExcludedNetworkList(connectedLanCidrs);
      if (list.isEmpty()) return null;
      StringBuilder sb = new StringBuilder();
      for (int i = 0; i < list.size(); i++) {
        if (i > 0) sb.append(' ');
        sb.append(list.get(i));
      }
      return sb.toString();
    }

    public String fingerprint() {
      List<String> sortedApps = new ArrayList<>(applications);
      Collections.sort(sortedApps);
      List<String> sortedNets = new ArrayList<>(networks);
      Collections.sort(sortedNets);
      List<String> sortedDisabled = new ArrayList<>(disabledBase);
      Collections.sort(sortedDisabled);
      TreeMap<String, String> sortedRoutes = new TreeMap<>(appRoutes);
      return "a=" + sortedApps + ";n=" + sortedNets + ";d=" + sortedDisabled + ";r=" + sortedRoutes;
    }

    public String toJsonString() {
      StringBuilder sb = new StringBuilder();
      sb.append("{\n");
      sb.append("  \"schema\": 1,\n");
      sb.append("  \"applications\": ");
      appendJsonStringArray(sb, applications);
      sb.append(",\n");
      sb.append("  \"networks\": ");
      appendJsonStringArray(sb, networks);
      sb.append(",\n");
      sb.append("  \"disabled_base\": ");
      appendJsonStringArray(sb, new ArrayList<>(disabledBase));
      if (!appRoutes.isEmpty()) {
        sb.append(",\n");
        sb.append("  \"app_routes\": ");
        appendJsonStringMap(sb, new TreeMap<>(appRoutes));
      }
      sb.append("\n}\n");
      return sb.toString();
    }
  }

  public static boolean isValidRoute(String route) {
    if (ROUTE_DIRECT.equals(route) || ROUTE_MAIN_VPN.equals(route)) {
      return true;
    }
    if (route == null || !route.startsWith(ROUTE_PROXY_PREFIX)) {
      return false;
    }
    String proxyId = route.substring(ROUTE_PROXY_PREFIX.length());
    if (proxyId.isEmpty() || proxyId.length() > 64) {
      return false;
    }
    for (int i = 0; i < proxyId.length(); i++) {
      char ch = proxyId.charAt(i);
      if (Character.isWhitespace(ch) || Character.isISOControl(ch) || ch == '"' || ch == '\\') {
        return false;
      }
    }
    return true;
  }

  private static void appendJsonQuoted(StringBuilder sb, String s) {
    sb.append('"');
    for (int j = 0; j < s.length(); j++) {
      char ch = s.charAt(j);
      if (ch == '\\' || ch == '"') sb.append('\\');
      sb.append(ch);
    }
    sb.append('"');
  }

  private static void appendJsonStringMap(StringBuilder sb, Map<String, String> map) {
    sb.append('{');
    int idx = 0;
    for (Map.Entry<String, String> entry : map.entrySet()) {
      if (idx++ > 0) sb.append(", ");
      appendJsonQuoted(sb, entry.getKey());
      sb.append(": ");
      appendJsonQuoted(sb, entry.getValue());
    }
    sb.append('}');
  }

  private static void appendJsonStringArray(StringBuilder sb, List<String> items) {
    sb.append('[');
    for (int i = 0; i < items.size(); i++) {
      if (i > 0) sb.append(", ");
      sb.append('"');
      String s = items.get(i);
      for (int j = 0; j < s.length(); j++) {
        char ch = s.charAt(j);
        if (ch == '\\' || ch == '"') sb.append('\\');
        sb.append(ch);
      }
      sb.append('"');
    }
    sb.append(']');
  }

  private static List<String> extractJsonStringArray(String json, String key) {
    List<String> result = new ArrayList<>();
    Pattern p = Pattern.compile("\"" + Pattern.quote(key) + "\"\\s*:\\s*\\[(.*?)\\]", Pattern.DOTALL);
    Matcher m = p.matcher(json);
    if (!m.find()) return result;
    String body = m.group(1);
    Matcher item = Pattern.compile("\"((?:\\\\.|[^\"\\\\])*)\"").matcher(body);
    while (item.find()) {
      result.add(item.group(1).replace("\\\"", "\"").replace("\\\\", "\\"));
    }
    return result;
  }

  private static Map<String, String> extractJsonStringMap(String json, String key) {
    Map<String, String> result = new LinkedHashMap<>();
    Pattern p = Pattern.compile("\"" + Pattern.quote(key) + "\"\\s*:\\s*\\{");
    Matcher m = p.matcher(json);
    if (!m.find()) return result;
    int start = m.end();
    boolean inString = false;
    boolean escaped = false;
    int end = -1;
    for (int i = start; i < json.length(); i++) {
      char ch = json.charAt(i);
      if (escaped) {
        escaped = false;
      } else if (inString) {
        if (ch == '\\') escaped = true;
        else if (ch == '"') inString = false;
      } else {
        if (ch == '"') inString = true;
        else if (ch == '}') {
          end = i;
          break;
        }
      }
    }
    if (end < 0) return result;
    String body = json.substring(start, end);
    Matcher pair = Pattern.compile(
            "\"((?:\\\\.|[^\"\\\\])*)\"\\s*:\\s*\"((?:\\\\.|[^\"\\\\])*)\"")
        .matcher(body);
    while (pair.find()) {
      String k = pair.group(1).replace("\\\"", "\"").replace("\\\\", "\\");
      String v = pair.group(2).replace("\\\"", "\"").replace("\\\\", "\\");
      result.put(k, v);
    }
    return result;
  }

  private static List<Cidr> allProtectedForLan() {
    List<Cidr> all = new ArrayList<>();
    all.add(LOOPBACK_RESERVED);
    all.addAll(VPN_INTERNAL_RESERVED);
    all.addAll(SERVICE_ENDPOINTS_RESERVED);
    all.addAll(PROBE_DNS_RESERVED);
    return all;
  }

  private static boolean isSelfPackage(String pkg, String selfPackage) {
    return UpdatePolicy.PACKAGE.equals(pkg)
        || (UpdatePolicy.PACKAGE + ".lab").equals(pkg)
        || (selfPackage != null && selfPackage.equals(pkg));
  }

  private static boolean isAllowedApp(String pkg, String selfPackage) {
    return pkg != null
        && pkg.length() <= 255
        && PACKAGE_PATTERN.matcher(pkg).matches()
        && !isSelfPackage(pkg, selfPackage);
  }

  public static String normalizeApplication(String raw, String selfPackage) {
    String pkg = raw == null ? "" : raw.trim();
    if (pkg.isEmpty() || pkg.length() > 255 || !PACKAGE_PATTERN.matcher(pkg).matches()) {
      throw new IllegalArgumentException("Укажите корректное имя пакета Android, например ru.sberbankmobile.");
    }
    if (isSelfPackage(pkg, selfPackage)) {
      throw new IllegalArgumentException("Нельзя исключить само приложение EvgeniumVPN.");
    }
    return pkg;
  }

  public static String normalizeNetwork(String raw) {
    String value = raw == null ? "" : raw.trim();
    if (value.isEmpty() || value.length() > 64) {
      throw new IllegalArgumentException("Укажите IPv4-адрес или подсеть, например 77.88.8.8 или 192.168.1.0/24.");
    }
    if (value.contains(":")) {
      throw new IllegalArgumentException("Поддерживаются только IPv4-адреса и подсети; IPv6 блокируется защитой VPN.");
    }
    Cidr cidr = tryParseCidr(value);
    if (cidr == null) {
      throw new IllegalArgumentException("Укажите IPv4-адрес или подсеть, например 77.88.8.8 или 192.168.1.0/24.");
    }
    if (cidr.prefix == 0) {
      throw new IllegalArgumentException("Нельзя исключить весь интернет (0.0.0.0/0).");
    }
    if (cidr.overlaps(LOOPBACK_RESERVED)) {
      throw new IllegalArgumentException("Локальный диапазон 127.0.0.0/8 не нужно добавлять в исключения.");
    }
    for (Cidr reserved : VPN_INTERNAL_RESERVED) {
      if (cidr.overlaps(reserved)) {
        throw new IllegalArgumentException("Диапазон пересекается со служебной сетью VPN (" + reserved + "). Укажите более узкую подсеть.");
      }
    }
    for (Cidr endpoint : SERVICE_ENDPOINTS_RESERVED) {
      if (cidr.overlaps(endpoint)) {
        throw new IllegalArgumentException("Служебный адрес VPN (" + endpoint + ") уже защищён и не должен добавляться в исключения.");
      }
    }
    for (Cidr probe : PROBE_DNS_RESERVED) {
      if (cidr.overlaps(probe)) {
        throw new IllegalArgumentException("Адрес " + probe + " используется для DNS и проверки выхода VPN. Укажите более узкую подсеть.");
      }
    }
    return cidr.toString();
  }

  static Cidr parseCidrUnchecked(String text) {
    Cidr c = tryParseCidr(text);
    if (c == null) throw new IllegalArgumentException("Bad CIDR: " + text);
    return c;
  }

  static Cidr tryParseCidr(String text) {
    if (text == null) return null;
    String s = text.trim();
    if (s.isEmpty()) return null;
    int slash = s.indexOf('/');
    String ipPart = slash >= 0 ? s.substring(0, slash) : s;
    int prefix = 32;
    if (slash >= 0) {
      String prefixPart = s.substring(slash + 1);
      if (prefixPart.isEmpty() || prefixPart.length() > 2 || !prefixPart.matches("[0-9]+")) {
        return null;
      }
      prefix = Integer.parseInt(prefixPart);
      if (prefix < 0 || prefix > 32) return null;
    }
    String[] octets = ipPart.split("\\.", -1);
    if (octets.length != 4) return null;
    long ip = 0;
    for (String octet : octets) {
      if (octet.isEmpty() || octet.length() > 3 || !octet.matches("[0-9]+")) return null;
      if (octet.length() > 1 && octet.charAt(0) == '0') return null;
      int n = Integer.parseInt(octet);
      if (n < 0 || n > 255) return null;
      ip = (ip << 8) | n;
    }
    return new Cidr(ip, prefix);
  }

  static List<Cidr> subtractAll(Cidr target, List<Cidr> blocks) {
    List<Cidr> current = new ArrayList<>();
    current.add(target);
    for (Cidr block : blocks) {
      List<Cidr> next = new ArrayList<>();
      for (Cidr item : current) {
        if (!item.overlaps(block)) {
          next.add(item);
        } else if (block.contains(item)) {
          // Completely excluded by reserved block.
        } else {
          next.addAll(subtractOne(item, block));
        }
      }
      current = next;
      if (current.isEmpty()) break;
    }
    return current;
  }

  private static List<Cidr> subtractOne(Cidr parent, Cidr hole) {
    List<Cidr> result = new ArrayList<>();
    Cidr cur = parent;
    while (cur.prefix < hole.prefix) {
      int nextPrefix = cur.prefix + 1;
      long bit = 1L << (32 - nextPrefix);
      Cidr left = new Cidr(cur.network, nextPrefix);
      Cidr right = new Cidr(cur.network | bit, nextPrefix);
      if (left.contains(hole)) {
        result.add(right);
        cur = left;
      } else {
        result.add(left);
        cur = right;
      }
    }
    return result;
  }

  public static State fromJson(String json, String selfPackage) {
    if (json == null || json.trim().isEmpty()) return State.defaults();
    try {
      Matcher schemaMatcher = Pattern.compile("\"schema\"\\s*:\\s*([0-9]+)").matcher(json);
      if (schemaMatcher.find() && Integer.parseInt(schemaMatcher.group(1)) != 1) {
        return State.defaults();
      }
      LinkedHashSet<String> apps = new LinkedHashSet<>();
      for (String raw : extractJsonStringArray(json, "applications")) {
        if (apps.size() >= MAX_CUSTOM_ENTRIES) break;
        try {
          apps.add(normalizeApplication(raw, selfPackage));
        } catch (IllegalArgumentException ignored) {
        }
      }
      LinkedHashSet<String> nets = new LinkedHashSet<>();
      for (String raw : extractJsonStringArray(json, "networks")) {
        if (nets.size() >= MAX_CUSTOM_ENTRIES) break;
        try {
          nets.add(normalizeNetwork(raw));
        } catch (IllegalArgumentException ignored) {
        }
      }
      TreeSet<String> disabled = new TreeSet<>();
      for (String key : extractJsonStringArray(json, "disabled_base")) {
        if (VALID_BASE_KEYS.contains(key)) disabled.add(key);
      }
      Map<String, String> routes = new LinkedHashMap<>();
      for (Map.Entry<String, String> entry : extractJsonStringMap(json, "app_routes").entrySet()) {
        try {
          String pkg = normalizeApplication(entry.getKey(), selfPackage);
          String route = entry.getValue();
          if (apps.contains(pkg) && isValidRoute(route) && !ROUTE_DIRECT.equals(route)) {
            routes.put(pkg, route);
          }
        } catch (IllegalArgumentException ignored) {
        }
      }
      return new State(new ArrayList<>(apps), new ArrayList<>(nets), disabled, routes);
    } catch (Exception ignored) {
      return State.defaults();
    }
  }

  public static synchronized State load(Context context) {
    File file = new File(context.getFilesDir(), FILE_NAME);
    if (!file.exists()) return State.defaults();
    try (InputStream in = new AtomicFile(file).openRead()) {
      String raw = new String(Credentials.read(in, 131072), StandardCharsets.UTF_8);
      return fromJson(raw, context.getPackageName());
    } catch (Exception ignored) {
      return State.defaults();
    }
  }

  public static synchronized void save(Context context, State state) throws Exception {
    AtomicFile file = new AtomicFile(new File(context.getFilesDir(), FILE_NAME));
    FileOutputStream out = file.startWrite();
    try {
      out.write(state.toJsonString().getBytes(StandardCharsets.UTF_8));
      file.finishWrite(out);
    } catch (Exception e) {
      file.failWrite(out);
      throw e;
    }
  }

  public static String shortSummary(State state) {
    int apps = state.applications.size();
    int nets = state.networks.size();
    if (apps == 0 && nets == 0) {
      return "Базовые активны · своих пока нет";
    }
    return String.format(Locale.ROOT, "Приложений: %d · IP/подсетей: %d", apps, nets);
  }
}
