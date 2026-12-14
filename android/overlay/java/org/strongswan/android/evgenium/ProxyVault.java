/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import android.content.Context;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.AtomicFile;
import android.util.Base64;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.security.Key;
import java.security.KeyStore;
import java.util.Arrays;
import java.util.Objects;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.spec.GCMParameterSpec;

/**
 * Encrypted persistent storage for {@link ProxyPolicy.State} backed by AndroidKeyStore AES-256-GCM
 * and atomic file writes. Maintains an in-memory cache so UI polling never hits disk or KeyStore.
 * Never included in diagnostic reports or logs.
 */
public final class ProxyVault {
  public static final String FILE_NAME = "proxies.json";
  public static final String KEY_ALIAS = "evgenium-proxy-storage";
  private static final int MAX_FILE_BYTES = 1048576;
  private static final int GCM_IV_BYTES = 12;
  private static final int GCM_TAG_BITS = 128;
  private static final int MIN_SEALED_BYTES = GCM_IV_BYTES + 16;

  private static final Object LOCK = new Object();
  private static ProxyPolicy.State cachedState;
  private static File cachedFile;

  private static final ProxyPolicy.SecretCodec KEYSTORE_CODEC = new ProxyPolicy.SecretCodec() {
    @Override
    public String seal(String plaintext) throws Exception {
      if (plaintext == null || plaintext.isEmpty()) return "";
      Key key = getOrCreateKey();
      Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
      cipher.init(Cipher.ENCRYPT_MODE, key);
      byte[] iv = cipher.getIV();
      if (iv == null || iv.length != GCM_IV_BYTES) {
        throw new IOException("proxy_iv_invalid");
      }
      byte[] ct = cipher.doFinal(plaintext.getBytes(StandardCharsets.UTF_8));
      byte[] combined = new byte[iv.length + ct.length];
      System.arraycopy(iv, 0, combined, 0, iv.length);
      System.arraycopy(ct, 0, combined, iv.length, ct.length);
      return Base64.encodeToString(combined, Base64.NO_WRAP);
    }

    @Override
    public String unseal(String sealed) throws Exception {
      if (sealed == null || sealed.isEmpty()) return "";
      byte[] raw = Base64.decode(sealed, Base64.NO_WRAP);
      if (raw.length < MIN_SEALED_BYTES) {
        throw new IOException("proxy_sealed_invalid");
      }
      KeyStore ks = openKeyStore();
      Key key = ks.getKey(KEY_ALIAS, null);
      if (key == null) {
        throw new IOException("proxy_key_missing");
      }
      Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
      cipher.init(
          Cipher.DECRYPT_MODE,
          key,
          new GCMParameterSpec(GCM_TAG_BITS, Arrays.copyOf(raw, GCM_IV_BYTES)));
      byte[] pt = cipher.doFinal(Arrays.copyOfRange(raw, GCM_IV_BYTES, raw.length));
      return new String(pt, StandardCharsets.UTF_8);
    }
  };

  private ProxyVault() {}

  private static KeyStore openKeyStore() throws Exception {
    KeyStore ks = KeyStore.getInstance("AndroidKeyStore");
    ks.load(null);
    return ks;
  }

  private static Key getOrCreateKey() throws Exception {
    KeyStore ks = openKeyStore();
    if (!ks.containsAlias(KEY_ALIAS)) {
      KeyGenerator gen = KeyGenerator.getInstance("AES", "AndroidKeyStore");
      gen.init(
          new KeyGenParameterSpec.Builder(
                  KEY_ALIAS, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
              .setKeySize(256)
              .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
              .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
              .build());
      gen.generateKey();
      ks = openKeyStore();
    }
    Key key = ks.getKey(KEY_ALIAS, null);
    if (key == null) {
      throw new IOException("proxy_key_unavailable");
    }
    return key;
  }

  private static File storageFile(Context context) {
    Context app = context.getApplicationContext();
    Context target = app != null ? app : context;
    return new File(target.getFilesDir(), FILE_NAME);
  }

  public static ProxyPolicy.State cached(Context context) {
    return load(context);
  }

  public static ProxyPolicy.State load(Context context) {
    if (context == null) {
      return ProxyPolicy.State.defaults();
    }
    File file = storageFile(context);
    synchronized (LOCK) {
      if (cachedState != null && Objects.equals(cachedFile, file)) {
        return cachedState;
      }
      if (!file.exists()) {
        ProxyPolicy.State empty = ProxyPolicy.State.defaults();
        cachedState = empty;
        cachedFile = file;
        return empty;
      }
      try (InputStream in = new AtomicFile(file).openRead()) {
        String raw = new String(readBounded(in, MAX_FILE_BYTES), StandardCharsets.UTF_8);
        ProxyPolicy.State loaded = ProxyPolicy.fromJson(raw, KEYSTORE_CODEC);
        cachedState = loaded;
        cachedFile = file;
        return loaded;
      } catch (Exception ignored) {
        return ProxyPolicy.State.defaults();
      }
    }
  }

  public static void save(Context context, ProxyPolicy.State state) throws Exception {
    if (context == null || state == null) {
      throw new IllegalArgumentException("Invalid proxy vault save arguments.");
    }
    File file = storageFile(context);
    synchronized (LOCK) {
      String json = state.toJsonString(KEYSTORE_CODEC);
      AtomicFile atomic = new AtomicFile(file);
      FileOutputStream out = atomic.startWrite();
      try {
        out.write(json.getBytes(StandardCharsets.UTF_8));
        atomic.finishWrite(out);
      } catch (Exception e) {
        atomic.failWrite(out);
        throw e;
      }
      cachedState = state;
      cachedFile = file;
    }
  }

  public static void clearCache() {
    synchronized (LOCK) {
      cachedState = null;
      cachedFile = null;
    }
  }

  public static String shortSummary(ProxyPolicy.State state) {
    if (state == null || state.proxies.isEmpty()) {
      return "Прокси пока не добавлены";
    }
    return "Сохранено прокси: " + state.proxies.size();
  }

  private static byte[] readBounded(InputStream in, int limit) throws IOException {
    ByteArrayOutputStream out = new ByteArrayOutputStream();
    byte[] buf = new byte[4096];
    int n;
    while ((n = in.read(buf)) != -1) {
      if (out.size() + n > limit) {
        throw new IOException("proxy_file_too_large");
      }
      out.write(buf, 0, n);
    }
    return out.toByteArray();
  }
}
