/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import android.content.Context;
import android.net.Network;
import android.util.Base64;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.security.cert.X509Certificate;
import javax.net.ssl.HttpsURLConnection;
import org.json.JSONObject;

/** Fixed, HTTPS-only inbox. Neither registration tokens nor profile JSON go here. */
final class StarFiveReports {
  private static final String ENDPOINT =
      "https://clbb-downloads.velikiievgenius.com/evgenium/v1/";

  static String certificateState(Context c) throws Exception {
    X509Certificate cert = Credentials.certificate(c);
    long now = System.currentTimeMillis();
    if (cert.getNotAfter().getTime() < now) return "expired";
    if (cert.getNotBefore().getTime() > now) return "not_yet_valid";
    return "valid";
  }

  static JSONObject upload(Context c, String owner, JSONObject report, Exception failure)
      throws Exception {
    if (!DiagnosticFlow.sameOwner(Credentials.profile(c).getString("identity"), owner)
        || report.has("local_identity") || !report.getBoolean("consent"))
      throw new IOException("report_owner_changed");
    Network network = NetworkAccess.select(c);
    String category = Credentials.failureKind(failure);
    String msg = failure.getMessage();
    if ("ack_mismatch".equals(msg)) category = "ack";
    if ("report_http".equals(msg)) category = "http";
    if ("certificate_expired".equals(msg)) category = "certificate";
    report.put("delivery", new JSONObject().put("primary", category)
        .put("certificate", certificateState(c)).put("renewal", Credentials.renewalOutcome)
        .put("network", NetworkAccess.kind(c, network)));
    return post(c, owner, report, false);
  }

  static HttpsURLConnection connect(Context c, URL url) throws IOException {
    // When another VPN is active, use its default network. Binding to a
    // physical interface can be forbidden even without this app's lockdown.
    Network network = Engine.running && !Protection.lockdown(c) ? NetworkAccess.select(c) : null;
    return (HttpsURLConnection) (network != null
        ? network.openConnection(url, Proxy.NO_PROXY) : url.openConnection(Proxy.NO_PROXY));
  }

  static JSONObject live(Context c, String owner, JSONObject message) throws Exception {
    return post(c, owner, message.put("at", System.currentTimeMillis() / 1000), true);
  }

  private static JSONObject post(Context c, String owner, JSONObject report, boolean live)
      throws Exception {
    byte[] data = report.toString().getBytes(StandardCharsets.UTF_8);
    if (data.length > (live ? 2048 : 131072)) throw new IOException("report_size");
    X509Certificate cert = Credentials.certificate(c);
    if (!cert.getSubjectX500Principal().getName().equals("CN=" + owner))
      throw new IOException("report_owner_changed");
    byte[] proof = StandbyDelivery.sign(Credentials.key(), data, live);
    HttpsURLConnection conn = connect(c, new URL(ENDPOINT + (live ? "live" : "report")));
    try {
      conn.setInstanceFollowRedirects(false);
      conn.setUseCaches(false);
      conn.setConnectTimeout(6000);
      conn.setReadTimeout(live ? 5000 : 10000);
      conn.setDoOutput(true);
      conn.setRequestMethod("POST");
      conn.setRequestProperty("Content-Type","application/json");
      conn.setRequestProperty("X-Evg-Device", Base64.encodeToString(cert.getEncoded(),Base64.NO_WRAP));
      conn.setRequestProperty("X-Evg-Proof", Base64.encodeToString(proof, Base64.NO_WRAP));
      conn.setFixedLengthStreamingMode(data.length);
      try (OutputStream out = conn.getOutputStream()) { out.write(data); }
      int status = conn.getResponseCode();
      if (status != 200) throw new IOException("standby_http_" + status);
      try (InputStream in = conn.getInputStream()) {
        return new JSONObject(new String(Credentials.read(in,16384), StandardCharsets.UTF_8));
      }
    } finally { conn.disconnect(); }
  }
}
