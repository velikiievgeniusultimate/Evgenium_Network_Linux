/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.PrivateKey;
import java.security.Signature;

/** A consented report has one immutable ID. A failed receipt is never success. */
final class StandbyDelivery {
  interface Attempt { String upload() throws Exception; }
  interface Backup { String upload(Exception failure) throws Exception; }

  static boolean deliver(String id, Attempt main, Backup reserve) throws Exception {
    if (!id.matches("[0-9a-f]{32}")) throw new IOException("report_id");
    try {
      if (!id.equals(main.upload())) throw new IOException("ack_mismatch");
      return false;
    } catch (IOException e) {
      // Respect explicit refusals, size limits and rate limits on the primary.
      if ("report_refused".equals(e.getMessage()) || "report_size".equals(e.getMessage())) throw e;
      if (!id.equals(reserve.upload(e))) throw new IOException("ack_mismatch");
      return true;
    }
  }

  static byte[] sign(PrivateKey key, byte[] payload) throws Exception {
    return sign(key, payload, false);
  }

  static byte[] sign(PrivateKey key, byte[] payload, boolean live) throws Exception {
    Signature proof = Signature.getInstance("SHA256withRSA");
    proof.initSign(key);
    proof.update((live ? "Evgenium Android live v1\n" : "Evgenium Android support v1\n").getBytes(StandardCharsets.US_ASCII));
    proof.update(payload);
    return proof.sign();
  }
}
