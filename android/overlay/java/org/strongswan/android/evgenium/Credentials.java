/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import android.content.Context;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.security.*;
import java.security.cert.*;
import java.util.*;
import javax.net.ssl.*;

/** Device keys never leave AndroidKeyStore. Enrollment uses the pinned project CA. */
public final class Credentials {
  public static final String ALIAS = "evgenium-device-v2";
  public static final String RU = "195.209.211.163", EE = "38.180.164.67";
  public static final String PORTAL = "connect.velikiievgenius.com";
  private static final String PREF_BILLING_JSON = "billing_json";
  private static final String PREF_BILLING_AT = "billing_updated_ms";
  private static final Object BILLING_LOCK = new Object();

  public static final class CalendarDay {
    public final String date;
    public final String state;
    public CalendarDay(String date, String state) {
      this.date = date;
      this.state = state;
    }
  }

  public static final class Billing {
    public final int schema;
    public final String timezone;
    public final String today;
    public final String tariff;
    public final String tariffLabel;
    public final boolean accessEnabled;
    public final boolean vpnAllowed;
    public final String status;
    public final boolean inGrace;
    public final boolean unpaidNotice;
    public final String unpaidText;
    public final Integer remainingDays;
    public final String paidUntil;
    public final String graceUntil;
    public final String nextPaymentDate;
    public final int calendarYear;
    public final int calendarMonth;
    public final List<CalendarDay> calendarDays;
    public final String rawJson;

    public Billing(int schema, String timezone, String today, String tariff, String tariffLabel,
        boolean accessEnabled, boolean vpnAllowed, String status, boolean inGrace,
        boolean unpaidNotice, String unpaidText, Integer remainingDays, String paidUntil,
        String graceUntil, String nextPaymentDate, int calendarYear, int calendarMonth,
        List<CalendarDay> calendarDays, String rawJson) {
      this.schema = schema;
      this.timezone = timezone;
      this.today = today;
      this.tariff = tariff;
      this.tariffLabel = tariffLabel;
      this.accessEnabled = accessEnabled;
      this.vpnAllowed = vpnAllowed;
      this.status = status;
      this.inGrace = inGrace;
      this.unpaidNotice = unpaidNotice;
      this.unpaidText = unpaidText;
      this.remainingDays = remainingDays;
      this.paidUntil = paidUntil;
      this.graceUntil = graceUntil;
      this.nextPaymentDate = nextPaymentDate;
      this.calendarYear = calendarYear;
      this.calendarMonth = calendarMonth;
      this.calendarDays = calendarDays;
      this.rawJson = rawJson;
    }
  }

  interface BillingTransport {
    JSONObject primary(Context c, JSONObject body) throws Exception;
    JSONObject portal(Context c, JSONObject body) throws Exception;
  }

  private static final BillingTransport DEFAULT_BILLING_TRANSPORT = new BillingTransport() {
    @Override
    public JSONObject primary(Context c, JSONObject body) throws Exception {
      return request(c, RU, "/billing", body, false);
    }
    @Override
    public JSONObject portal(Context c, JSONObject body) throws Exception {
      return portalRequest(c, "/api/billing", body);
    }
  };
  public static KeyStore store() throws Exception {
    KeyStore s = KeyStore.getInstance("AndroidKeyStore");
    s.load(null);
    return s;
  }
  public static PrivateKey key() throws Exception {
    return (PrivateKey) store().getKey(ALIAS, null);
  }
  public static X509Certificate ca(Context c) throws Exception {
    try (InputStream in = c.getAssets().open("evgenium-ca.pem")) {
      return (X509Certificate) CertificateFactory.getInstance("X.509").generateCertificate(in);
    }
  }
  // AtomicFile.openRead() may remove an unfinished .new file. UI refreshes
  // must not race a renewal. Keep this lock separate from all network calls.
  private static final Object PROFILE_IO = new Object();
  public static JSONObject profile(Context c) throws Exception {
    synchronized (PROFILE_IO) {
      try (InputStream in = new android.util.AtomicFile(new File(c.getFilesDir(), "device.json")).openRead()) {
        return new JSONObject(new String(read(in, 32768), StandardCharsets.UTF_8));
      }
    }
  }
  public static X509Certificate certificate(Context c) throws Exception {
    return (X509Certificate) CertificateFactory.getInstance("X.509").generateCertificate(
        new ByteArrayInputStream(
            profile(c).getString("certificate").getBytes(StandardCharsets.US_ASCII)));
  }
  public static SSLContext tls(Context c, boolean client) throws Exception {
    KeyStore trust = KeyStore.getInstance(KeyStore.getDefaultType());
    trust.load(null);
    trust.setCertificateEntry("ca", ca(c));
    TrustManagerFactory tm =
        TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());
    tm.init(trust);
    KeyManager[] km = null;
    if (client) {
      final PrivateKey k = key();
      final X509Certificate[] chain = {certificate(c), ca(c)};
      km = new KeyManager[] {new X509ExtendedKeyManager(){public String[] getClientAliases(
          String type, Principal[] p){return "RSA".equals(type) ? new String[] {ALIAS} : null;
    }
    public String chooseClientAlias(String[] types, Principal[] p, Socket s) {
      for (String t : types)
        if ("RSA".equals(t))
          return ALIAS;
      return null;
    }
    public String chooseEngineClientAlias(String[] types, Principal[] p, SSLEngine e) {
      return chooseClientAlias(types, p, null);
    }
    public String[] getServerAliases(String t, Principal[] p) {
      return null;
    }
    public String chooseServerAlias(String t, Principal[] p, Socket s) {
      return null;
    }
    public X509Certificate[] getCertificateChain(String a) {
      return ALIAS.equals(a) ? chain : null;
    }
    public PrivateKey getPrivateKey(String a) {
      return ALIAS.equals(a) ? k : null;
    }
  }
};
}
SSLContext ctx = android.os.Build.VERSION.SDK_INT < 29
    ? SSLContext.getInstance("TLS", org.conscrypt.Conscrypt.newProvider())
    : SSLContext.getInstance("TLS");
ctx.init(km, tm.getTrustManagers(), new SecureRandom());
return ctx;
}
public static JSONObject request(
    Context c, String host, String path, JSONObject body, boolean client) throws Exception {
  if (!client && RU.equals(host)
      && ("/enroll".equals(path) || "/device".equals(path) || "/billing".equals(path)))
    return new BootstrapTls(c, tls(c, false).getSocketFactory()).post(path, body);
  HttpsURLConnection conn =
      (HttpsURLConnection) new URL("https://" + host + ":8443" + path).openConnection();
  conn.setSSLSocketFactory(tls(c, client).getSocketFactory());
  conn.setConnectTimeout(8000);
  conn.setReadTimeout(10000);
  conn.setInstanceFollowRedirects(false);
  conn.setRequestMethod("POST");
  conn.setDoOutput(true);
  conn.setRequestProperty("Content-Type", "application/json");
  byte[] payload = body.toString().getBytes(StandardCharsets.UTF_8);
  conn.setFixedLengthStreamingMode(payload.length);
  try {
    try (OutputStream out = conn.getOutputStream()) {
      out.write(payload);
    }
    if (conn.getResponseCode() != 200)
      throw new IOException("HTTP_" + conn.getResponseCode());
    try (InputStream in = conn.getInputStream()) {
      return new JSONObject(new String(read(in, 65536), StandardCharsets.UTF_8));
    }
  } finally {
    conn.disconnect();
  }
}
private static boolean isPortalFallbackEligible(IOException e) {
  String msg = e.getMessage();
  return !"bootstrap_rejected".equals(msg) && !"HTTP_401".equals(msg) && !"HTTP_403".equals(msg);
}
private static boolean shouldClearBillingCacheOnError(IOException e) {
  return e != null && ("bootstrap_rejected".equals(e.getMessage()) || "HTTP_401".equals(e.getMessage()));
}
private static HttpsURLConnection openPortalConnection(Context c, String path) throws IOException {
  URL url = new URL("https://" + PORTAL + path);
  HttpsURLConnection conn;
  org.strongswan.android.logic.CharonVpnService vpn =
      org.strongswan.android.logic.CharonVpnService.evgeniumInstance;
  if (vpn != null) {
    android.net.Network n = NetworkAccess.select(c);
    if (n == null)
      throw new IOException("portal_offline");
    conn = (HttpsURLConnection) n.openConnection(url);
  } else {
    conn = (HttpsURLConnection) url.openConnection();
  }
  conn.setConnectTimeout(8000);
  conn.setReadTimeout(10000);
  conn.setInstanceFollowRedirects(false);
  return conn;
}
private static String extractSessionCookie(List<String> cookies) {
  if (cookies == null)
    return null;
  for (String raw : cookies) {
    if (raw == null)
      continue;
    int semi = raw.indexOf(';');
    String pair = semi >= 0 ? raw.substring(0, semi).trim() : raw.trim();
    if (pair.startsWith("__Host-evg_connect=")) {
      String val = pair.substring("__Host-evg_connect=".length()).trim();
      if (!val.isEmpty())
        return val;
    }
  }
  return null;
}
private static JSONObject portalRequest(Context c, String path, JSONObject body) throws Exception {
  if (!"/api/ikev2/enroll".equals(path) && !"/api/ikev2/device".equals(path)
      && !"/api/billing".equals(path))
    throw new IOException("portal_path");
  String sid;
  String csrf;
  HttpsURLConnection sessionConn = openPortalConnection(c, "/api/session");
  sessionConn.setRequestMethod("GET");
  try {
    int code = sessionConn.getResponseCode();
    if (code != 200)
      throw new IOException("portal_session_http_" + code);
    sid = extractSessionCookie(sessionConn.getHeaderFields().get("Set-Cookie"));
    try (InputStream in = sessionConn.getInputStream()) {
      csrf = new JSONObject(new String(read(in, 16384), StandardCharsets.UTF_8)).getString("csrf");
    }
  } finally {
    sessionConn.disconnect();
  }
  if (sid == null || sid.isEmpty() || csrf == null || csrf.isEmpty())
    throw new IOException("portal_session_invalid");
  byte[] payload = body.toString().getBytes(StandardCharsets.UTF_8);
  HttpsURLConnection postConn = openPortalConnection(c, path);
  postConn.setRequestMethod("POST");
  postConn.setDoOutput(true);
  postConn.setRequestProperty("Content-Type", "application/json");
  postConn.setRequestProperty("Cookie", "__Host-evg_connect=" + sid);
  postConn.setRequestProperty("X-CSRF-Token", csrf);
  postConn.setFixedLengthStreamingMode(payload.length);
  try {
    try (OutputStream out = postConn.getOutputStream()) {
      out.write(payload);
    }
    int code = postConn.getResponseCode();
    if (code == 401 || code == 403)
      throw new IOException("HTTP_" + code);
    if (code != 200)
      throw new IOException("portal_http_" + code);
    try (InputStream in = postConn.getInputStream()) {
      return new JSONObject(new String(read(in, 65536), StandardCharsets.UTF_8));
    }
  } finally {
    postConn.disconnect();
  }
}
static volatile String renewalOutcome = "none";

static String failureKind(Throwable ex) {
  for (Throwable e=ex; e!=null; e=e.getCause()) {
    if (e instanceof java.net.SocketTimeoutException) return "timeout";
    if (e instanceof java.net.UnknownHostException) return "dns";
    if (e instanceof CertificateException || e instanceof CertPathValidatorException) return "certificate";
    if (e instanceof KeyStoreException || e instanceof InvalidKeyException ||
        e instanceof java.security.UnrecoverableKeyException || e instanceof javax.crypto.BadPaddingException)
      return "keystore";
  }
  String msg = String.valueOf(ex.getMessage());
  if (ex instanceof FileNotFoundException || msg.equals("token_storage_invalid")) return "keystore";
  if (msg.equals("profile_storage")) return "storage";
  if (msg.equals("bootstrap_rejected") || msg.equals("enrollment_rejected") ||
      msg.equals("HTTP_401") || msg.equals("HTTP_403")) return "auth";
  if (msg.startsWith("HTTP_") || msg.startsWith("portal_session_http")) return "http";
  if (msg.contains("certificate") || msg.equals("invalid_profile")) return "profile";
  if (ex instanceof javax.net.ssl.SSLException) return "tls";
  if (ex instanceof IOException) return "network";
  return "other";
}

public static synchronized void ensureFresh(Context c) throws Exception {
  X509Certificate previous = certificate(c);
  long now = System.currentTimeMillis();
  android.content.SharedPreferences prefs = c.getSharedPreferences("evgenium", 0);
  if (!RenewalPolicy.due(now, previous.getNotAfter().getTime(), prefs.getLong("renewal-attempt", 0))) {
    previous.checkValidity(); return;
  }
  prefs.edit().putLong("renewal-attempt", now).commit();
  try {
    enroll(c, token(c));
    android.util.Log.i("Evgenium", "certificate_renewed");
  } catch (Exception failure) {
    renewalOutcome = failureKind(failure);
    try {
      previous.checkValidity();
    } catch (CertificateExpiredException expired) {
      // Surface the actual renewal failure, not the expiration that triggered renewal.
      throw new IOException("renewal_failed_" + renewalOutcome, failure);
    }
    android.util.Log.w("Evgenium", "certificate_renewal_deferred_"+failure.getClass().getSimpleName());
  }
}
public static synchronized void enroll(Context c, String token) throws Exception {
  token = UserInput.token(token);
  KeyStore ks = store();
  if (!ks.containsAlias(ALIAS)) {
    KeyPairGenerator gen = KeyPairGenerator.getInstance("RSA", "AndroidKeyStore");
    gen.initialize(new KeyGenParameterSpec
            .Builder(ALIAS, KeyProperties.PURPOSE_SIGN | KeyProperties.PURPOSE_VERIFY)
            .setKeySize(3072)
            .setDigests(KeyProperties.DIGEST_NONE, KeyProperties.DIGEST_SHA256,
                KeyProperties.DIGEST_SHA384, KeyProperties.DIGEST_SHA512)
            .setEncryptionPaddings(
                KeyProperties.ENCRYPTION_PADDING_NONE, KeyProperties.ENCRYPTION_PADDING_RSA_PKCS1)
            .setSignaturePaddings(
                KeyProperties.SIGNATURE_PADDING_RSA_PKCS1, KeyProperties.SIGNATURE_PADDING_RSA_PSS)
            .build());
    gen.generateKeyPair();
    // A lost hardware key is a new device, never a replacement key for an old identity.
    synchronized (BILLING_LOCK) {
      c.getSharedPreferences("evgenium", 0).edit()
          .remove("device-v2")
          .remove(PREF_BILLING_JSON)
          .remove(PREF_BILLING_AT)
          .commit();
    }
  }
  String device = c.getSharedPreferences("evgenium", 0).getString("device-v2", null);
  if (device == null) {
    device = UUID.randomUUID().toString().replace("-", "");
    c.getSharedPreferences("evgenium", 0).edit().putString("device-v2", device).commit();
  }
  byte[] pub = store().getCertificate(ALIAS).getPublicKey().getEncoded();
  byte[] subject = der(0x30,
      der(0x31,
          der(0x30,
              concat(new byte[] {6, 3, 0x55, 4, 3},
                  der(12, "evgenium-device".getBytes(StandardCharsets.UTF_8))))));
  byte[] info = der(0x30, concat(new byte[] {2, 1, 0}, subject, pub, new byte[] {(byte) 0xa0, 0}));
  Signature sig = Signature.getInstance("SHA256withRSA");
  sig.initSign(key());
  sig.update(info);
  byte[] alg = {
      0x30, 0x0d, 6, 9, 0x2a, (byte) 0x86, 0x48, (byte) 0x86, (byte) 0xf7, 0x0d, 1, 1, 0x0b, 5, 0};
  byte[] csr = der(0x30, concat(info, alg, der(3, concat(new byte[] {0}, sig.sign()))));
  String pem = "-----BEGIN CERTIFICATE REQUEST-----\n" + Base64.encodeToString(csr, Base64.NO_WRAP)
      + "\n-----END CERTIFICATE REQUEST-----\n";
  JSONObject enrollBody = new JSONObject().put("token", token).put("device", device).put("csr", pem);
  JSONObject response;
  try {
    response = request(c, RU, "/enroll", enrollBody, false);
  } catch (IOException primaryError) {
    if (!isPortalFallbackEligible(primaryError))
      throw primaryError;
    android.util.Log.w("Evgenium", "enroll_primary_failed_" + primaryError.getClass().getSimpleName());
    response = portalRequest(c, "/api/ikev2/enroll", enrollBody);
  }
  if (!response.optBoolean("ok"))
    throw new IOException("enrollment_rejected");
  JSONObject p = response.getJSONObject("profile");
  if (!p.getString("identity").matches("device-[a-f0-9]{24}") || !RU.equals(p.getString("server")))
    throw new IOException("invalid_profile");
  X509Certificate cert =
      (X509Certificate) CertificateFactory.getInstance("X.509").generateCertificate(
          new ByteArrayInputStream(p.getString("certificate").getBytes(StandardCharsets.US_ASCII)));
  try {
    cert.checkValidity();
  } catch (CertificateNotYetValidException e) {
    long wait = cert.getNotBefore().getTime() - System.currentTimeMillis();
    if (wait < 0 || wait > 5000)
      throw e;
    Thread.sleep(wait + 100);
    cert.checkValidity();
  }
  cert.verify(ca(c).getPublicKey());
  if (!cert.getSubjectX500Principal().getName().equals("CN=" + p.getString("identity"))
      || cert.getBasicConstraints() != -1 || cert.getExtendedKeyUsage() == null
      || !cert.getExtendedKeyUsage().contains("1.3.6.1.5.5.7.3.2"))
    throw new IOException("invalid_profile");
  if (!Arrays.equals(cert.getPublicKey().getEncoded(), pub))
    throw new IOException("certificate_key_mismatch");
  String previousIdentity = "";
  try { previousIdentity = profile(c).optString("identity", ""); } catch (Exception ignored) {}
  // Commit the certificate and encrypted token together. A crash must not mix accounts.
  p.put("sealed_token", Base64.encodeToString(sealToken(token), Base64.NO_WRAP));
  writeProfile(c, p);
  renewalOutcome = "ok";
  new File(c.getFilesDir(), "token.sealed").delete(); // migrated legacy storage
  JSONObject embeddedBilling = response.isNull("billing") ? null : response.optJSONObject("billing");
  if (embeddedBilling != null && parseBilling(embeddedBilling.toString()) != null) {
    cacheBilling(c, embeddedBilling);
  } else if (!previousIdentity.equals(p.getString("identity"))) {
    clearBillingCache(c);
  }
  if (!previousIdentity.isEmpty() && !previousIdentity.equals(p.getString("identity"))) {
    // Do not attribute the previous account's pending diagnostics to the new account.
    for (String name : new String[] {"support-preview.json", "support-preview.json.bak",
        "diagnostics.jsonl", "diagnostics.previous.jsonl", "ranking-wifi.json", "ranking-cellular.json"})
      new File(c.getFilesDir(), name).delete();
    c.getSharedPreferences("evgenium-reports", 0).edit().clear().commit();
    DiagnosticReports.progress = "";
  }
}
// Only an existing signed public device certificate may be replaced. The
// account, access settings, encrypted token and AndroidKeyStore key stay intact.
static synchronized boolean acceptRenewed(Context c, String owner, String pem) throws Exception {
  JSONObject p = profile(c);
  if (!owner.equals(p.getString("identity")) || !owner.matches("device-[a-f0-9]{24}"))
    return false;
  X509Certificate prior = certificate(c);
  if (prior.getNotAfter().getTime() >= System.currentTimeMillis()) return false;
  X509Certificate next = (X509Certificate) CertificateFactory.getInstance("X.509")
      .generateCertificate(new ByteArrayInputStream(pem.getBytes(StandardCharsets.US_ASCII)));
  X509Certificate authority = ca(c);
  authority.checkValidity();
  next.verify(authority.getPublicKey());
  next.checkValidity();
  if (!next.getIssuerX500Principal().equals(authority.getSubjectX500Principal())
      || !next.getSubjectX500Principal().equals(prior.getSubjectX500Principal())
      || !next.getSubjectX500Principal().getName().equals("CN=" + owner)
      || next.getBasicConstraints() != -1 || next.getKeyUsage() == null || !next.getKeyUsage()[0]
      || next.getExtendedKeyUsage() == null || !next.getExtendedKeyUsage().contains("1.3.6.1.5.5.7.3.2")
      || !Arrays.equals(next.getPublicKey().getEncoded(), prior.getPublicKey().getEncoded())
      || !Arrays.equals(next.getPublicKey().getEncoded(),
          store().getCertificate(ALIAS).getPublicKey().getEncoded())) return false;
  p.put("certificate", pem);
  writeProfile(c, p);
  renewalOutcome = "ok";
  return true;
}
private static void writeProfile(Context c, JSONObject p) throws Exception {
  byte[] expected = p.toString().getBytes(StandardCharsets.UTF_8);
  if (expected.length > 32768) throw new IOException("profile_storage");
  synchronized (PROFILE_IO) {
    android.util.AtomicFile file = new android.util.AtomicFile(new File(c.getFilesDir(), "device.json"));
    FileOutputStream out = file.startWrite();
    try {
      out.write(expected);
      file.finishWrite(out);
    } catch (Exception e) { file.failWrite(out); throw e; }
    // Some Android builds log rename failures without throwing. Don't remove
    // the legacy sealed token, update caches or report success until readback.
    try (InputStream in = file.openRead()) {
      if (!Arrays.equals(expected, read(in, 32768))) throw new IOException("profile_storage");
    }
  }
}
private static byte[] sealToken(String token) throws Exception {
  final String alias = "evgenium-token-storage";
  KeyStore ks = store();
  if (!ks.containsAlias(alias)) {
    javax.crypto.KeyGenerator gen = javax.crypto.KeyGenerator.getInstance("AES", "AndroidKeyStore");
    gen.init(new KeyGenParameterSpec
            .Builder(alias, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .build());
    gen.generateKey();
  }
  javax.crypto.Cipher cipher = javax.crypto.Cipher.getInstance("AES/GCM/NoPadding");
  cipher.init(javax.crypto.Cipher.ENCRYPT_MODE, store().getKey(alias, null));
  return concat(cipher.getIV(), cipher.doFinal(token.getBytes(StandardCharsets.UTF_8)));
}
public static String token(Context c) throws Exception {
  byte[] sealed;
  String embedded = profile(c).optString("sealed_token", "");
  if (!embedded.isEmpty()) sealed = Base64.decode(embedded, Base64.NO_WRAP);
  else try (InputStream in = c.openFileInput("token.sealed")) {
    sealed = read(in, 512);
  }
  if (sealed.length < 28)
    throw new IOException("token_storage_invalid");
  javax.crypto.Cipher cipher = javax.crypto.Cipher.getInstance("AES/GCM/NoPadding");
  cipher.init(javax.crypto.Cipher.DECRYPT_MODE, store().getKey("evgenium-token-storage", null),
      new javax.crypto.spec.GCMParameterSpec(128, Arrays.copyOf(sealed, 12)));
  return new String(
      cipher.doFinal(Arrays.copyOfRange(sealed, 12, sealed.length)), StandardCharsets.UTF_8);
}
public static synchronized String rename(Context c, String name) throws Exception {
  name = UserInput.name(name);
  String device = c.getSharedPreferences("evgenium", 0).getString("device-v2", null);
  JSONObject renameBody = new JSONObject().put("token", token(c)).put("device", device).put("name", name);
  JSONObject response;
  try {
    response = request(c, RU, "/device", renameBody, false);
  } catch (IOException primaryError) {
    if (!isPortalFallbackEligible(primaryError))
      throw primaryError;
    android.util.Log.w("Evgenium", "rename_primary_failed_" + primaryError.getClass().getSimpleName());
    response = portalRequest(c, "/api/ikev2/device", renameBody);
  }
  if (!response.optBoolean("ok"))
    throw new IOException("rename_rejected");
  String actual = response.getJSONObject("device").getString("name");
  JSONObject p = profile(c);
  p.put("device_name", actual);
  writeProfile(c, p);
  JSONObject embeddedBilling = response.isNull("billing") ? null : response.optJSONObject("billing");
  if (embeddedBilling != null && parseBilling(embeddedBilling.toString()) != null) {
    cacheBilling(c, embeddedBilling);
  }
  return actual;
}
private static String optNullableString(JSONObject obj, String key) {
  if (obj == null || !obj.has(key) || obj.isNull(key))
    return "";
  String val = obj.optString(key, "");
  return "null".equals(val) ? "" : val;
}
public static Billing parseBilling(String json) {
  if (json == null || json.trim().isEmpty())
    return null;
  try {
    JSONObject obj = new JSONObject(json);
    if (obj.has("billing")) {
      if (obj.isNull("billing"))
        return null;
      JSONObject inner = obj.optJSONObject("billing");
      if (inner == null)
        return null;
      obj = inner;
    }
    int schema = obj.optInt("schema", 1);
    if (schema != 1)
      return null;
    String tariff = optNullableString(obj, "tariff");
    String status = optNullableString(obj, "status");
    if (tariff.isEmpty() || status.isEmpty())
      return null;
    String timezone = optNullableString(obj, "timezone");
    String today = optNullableString(obj, "today");
    String tariffLabel = optNullableString(obj, "tariff_label");
    boolean accessEnabled = obj.optBoolean("access_enabled", true);
    boolean vpnAllowed = obj.optBoolean("vpn_allowed", true);
    boolean inGrace = obj.optBoolean("in_grace", false);
    boolean unpaidNotice = obj.optBoolean("unpaid_notice", false);
    String unpaidText = optNullableString(obj, "unpaid_text");
    Integer remainingDays = (!obj.has("remaining_days") || obj.isNull("remaining_days"))
        ? null
        : Integer.valueOf(obj.optInt("remaining_days", 0));
    String paidUntil = optNullableString(obj, "paid_until");
    String graceUntil = optNullableString(obj, "grace_until");
    String nextPaymentDate = optNullableString(obj, "next_payment_date");
    int calYear = 0;
    int calMonth = 0;
    List<CalendarDay> days = new ArrayList<>();
    JSONObject cal = obj.isNull("calendar") ? null : obj.optJSONObject("calendar");
    if (cal != null) {
      calYear = cal.optInt("year", 0);
      calMonth = cal.optInt("month", 0);
      JSONArray arr = cal.isNull("days") ? null : cal.optJSONArray("days");
      if (arr != null) {
        for (int i = 0; i < arr.length(); i++) {
          JSONObject d = arr.optJSONObject(i);
          if (d == null)
            continue;
          String dateStr = optNullableString(d, "date");
          String stateStr = optNullableString(d, "state");
          if (!dateStr.isEmpty())
            days.add(new CalendarDay(dateStr, stateStr));
        }
      }
    }
    return new Billing(schema, timezone, today, tariff, tariffLabel, accessEnabled, vpnAllowed,
        status, inGrace, unpaidNotice, unpaidText, remainingDays, paidUntil, graceUntil,
        nextPaymentDate, calYear, calMonth, Collections.unmodifiableList(days), obj.toString());
  } catch (Exception ignored) {
    return null;
  }
}
public static Billing cachedBilling(Context c) {
  if (c == null)
    return null;
  String raw;
  synchronized (BILLING_LOCK) {
    raw = c.getSharedPreferences("evgenium", 0).getString(PREF_BILLING_JSON, null);
  }
  return parseBilling(raw);
}
private static Billing cacheBilling(Context c, JSONObject billingObj) {
  if (c == null || billingObj == null)
    return null;
  Billing parsed = parseBilling(billingObj.toString());
  if (parsed == null)
    return null;
  synchronized (BILLING_LOCK) {
    c.getSharedPreferences("evgenium", 0).edit()
        .putString(PREF_BILLING_JSON, parsed.rawJson)
        .putLong(PREF_BILLING_AT, System.currentTimeMillis())
        .commit();
  }
  return parsed;
}
public static void clearBillingCache(Context c) {
  if (c == null)
    return;
  synchronized (BILLING_LOCK) {
    c.getSharedPreferences("evgenium", 0).edit()
        .remove(PREF_BILLING_JSON)
        .remove(PREF_BILLING_AT)
        .commit();
  }
}
private static boolean identityAndDeviceMatch(Context c, String identityBefore, String deviceBefore) {
  String deviceNow = c.getSharedPreferences("evgenium", 0).getString("device-v2", null);
  String identityNow = "";
  try {
    identityNow = profile(c).optString("identity", "");
  } catch (Exception ignored) {
  }
  return Objects.equals(identityBefore, identityNow) && Objects.equals(deviceBefore, deviceNow);
}
private static void clearBillingCacheIfMatching(Context c, String identityBefore, String deviceBefore) {
  synchronized (BILLING_LOCK) {
    if (identityAndDeviceMatch(c, identityBefore, deviceBefore)) {
      c.getSharedPreferences("evgenium", 0).edit()
          .remove(PREF_BILLING_JSON)
          .remove(PREF_BILLING_AT)
          .commit();
    }
  }
}
public static Billing billing(Context c, boolean refresh) throws Exception {
  if (c == null)
    return null;
  if (!refresh) {
    Billing cached = cachedBilling(c);
    if (cached != null)
      return cached;
  }
  String device = c.getSharedPreferences("evgenium", 0).getString("device-v2", null);
  if (device == null || !device.matches("[a-f0-9]{32}"))
    return null;
  String tok = token(c);
  return billing(c, refresh, tok, DEFAULT_BILLING_TRANSPORT);
}
static Billing billing(
    Context c, boolean refresh, String tok, BillingTransport transport) throws Exception {
  if (c == null)
    return null;
  if (!refresh) {
    Billing cached = cachedBilling(c);
    if (cached != null)
      return cached;
  }
  String device = c.getSharedPreferences("evgenium", 0).getString("device-v2", null);
  if (device == null || !device.matches("[a-f0-9]{32}") || tok == null || tok.isEmpty())
    return null;
  String identityBefore = "";
  try {
    identityBefore = profile(c).optString("identity", "");
  } catch (Exception ignored) {
  }
  final String deviceBefore = device;
  JSONObject body = new JSONObject().put("token", tok).put("device", device);
  JSONObject response;
  try {
    response = transport.primary(c, body);
  } catch (IOException primaryError) {
    if (!isPortalFallbackEligible(primaryError)) {
      if (shouldClearBillingCacheOnError(primaryError)) {
        clearBillingCacheIfMatching(c, identityBefore, deviceBefore);
      }
      throw primaryError;
    }
    android.util.Log.w("Evgenium", "billing_primary_failed_" + primaryError.getClass().getSimpleName());
    try {
      response = transport.portal(c, body);
    } catch (IOException portalError) {
      if (!isPortalFallbackEligible(portalError)) {
        if (shouldClearBillingCacheOnError(portalError)) {
          clearBillingCacheIfMatching(c, identityBefore, deviceBefore);
        }
        throw portalError;
      }
      android.util.Log.w("Evgenium", "billing_refresh_failed_" + portalError.getClass().getSimpleName());
      return cachedBilling(c);
    } catch (Exception portalErr) {
      android.util.Log.w("Evgenium", "billing_refresh_failed_" + portalErr.getClass().getSimpleName());
      return cachedBilling(c);
    }
  } catch (Exception primaryErr) {
    android.util.Log.w("Evgenium", "billing_refresh_failed_" + primaryErr.getClass().getSimpleName());
    return cachedBilling(c);
  }
  if (response == null || !response.optBoolean("ok")) {
    if (response != null
        && ("billing_disabled".equals(response.optString("error"))
            || "access_disabled".equals(response.optString("error")))) {
      throw new IOException("HTTP_403");
    }
    clearBillingCacheIfMatching(c, identityBefore, deviceBefore);
    throw new IOException("billing_rejected");
  }
  JSONObject billingObj = response.isNull("billing") ? null : response.optJSONObject("billing");
  Billing parsed = billingObj == null ? null : parseBilling(billingObj.toString());
  if (parsed == null) {
    android.util.Log.w("Evgenium", "billing_parse_failed");
    return cachedBilling(c);
  }
  synchronized (BILLING_LOCK) {
    if (identityAndDeviceMatch(c, identityBefore, deviceBefore)) {
      c.getSharedPreferences("evgenium", 0).edit()
          .putString(PREF_BILLING_JSON, parsed.rawJson)
          .putLong(PREF_BILLING_AT, System.currentTimeMillis())
          .commit();
    }
  }
  return parsed;
}
public static byte[] read(InputStream in, int limit) throws IOException {
  ByteArrayOutputStream out = new ByteArrayOutputStream();
  byte[] b = new byte[4096];
  int n;
  while ((n = in.read(b)) != -1) {
    if (out.size() + n > limit)
      throw new IOException("response_too_large");
    out.write(b, 0, n);
  }
  return out.toByteArray();
}
static byte[] concat(byte[]... parts) {
  ByteArrayOutputStream b = new ByteArrayOutputStream();
  for (byte[] p : parts) b.write(p, 0, p.length);
  return b.toByteArray();
}
static byte[] der(int tag, byte[] data) {
  byte[] size = data.length < 128 ? new byte[] {(byte) data.length}
      : data.length < 256 ? new byte[] {(byte) 0x81, (byte) data.length}
                          : new byte[] {(byte) 0x82, (byte) (data.length >> 8), (byte) data.length};
  return concat(new byte[] {(byte) tag}, size, data);
}
}
