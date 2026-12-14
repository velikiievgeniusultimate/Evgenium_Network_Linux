"""Contract, stubbed-javac compilation, and JVM runtime tests for M10 SM4 Android billing."""
from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ANDROID_ROOT = REPO_ROOT / "android"
OVERLAY_JAVA = ANDROID_ROOT / "overlay/java/org/strongswan/android/evgenium"

ORG_JSON_STUBS = {
    "org/json/JSONException.java": """\
package org.json;
public class JSONException extends Exception {
  public JSONException(String msg) { super(msg); }
}
""",
    "org/json/JSONArray.java": """\
package org.json;
import java.util.*;
public class JSONArray {
  final List<Object> items = new ArrayList<>();
  public JSONArray() {}
  JSONArray(List<Object> items) { this.items.addAll(items); }
  public int length() { return items.size(); }
  public JSONArray put(Object v) { items.add(v); return this; }
  public JSONObject optJSONObject(int i) {
    if (i < 0 || i >= items.size()) return null;
    Object o = items.get(i);
    return o instanceof JSONObject ? (JSONObject) o : null;
  }
  public JSONObject getJSONObject(int i) throws JSONException {
    JSONObject o = optJSONObject(i);
    if (o == null) throw new JSONException("not object at " + i);
    return o;
  }
  @Override public String toString() {
    StringBuilder sb = new StringBuilder("[");
    for (int i = 0; i < items.size(); i++) {
      if (i > 0) sb.append(',');
      sb.append(JSONObject.encodeValue(items.get(i)));
    }
    return sb.append(']').toString();
  }
  public String toString(int indent) { return toString(); }
}
""",
    "org/json/JSONObject.java": """\
package org.json;
import java.util.*;
public class JSONObject {
  public static final Object NULL = new Object() {
    @Override public String toString() { return "null"; }
    @Override public boolean equals(Object o) { return o == this || o == null; }
  };
  final Map<String, Object> map = new LinkedHashMap<>();
  public JSONObject() {}
  public JSONObject(String json) throws JSONException {
    if (json == null) throw new JSONException("null");
    Parser p = new Parser(json);
    Object parsed = p.parseValue();
    p.skipWs();
    if (!(parsed instanceof JSONObject) || p.pos != p.len)
      throw new JSONException("invalid object");
    map.putAll(((JSONObject) parsed).map);
  }
  public boolean has(String k) { return map.containsKey(k); }
  public boolean isNull(String k) { return !map.containsKey(k) || map.get(k) == null || map.get(k) == NULL; }
  public JSONObject put(String k, Object v) { map.put(k, v == null ? NULL : v); return this; }
  public JSONObject put(String k, int v) { map.put(k, Integer.valueOf(v)); return this; }
  public JSONObject put(String k, long v) { map.put(k, Long.valueOf(v)); return this; }
  public JSONObject put(String k, boolean v) { map.put(k, Boolean.valueOf(v)); return this; }
  public String optString(String k) { return optString(k, ""); }
  public String optString(String k, String def) {
    if (!map.containsKey(k)) return def;
    Object v = map.get(k);
    // Match AOSP org.json.JSONObject behavior: JSONObject.NULL stringifies to "null"!
    if (v == NULL) return "null";
    return v == null ? def : String.valueOf(v);
  }
  public String getString(String k) throws JSONException {
    if (isNull(k)) throw new JSONException("missing " + k);
    return String.valueOf(map.get(k));
  }
  public int optInt(String k) { return optInt(k, 0); }
  public int optInt(String k, int def) {
    Object v = map.get(k);
    if (v instanceof Number) return ((Number) v).intValue();
    if (v instanceof String) { try { return Integer.parseInt((String) v); } catch (Exception ignored) {} }
    return def;
  }
  public long optLong(String k) {
    Object v = map.get(k);
    return v instanceof Number ? ((Number) v).longValue() : 0L;
  }
  public long getLong(String k) throws JSONException {
    Object v = map.get(k);
    if (v instanceof Number) return ((Number) v).longValue();
    throw new JSONException("not long " + k);
  }
  public double optDouble(String k) {
    Object v = map.get(k);
    return v instanceof Number ? ((Number) v).doubleValue() : Double.NaN;
  }
  public boolean optBoolean(String k) { return optBoolean(k, false); }
  public boolean optBoolean(String k, boolean def) {
    Object v = map.get(k);
    if (v instanceof Boolean) return ((Boolean) v).booleanValue();
    if (v instanceof String) {
      if ("true".equalsIgnoreCase((String) v)) return true;
      if ("false".equalsIgnoreCase((String) v)) return false;
    }
    return def;
  }
  public JSONObject optJSONObject(String k) {
    Object v = map.get(k);
    return v instanceof JSONObject ? (JSONObject) v : null;
  }
  public JSONObject getJSONObject(String k) throws JSONException {
    JSONObject o = optJSONObject(k);
    if (o == null) throw new JSONException("not object " + k);
    return o;
  }
  public JSONArray optJSONArray(String k) {
    Object v = map.get(k);
    return v instanceof JSONArray ? (JSONArray) v : null;
  }
  public JSONArray getJSONArray(String k) throws JSONException {
    JSONArray a = optJSONArray(k);
    if (a == null) throw new JSONException("not array " + k);
    return a;
  }
  static String encodeValue(Object v) {
    if (v == null || v == NULL) return "null";
    if (v instanceof Boolean || v instanceof Number) return String.valueOf(v);
    if (v instanceof JSONObject || v instanceof JSONArray) return v.toString();
    String s = String.valueOf(v);
    StringBuilder sb = new StringBuilder("\\"");
    for (int i = 0; i < s.length(); i++) {
      char c = s.charAt(i);
      if (c == '\\"' || c == '\\\\') sb.append('\\\\').append(c);
      else if (c == '\\n') sb.append("\\\\n");
      else if (c == '\\r') sb.append("\\\\r");
      else if (c == '\\t') sb.append("\\\\t");
      else sb.append(c);
    }
    return sb.append('\\"').toString();
  }
  @Override public String toString() {
    StringBuilder sb = new StringBuilder("{");
    boolean first = true;
    for (Map.Entry<String, Object> e : map.entrySet()) {
      if (!first) sb.append(',');
      first = false;
      sb.append(encodeValue(e.getKey())).append(':').append(encodeValue(e.getValue()));
    }
    return sb.append('}').toString();
  }
  private static final class Parser {
    final String s; final int len; int pos;
    Parser(String s) { this.s = s; this.len = s.length(); }
    void skipWs() { while (pos < len && Character.isWhitespace(s.charAt(pos))) pos++; }
    Object parseValue() throws JSONException {
      skipWs();
      if (pos >= len) throw new JSONException("eof");
      char c = s.charAt(pos);
      if (c == '{') return parseObject();
      if (c == '[') return parseArray();
      if (c == '\\"') return parseString();
      if (s.startsWith("true", pos)) { pos += 4; return Boolean.TRUE; }
      if (s.startsWith("false", pos)) { pos += 5; return Boolean.FALSE; }
      if (s.startsWith("null", pos)) { pos += 4; return NULL; }
      return parseNumber();
    }
    JSONObject parseObject() throws JSONException {
      pos++; // {
      JSONObject obj = new JSONObject();
      skipWs();
      if (pos < len && s.charAt(pos) == '}') { pos++; return obj; }
      while (true) {
        skipWs();
        if (pos >= len || s.charAt(pos) != '\\"') throw new JSONException("expected key");
        String k = parseString();
        skipWs();
        if (pos >= len || s.charAt(pos) != ':') throw new JSONException("expected :");
        pos++;
        obj.map.put(k, parseValue());
        skipWs();
        if (pos >= len) throw new JSONException("unterminated obj");
        char ch = s.charAt(pos++);
        if (ch == '}') return obj;
        if (ch != ',') throw new JSONException("expected ,");
      }
    }
    JSONArray parseArray() throws JSONException {
      pos++; // [
      JSONArray arr = new JSONArray();
      skipWs();
      if (pos < len && s.charAt(pos) == ']') { pos++; return arr; }
      while (true) {
        arr.put(parseValue());
        skipWs();
        if (pos >= len) throw new JSONException("unterminated arr");
        char ch = s.charAt(pos++);
        if (ch == ']') return arr;
        if (ch != ',') throw new JSONException("expected ,");
      }
    }
    String parseString() throws JSONException {
      pos++; // "
      StringBuilder sb = new StringBuilder();
      while (pos < len) {
        char c = s.charAt(pos++);
        if (c == '\\"') return sb.toString();
        if (c == '\\\\') {
          if (pos >= len) throw new JSONException("bad escape");
          char e = s.charAt(pos++);
          if (e == 'n') sb.append('\\n');
          else if (e == 'r') sb.append('\\r');
          else if (e == 't') sb.append('\\t');
          else if (e == 'u') {
            sb.append((char) Integer.parseInt(s.substring(pos, pos + 4), 16));
            pos += 4;
          } else sb.append(e);
        } else sb.append(c);
      }
      throw new JSONException("unterminated string");
    }
    Number parseNumber() throws JSONException {
      int start = pos;
      if (s.charAt(pos) == '-') pos++;
      while (pos < len && Character.isDigit(s.charAt(pos))) pos++;
      boolean isFloat = false;
      if (pos < len && s.charAt(pos) == '.') {
        isFloat = true; pos++;
        while (pos < len && Character.isDigit(s.charAt(pos))) pos++;
      }
      if (pos == start) throw new JSONException("bad number");
      String raw = s.substring(start, pos);
      try {
        if (isFloat) return Double.valueOf(raw);
        long lv = Long.parseLong(raw);
        if (lv >= Integer.MIN_VALUE && lv <= Integer.MAX_VALUE) return Integer.valueOf((int) lv);
        return Long.valueOf(lv);
      } catch (NumberFormatException e) { throw new JSONException("bad num"); }
    }
  }
}
""",
}

ANDROID_STUBS = {
    "android/content/SharedPreferences.java": """\
package android.content;
import java.util.*;
public interface SharedPreferences {
  interface Editor {
    Editor putString(String k, String v);
    Editor putLong(String k, long v);
    Editor putInt(String k, int v);
    Editor putBoolean(String k, boolean v);
    Editor remove(String k);
    Editor clear();
    boolean commit();
    void apply();
  }
  String getString(String k, String def);
  long getLong(String k, long def);
  int getInt(String k, int def);
  boolean getBoolean(String k, boolean def);
  Editor edit();
}
""",
    "android/content/Context.java": """\
package android.content;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.content.res.AssetManager;
import android.content.res.Resources;
import java.io.*;
import java.util.*;
public class Context {
  public static final int MODE_PRIVATE = 0;
  private final File filesDir;
  private final Map<String, SharedPreferences> prefs = new HashMap<>();
  public Context() { this.filesDir = new File("."); }
  public Context(File filesDir) { this.filesDir = filesDir; }
  public Context getApplicationContext() { return this; }
  public String getPackageName() { return "com.evgenium.network"; }
  public File getFilesDir() { return filesDir; }
  public AssetManager getAssets() { return new AssetManager(); }
  public PackageManager getPackageManager() { return new PackageManager(); }
  public Resources getResources() { return new Resources(); }
  public ApplicationInfo getApplicationInfo() { return new ApplicationInfo(); }
  public <T> T getSystemService(Class<T> c) { return null; }
  public int checkSelfPermission(String p) { return 0; }
  public FileInputStream openFileInput(String name) throws FileNotFoundException {
    return new FileInputStream(new File(filesDir, name));
  }
  public FileOutputStream openFileOutput(String name, int mode) throws FileNotFoundException {
    return new FileOutputStream(new File(filesDir, name));
  }
  public synchronized SharedPreferences getSharedPreferences(String name, int mode) {
    return prefs.computeIfAbsent(name, k -> new InMemPrefs());
  }
  private static final class InMemPrefs implements SharedPreferences {
    private final Map<String, Object> data = new HashMap<>();
    public synchronized String getString(String k, String def) {
      Object v = data.get(k); return v instanceof String ? (String) v : def;
    }
    public synchronized long getLong(String k, long def) {
      Object v = data.get(k); return v instanceof Long ? ((Long) v).longValue() : def;
    }
    public synchronized int getInt(String k, int def) {
      Object v = data.get(k); return v instanceof Integer ? ((Integer) v).intValue() : def;
    }
    public synchronized boolean getBoolean(String k, boolean def) {
      Object v = data.get(k); return v instanceof Boolean ? ((Boolean) v).booleanValue() : def;
    }
    public Editor edit() {
      return new Editor() {
        private final List<Runnable> ops = new ArrayList<>();
        public Editor putString(String k, String v) { ops.add(() -> { if (v == null) data.remove(k); else data.put(k, v); }); return this; }
        public Editor putLong(String k, long v) { ops.add(() -> data.put(k, Long.valueOf(v))); return this; }
        public Editor putInt(String k, int v) { ops.add(() -> data.put(k, Integer.valueOf(v))); return this; }
        public Editor putBoolean(String k, boolean v) { ops.add(() -> data.put(k, Boolean.valueOf(v))); return this; }
        public Editor remove(String k) { ops.add(() -> data.remove(k)); return this; }
        public Editor clear() { ops.add(data::clear); return this; }
        public boolean commit() { synchronized (InMemPrefs.this) { for (Runnable r : ops) r.run(); } return true; }
        public void apply() { commit(); }
      };
    }
  }
}
""",
    "android/content/Intent.java": """\
package android.content;
public class Intent {
  public static final String ACTION_MAIN = "android.intent.action.MAIN";
  public static final String CATEGORY_LAUNCHER = "android.intent.category.LAUNCHER";
  public Intent() {}
  public Intent(String a) {}
  public Intent(Context c, Class<?> cls) {}
  public Intent(String a, android.net.Uri u) {}
  public Intent addCategory(String c) { return this; }
  public Intent setClassName(String p, String c) { return this; }
  public Intent putExtra(String k, String v) { return this; }
  public Intent putExtra(String k, int v) { return this; }
  public Intent setAction(String a) { return this; }
  public String getAction() { return null; }
  public boolean hasExtra(String k) { return false; }
  public String getStringExtra(String k) { return null; }
  public boolean getBooleanExtra(String k, boolean d) { return d; }
  public int getIntExtra(String k, int d) { return d; }
  public void removeExtra(String k) {}
}
""",
    "android/content/DialogInterface.java": """\
package android.content;
public interface DialogInterface {
  interface OnClickListener { void onClick(DialogInterface d, int w); }
  interface OnShowListener { void onShow(DialogInterface d); }
  void dismiss();
}
""",
    "android/content/pm/ApplicationInfo.java": """\
package android.content.pm;
public class ApplicationInfo {
  public static final int FLAG_DEBUGGABLE = 2;
  public static final int FLAG_SYSTEM = 1;
  public static final int FLAG_UPDATED_SYSTEM_APP = 128;
  public int flags;
  public String packageName;
}
""",
    "android/content/pm/ActivityInfo.java": """\
package android.content.pm;
public class ActivityInfo {
  public String packageName;
  public ApplicationInfo applicationInfo;
}
""",
    "android/content/pm/ResolveInfo.java": """\
package android.content.pm;
public class ResolveInfo {
  public ActivityInfo activityInfo;
  public CharSequence loadLabel(PackageManager pm) { return ""; }
}
""",
    "android/content/pm/PackageInfo.java": """\
package android.content.pm;
public class PackageInfo { public String versionName = "0.3.0"; }
""",
    "android/content/pm/PackageManager.java": """\
package android.content.pm;
import android.content.Intent;
import android.graphics.drawable.Drawable;
import java.util.*;
public class PackageManager {
  public static final int PERMISSION_GRANTED = 0;
  public PackageInfo getPackageInfo(String p, int f) throws Exception { return new PackageInfo(); }
  public ApplicationInfo getApplicationInfo(String p, int f) throws Exception { return new ApplicationInfo(); }
  public CharSequence getApplicationLabel(ApplicationInfo a) { return ""; }
  public Drawable getApplicationIcon(ApplicationInfo a) { return null; }
  public Drawable getApplicationIcon(String p) { return null; }
  public List<ResolveInfo> queryIntentActivities(Intent i, int f) { return Collections.emptyList(); }
  public List<ApplicationInfo> getInstalledApplications(int f) { return Collections.emptyList(); }
}
""",
    "android/content/res/AssetManager.java": """\
package android.content.res;
import java.io.*;
public class AssetManager {
  public InputStream open(String f) throws IOException { return new ByteArrayInputStream(new byte[0]); }
}
""",
    "android/content/res/Configuration.java": """\
package android.content.res;
public class Configuration {
  public static final int ORIENTATION_LANDSCAPE = 2;
  public int orientation = 1;
  public int screenHeightDp = 800;
}
""",
    "android/content/res/Resources.java": """\
package android.content.res;
import android.util.DisplayMetrics;
public class Resources {
  public DisplayMetrics getDisplayMetrics() { return new DisplayMetrics(); }
  public Configuration getConfiguration() { return new Configuration(); }
}
""",
    "android/net/Network.java": """\
package android.net;
import java.io.IOException;
import java.net.*;
public class Network {
  public void bindSocket(Socket s) throws IOException {}
  public URLConnection openConnection(URL u) throws IOException { return u.openConnection(); }
}
""",
    "android/net/NetworkCapabilities.java": """\
package android.net;
public class NetworkCapabilities {
  public static final int TRANSPORT_VPN = 4;
  public boolean hasTransport(int t) { return false; }
}
""",
    "android/net/ConnectivityManager.java": """\
package android.net;
public class ConnectivityManager {
  public Network[] getAllNetworks() { return new Network[0]; }
  public NetworkCapabilities getNetworkCapabilities(Network n) { return null; }
}
""",
    "android/net/Uri.java": """\
package android.net;
public class Uri { public static Uri parse(String s) { return new Uri(); } }
""",
    "android/net/VpnService.java": """\
package android.net;
import android.content.*;
import java.net.Socket;
public class VpnService {
  public static Intent prepare(Context c) { return null; }
  public boolean protect(Socket s) { return true; }
}
""",
    "android/os/Build.java": """\
package android.os;
public class Build { public static class VERSION { public static int SDK_INT = 34; } }
""",
    "android/os/Bundle.java": """\
package android.os;
public class Bundle {
  public String getString(String k) { return null; }
  public String getString(String k, String d) { return d; }
  public boolean getBoolean(String k, boolean d) { return d; }
  public int getInt(String k, int d) { return d; }
  public void putString(String k, String v) {}
  public void putInt(String k, int v) {}
  public void putBoolean(String k, boolean v) {}
}
""",
    "android/os/Looper.java": """\
package android.os;
public class Looper { public static Looper getMainLooper() { return new Looper(); } }
""",
    "android/os/Handler.java": """\
package android.os;
public class Handler {
  public Handler(Looper l) {}
  public boolean post(Runnable r) { return true; }
  public boolean postDelayed(Runnable r, long ms) { return true; }
  public void removeCallbacks(Runnable r) {}
  public void removeCallbacksAndMessages(Object t) {}
}
""",
    "android/os/PowerManager.java": """\
package android.os;
public class PowerManager { public boolean isIgnoringBatteryOptimizations(String p) { return true; } }
""",
    "android/os/SystemClock.java": """\
package android.os;
public class SystemClock { public static long elapsedRealtime() { return System.currentTimeMillis(); } }
""",
    "android/provider/Settings.java": """\
package android.provider;
public class Settings {
  public static final String ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS = "ignore_battery";
  public static final String ACTION_APPLICATION_DETAILS_SETTINGS = "app_details";
}
""",
    "android/security/keystore/KeyProperties.java": """\
package android.security.keystore;
public class KeyProperties {
  public static final int PURPOSE_SIGN = 4, PURPOSE_VERIFY = 8, PURPOSE_ENCRYPT = 1, PURPOSE_DECRYPT = 2;
  public static final String DIGEST_NONE = "NONE", DIGEST_SHA256 = "SHA-256", DIGEST_SHA384 = "SHA-384", DIGEST_SHA512 = "SHA-512";
  public static final String ENCRYPTION_PADDING_NONE = "NoPadding", ENCRYPTION_PADDING_RSA_PKCS1 = "PKCS1Padding";
  public static final String SIGNATURE_PADDING_RSA_PKCS1 = "PKCS1", SIGNATURE_PADDING_RSA_PSS = "PSS";
  public static final String BLOCK_MODE_GCM = "GCM";
}
""",
    "android/security/keystore/KeyGenParameterSpec.java": """\
package android.security.keystore;
import java.security.spec.AlgorithmParameterSpec;
public class KeyGenParameterSpec implements AlgorithmParameterSpec {
  public static class Builder {
    public Builder(String a, int p) {}
    public Builder setKeySize(int s) { return this; }
    public Builder setDigests(String... d) { return this; }
    public Builder setEncryptionPaddings(String... p) { return this; }
    public Builder setSignaturePaddings(String... p) { return this; }
    public Builder setBlockModes(String... m) { return this; }
    public KeyGenParameterSpec build() { return new KeyGenParameterSpec(); }
  }
}
""",
    "android/text/Editable.java": "package android.text;\npublic interface Editable extends CharSequence {}\n",
    "android/text/InputFilter.java": """\
package android.text;
public interface InputFilter {
  class LengthFilter implements InputFilter { public LengthFilter(int max) {} }
}
""",
    "android/text/InputType.java": """\
package android.text;
public class InputType {
  public static final int TYPE_CLASS_TEXT = 1, TYPE_CLASS_NUMBER = 2, TYPE_TEXT_FLAG_NO_SUGGESTIONS = 524288, TYPE_TEXT_VARIATION_PASSWORD = 128, TYPE_TEXT_VARIATION_VISIBLE_PASSWORD = 144;
}
""",
    "android/text/TextUtils.java": """\
package android.text;
public class TextUtils { public enum TruncateAt { END, MIDDLE } }
""",
    "android/text/TextWatcher.java": """\
package android.text;
public interface TextWatcher {
  void beforeTextChanged(CharSequence s, int start, int count, int after);
  void onTextChanged(CharSequence s, int start, int before, int count);
  void afterTextChanged(Editable s);
}
""",
    "android/util/AtomicFile.java": """\
package android.util;
import java.io.*;
public class AtomicFile {
  private final File file;
  public AtomicFile(File f) { this.file = f; }
  public FileInputStream openRead() throws FileNotFoundException { return new FileInputStream(file); }
  public FileOutputStream startWrite() throws IOException {
    File p = file.getParentFile();
    if (p != null) p.mkdirs();
    return new FileOutputStream(file);
  }
  public void finishWrite(FileOutputStream s) { try { s.close(); } catch (IOException ignored) {} }
  public void failWrite(FileOutputStream s) { try { s.close(); } catch (IOException ignored) {} }
}
""",
    "android/util/Base64.java": """\
package android.util;
public class Base64 {
  public static final int NO_WRAP = 2;
  public static String encodeToString(byte[] b, int flags) { return java.util.Base64.getEncoder().encodeToString(b); }
  public static byte[] decode(String s, int flags) { return java.util.Base64.getDecoder().decode(s); }
}
""",
    "android/util/DisplayMetrics.java": "package android.util;\npublic class DisplayMetrics { public float density = 2f; }\n",
    "android/util/Log.java": """\
package android.util;
public class Log {
  public static int i(String tag, String msg) { return 0; }
  public static int w(String tag, String msg) { return 0; }
  public static int e(String tag, String msg) { return 0; }
}
""",
    "android/graphics/Typeface.java": """\
package android.graphics;
public class Typeface {
  public static final int BOLD = 1;
  public static final Typeface DEFAULT_BOLD = new Typeface();
  public static final Typeface MONOSPACE = new Typeface();
  public static Typeface create(String fam, int style) { return new Typeface(); }
}
""",
    "android/graphics/drawable/Drawable.java": "package android.graphics.drawable;\npublic class Drawable {}\n",
    "android/graphics/drawable/GradientDrawable.java": """\
package android.graphics.drawable;
public class GradientDrawable extends Drawable {
  public void setColor(int c) {}
  public void setCornerRadius(float r) {}
  public void setStroke(int w, int c) {}
}
""",
    "android/view/Gravity.java": "package android.view;\npublic class Gravity { public static final int CENTER=17, CENTER_VERTICAL=16, BOTTOM=80, START=8388611; }\n",
    "android/view/WindowInsets.java": """\
package android.view;
public class WindowInsets {
  public int getSystemWindowInsetLeft() { return 0; }
  public int getSystemWindowInsetTop() { return 0; }
  public int getSystemWindowInsetRight() { return 0; }
  public int getSystemWindowInsetBottom() { return 0; }
  public WindowInsets consumeSystemWindowInsets() { return this; }
}
""",
    "android/view/Window.java": """\
package android.view;
public class Window {
  public void addFlags(int f) {}
  public void clearFlags(int f) {}
  public void setStatusBarColor(int c) {}
  public void setNavigationBarColor(int c) {}
  public View getDecorView() { return new View(null); }
}
""",
    "android/view/WindowManager.java": "package android.view;\npublic class WindowManager { public static class LayoutParams { public static final int FLAG_SECURE = 8192; } }\n",
    "android/view/ViewGroup.java": """\
package android.view;
public class ViewGroup extends View {
  public ViewGroup(android.content.Context c) { super(c); }
  public void addView(View v) {}
  public void addView(View v, LayoutParams lp) {}
  public void removeView(View v) {}
  public void removeAllViews() {}
  public static class LayoutParams {
    public LayoutParams() {}
    public LayoutParams(int w, int h) {}
  }
  public static class MarginLayoutParams extends LayoutParams {
    public int leftMargin, topMargin, rightMargin, bottomMargin;
    public MarginLayoutParams() {}
    public MarginLayoutParams(int w, int h) { super(w, h); }
    public void setMargins(int l, int t, int r, int b) {}
  }
}
""",
    "android/view/View.java": """\
package android.view;
import android.content.Context;
import android.graphics.drawable.Drawable;
public class View {
  public static final int VISIBLE = 0, GONE = 8, IMPORTANT_FOR_AUTOFILL_NO = 2, ACCESSIBILITY_LIVE_REGION_POLITE = 1;
  public interface OnClickListener { void onClick(View v); }
  public interface OnApplyWindowInsetsListener { WindowInsets onApplyWindowInsets(View v, WindowInsets i); }
  public View(Context c) {}
  public ViewGroup getParent() { return null; }
  public void setBackgroundColor(int c) {}
  public void setBackground(Drawable d) {}
  public void setPadding(int l, int t, int r, int b) {}
  public void setOnApplyWindowInsetsListener(OnApplyWindowInsetsListener l) {}
  public void requestApplyInsets() {}
  public void setContentDescription(CharSequence s) {}
  public void setOnClickListener(OnClickListener l) {}
  public void setAccessibilityLiveRegion(int m) {}
  public void setEnabled(boolean e) {}
  public boolean isEnabled() { return true; }
  public void setAlpha(float a) {}
  public void setVisibility(int v) {}
  public void setLayoutParams(ViewGroup.LayoutParams lp) {}
  public void setImportantForAutofill(int m) {}
  public boolean requestFocus() { return true; }
  public void setSystemUiVisibility(int v) {}
}
""",
    "android/widget/LinearLayout.java": """\
package android.widget;
import android.content.Context;
import android.view.*;
public class LinearLayout extends ViewGroup {
  public static final int VERTICAL = 1, HORIZONTAL = 0;
  public LinearLayout(Context c) { super(c); }
  public void setOrientation(int o) {}
  public void setGravity(int g) {}
  public static class LayoutParams extends ViewGroup.MarginLayoutParams {
    public float weight;
    public LayoutParams(int w, int h) { super(w, h); }
    public LayoutParams(int w, int h, float wt) { super(w, h); weight = wt; }
  }
}
""",
    "android/widget/ScrollView.java": "package android.widget;\nimport android.content.Context;\npublic class ScrollView extends android.view.ViewGroup { public ScrollView(Context c){super(c);} public void setFillViewport(boolean f){} }\n",
    "android/widget/TextView.java": """\
package android.widget;
import android.content.Context;
import android.graphics.Typeface;
import android.text.*;
public class TextView extends android.view.View {
  private CharSequence text = "";
  public TextView(Context c) { super(c); }
  public CharSequence getText() { return text; }
  public void setText(CharSequence s) { text = s == null ? "" : s; }
  public void setTextSize(float s) {}
  public void setTextColor(int c) {}
  public void setTypeface(Typeface t) {}
  public void setGravity(int g) {}
  public void setLetterSpacing(float s) {}
  public void setSingleLine(boolean s) {}
  public void setEllipsize(TextUtils.TruncateAt w) {}
  public void setHint(CharSequence h) {}
  public void setHintTextColor(int c) {}
  public void setInputType(int t) {}
  public void setFilters(InputFilter[] f) {}
  public void setSaveEnabled(boolean e) {}
  public void setTextIsSelectable(boolean s) {}
  public void setError(CharSequence e) {}
  public void addTextChangedListener(TextWatcher w) {}
  public int length() { return text.length(); }
}
""",
    "android/widget/Button.java": """\
package android.widget;
import android.content.Context;
public class Button extends TextView {
  public Button(Context c) { super(c); }
  public void setAllCaps(boolean a) {}
  public void setMinHeight(int h) {}
  public void setMinWidth(int w) {}
}
""",
    "android/widget/EditText.java": """\
package android.widget;
import android.content.Context;
import android.text.Editable;
public class EditText extends TextView {
  public EditText(Context c) { super(c); }
  public void setSelection(int i) {}
  @Override public Editable getText() { return null; }
}
""",
    "android/widget/CompoundButton.java": """\
package android.widget;
import android.content.Context;
public class CompoundButton extends Button {
  public interface OnCheckedChangeListener { void onCheckedChanged(CompoundButton b, boolean c); }
  public CompoundButton(Context c) { super(c); }
  public void setChecked(boolean c) {}
  public void setOnCheckedChangeListener(OnCheckedChangeListener l) {}
}
""",
    "android/widget/Switch.java": "package android.widget;\nimport android.content.Context;\npublic class Switch extends CompoundButton { public Switch(Context c){super(c);} }\n",
    "android/widget/ImageView.java": "package android.widget;\nimport android.content.Context;\npublic class ImageView extends android.view.View { public ImageView(Context c){super(c);} public void setImageDrawable(android.graphics.drawable.Drawable d){} }\n",
    "android/widget/Spinner.java": "package android.widget;\nimport android.content.Context;\npublic class Spinner extends AdapterView<Object> { public Spinner(Context c){super(c);} public void setAdapter(ArrayAdapter<?> a){} public void setSelection(int p){} public int getSelectedItemPosition(){return 0;} public void setOnItemSelectedListener(AdapterView.OnItemSelectedListener l){} }\n",
    "android/widget/ArrayAdapter.java": "package android.widget;\nimport android.content.Context;\npublic class ArrayAdapter<T> { public ArrayAdapter(Context c, int r, T[] o){} }\n",
    "android/widget/AdapterView.java": "package android.widget;\nimport android.content.Context;\nimport android.view.View;\npublic class AdapterView<T> extends View { public AdapterView(Context c){super(c);} public interface OnItemSelectedListener { void onItemSelected(AdapterView<?> p, View v, int pos, long id); void onNothingSelected(AdapterView<?> p); } }\n",
    "android/widget/Toast.java": "package android.widget;\nimport android.content.Context;\npublic class Toast { public static final int LENGTH_LONG = 1; public static Toast makeText(Context c, CharSequence s, int d){return new Toast();} public void show(){} }\n",
    "android/R.java": "package android;\npublic class R { public static class layout { public static final int simple_spinner_dropdown_item = 1; } }\n",
    "android/app/Activity.java": """\
package android.app;
import android.content.*;
import android.os.Bundle;
import android.view.*;
public class Activity extends Context {
  public static final int RESULT_OK = -1;
  protected void onCreate(Bundle b) {}
  protected void onResume() {}
  protected void onPause() {}
  protected void onDestroy() {}
  protected void onNewIntent(Intent i) {}
  protected void onSaveInstanceState(Bundle b) {}
  protected void onActivityResult(int r, int res, Intent d) {}
  public void onBackPressed() {}
  public void setTheme(int r) {}
  public Window getWindow() { return new Window(); }
  public SharedPreferences getPreferences(int m) { return getSharedPreferences("prefs", m); }
  public void setContentView(View v) {}
  public void runOnUiThread(Runnable r) { r.run(); }
  public boolean isDestroyed() { return false; }
  public boolean isFinishing() { return false; }
  public void finish() {}
  public Intent getIntent() { return new Intent(); }
  public void setIntent(Intent i) {}
  public void startActivity(Intent i) {}
  public void startActivityForResult(Intent i, int r) {}
  public void startForegroundService(Intent i) {}
  public void requestPermissions(String[] p, int r) {}
  public android.window.OnBackInvokedDispatcher getOnBackInvokedDispatcher() { return new android.window.OnBackInvokedDispatcher(); }
}
""",
    "android/app/AlertDialog.java": """\
package android.app;
import android.content.*;
import android.view.View;
import android.widget.Button;
public class AlertDialog implements DialogInterface {
  public static final int BUTTON_POSITIVE = -1;
  public boolean isShowing() { return false; }
  public void show() {}
  public void dismiss() {}
  public Button getButton(int which) { return new Button(null); }
  public void setOnShowListener(OnShowListener l) {}
  public static class Builder {
    public Builder(Context c) {}
    public Builder setTitle(CharSequence t) { return this; }
    public Builder setMessage(CharSequence m) { return this; }
    public Builder setView(View v) { return this; }
    public Builder setItems(CharSequence[] i, OnClickListener l) { return this; }
    public Builder setPositiveButton(CharSequence t, OnClickListener l) { return this; }
    public Builder setNegativeButton(CharSequence t, OnClickListener l) { return this; }
    public Builder setNeutralButton(CharSequence t, OnClickListener l) { return this; }
    public AlertDialog create() { return new AlertDialog(); }
    public AlertDialog show() { return new AlertDialog(); }
  }
}
""",
    "android/window/OnBackInvokedCallback.java": "package android.window;\npublic interface OnBackInvokedCallback { void onBackInvoked(); }\n",
    "android/window/OnBackInvokedDispatcher.java": "package android.window;\npublic class OnBackInvokedDispatcher { public static final int PRIORITY_DEFAULT = 0; public void registerOnBackInvokedCallback(int p, OnBackInvokedCallback c){} }\n",
    "org/conscrypt/Conscrypt.java": "package org.conscrypt;\nimport java.security.Provider;\npublic class Conscrypt { public static Provider newProvider() { return null; } }\n",
    "org/strongswan/android/R.java": "package org.strongswan.android;\npublic class R { public static class style { public static final int EvgeniumTheme = 1; } }\n",
    "org/strongswan/android/logic/CharonVpnService.java": """\
package org.strongswan.android.logic;
public class CharonVpnService extends android.net.VpnService {
  public static volatile CharonVpnService evgeniumInstance;
}
""",
    "org/strongswan/android/ui/VpnProfileControlActivity.java": "package org.strongswan.android.ui;\npublic class VpnProfileControlActivity { public static final String DISCONNECT = \"disconnect\"; }\n",
    "org/strongswan/android/evgenium/PeerStubs.java": """\
package org.strongswan.android.evgenium;
import android.content.Context;
import android.net.Network;
import java.io.*;
import java.net.Socket;
import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;

final class BootstrapResponse {
  static String read(InputStream in) throws IOException { return "{}"; }
}
final class NetworkAccess {
  static Network select(Context c) { return null; }
  static List<String> localSubnets(Context c, Network n) { return Collections.emptyList(); }
}
final class UserInput {
  static String token(String s) { return s; }
  static String name(String s) { return s; }
}
final class RenewalPolicy {
  static boolean due(long a, long b, long c) { return false; }
}
final class DiagnosticReports {
  static volatile boolean sending;
  static String progress = "";
  static String summary(Context c) { return ""; }
  static boolean pendingUpload(Context c) { return false; }
  static void send(Context c) {}
}
final class PowerControl extends android.view.View {
  PowerControl(Context c) { super(c); }
  void state(boolean v, boolean r) {}
}
final class Engine {
  static final String[] LABELS = {"Auto"};
  static final String[] IDS = {"auto"};
  static volatile boolean running, verified;
  static volatile String status = "";
  static volatile String appliedExclusions = "";
  static boolean working() { return false; }
}
final class Protection {
  static String summary(Context c) { return ""; }
  static boolean lockdown(Context c) { return false; }
}
final class ConnectionCandidates {
  static int migrateLegacyIndex(int o) { return o; }
}
final class ExclusionPolicy {
  static final String BASE_NET_LAN = "lan";
  static final String ROUTE_DIRECT = "direct", ROUTE_MAIN_VPN = "main_vpn", ROUTE_PROXY_PREFIX = "proxy:";
  static final List<BaseRule> BASE_APPLICATIONS = Collections.emptyList();
  static final List<BaseRule> BASE_NETWORKS = Collections.emptyList();
  static final class BaseRule { public String key, label, detail; }
  static final class State {
    public Set<String> applications = new LinkedHashSet<>();
    public Set<String> networks = new LinkedHashSet<>();
    static State defaults() { return new State(); }
    String fingerprint() { return ""; }
    String routeForApplication(String p) { return ROUTE_DIRECT; }
    State setApplicationRoute(String p, String r) { return this; }
    State clearProxyReferences(String id) { return this; }
    Map<String, String> proxyAssignedApps() { return Collections.emptyMap(); }
    State removeApplication(String p) { return this; }
    State addApplication(String p, String s) { return this; }
    State addNetwork(String n) { return this; }
    State removeNetwork(String n) { return this; }
    boolean isBaseEnabled(String k) { return true; }
    State setBaseEnabled(String k, boolean e) { return this; }
  }
  static State load(Context c) { return new State(); }
  static void save(Context c, State s) {}
  static String shortSummary(State s) { return ""; }
}
final class ProxyPolicy {
  static final int MAX_NAME_CP = 64, MAX_HOST_LEN = 255, MAX_CRED_UTF8_BYTES = 255;
  static final String PROTOCOL_SOCKS5 = "socks5", PROTOCOL_HTTP_HTTPS = "http_https";
  static final class ProxyEntry {
    public String id = "", name = "", protocol = PROTOCOL_SOCKS5, host = "", username = "", password = "";
    public boolean useTls;
    public int port = 8000;
    ProxyEntry(String id, String name, String protocol, boolean useTls, String host, int port, String username, String password) {
      this.id = id; this.name = name; this.protocol = protocol; this.useTls = useTls;
      this.host = host; this.port = port; this.username = username; this.password = password;
    }
    static ProxyEntry create(String name, String protocol, boolean useTls, String host, int port, String username, String password) {
      return new ProxyEntry("id", name, protocol, useTls, host, port, username, password);
    }
    boolean hasCredentials() { return false; }
    String protocolLabel() { return "SOCKS5"; }
  }
  static final class State {
    public List<ProxyEntry> proxies = Collections.emptyList();
    static State defaults() { return new State(); }
    ProxyEntry findById(String id) { return null; }
    State upsert(ProxyEntry entry) { return this; }
    State removeById(String id) { return this; }
    String fingerprint() { return ""; }
  }
  static String normalizeName(String s) { return s; }
  static String normalizeProtocol(String s) { return s; }
  static String normalizeHost(String s) { return s; }
  static int normalizePort(int p) { return p; }
  static String normalizeUsername(String s) { return s; }
  static String normalizePassword(String s) { return s; }
}
final class ProxyVault {
  static ProxyPolicy.State cached(Context c) { return ProxyPolicy.State.defaults(); }
  static ProxyPolicy.State load(Context c) { return ProxyPolicy.State.defaults(); }
  static void save(Context c, ProxyPolicy.State s) {}
  static String shortSummary(ProxyPolicy.State s) { return ""; }
}
final class AppUpdates {
  static final AtomicBoolean busy = new AtomicBoolean(false);
  static volatile String status = "Check updates";
  static int flags() { return 0; }
  static String signer(android.content.pm.PackageInfo p) { return ""; }
  static void check(android.app.Activity a, String c) {}
}
final class UpdatePolicy {
  static final String CHANNEL_STABLE = "stable", CHANNEL_EXPERIMENTAL = "experimental";
  static final String PACKAGE = "com.evgenium.network", SIGNER = "abc";
  static String channelLabel(String c) { return c; }
}
final class VpnWidget { static boolean requestPin(Context c) { return false; } }
final class LiveSupport { LiveSupport(Context c){} void open(){} void dismiss(){} }
final class CarrierLab { static void mobileCheck(Context c){} static void start(Context c){} }
final class TunnelCarrier { static void debugHeartbeatFault(Context c){} static void debugFault(Context c){} }
final class ExitProbe { static String get(Context c) { return ""; } }
final class UserMessages { static String connection(String e) { return ""; } }
""",
}

JVM_BILLING_TEST_DRIVER = """\
package org.strongswan.android.evgenium;

import android.content.Context;
import android.content.SharedPreferences;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.net.ConnectException;
import java.net.SocketTimeoutException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.*;
import org.json.JSONObject;

public final class BillingJvmTestRunner {
  private static void check(boolean cond, String msg) {
    if (!cond) throw new AssertionError(msg);
  }
  private static void checkEq(Object expected, Object actual, String msg) {
    if (!Objects.equals(expected, actual)) {
      throw new AssertionError(msg + ": expected=" + expected + " actual=" + actual);
    }
  }
  private static void writeDeviceProfile(Context ctx, String identity, String deviceId) throws Exception {
    File f = new File(ctx.getFilesDir(), "device.json");
    JSONObject prof = new JSONObject().put("identity", identity).put("server", Credentials.RU);
    try (FileOutputStream out = new FileOutputStream(f)) {
      out.write(prof.toString().getBytes(StandardCharsets.UTF_8));
    }
    if (deviceId != null) {
      ctx.getSharedPreferences("evgenium", 0).edit().putString("device-v2", deviceId).commit();
    }
  }
  private static String sampleBillingJson(
      String tariff, String label, String status, boolean accessEnabled, boolean vpnAllowed,
      boolean inGrace, boolean unpaidNotice, String unpaidText, Integer remainingDays,
      String paidUntil, String graceUntil, String nextPay, int year, int month, String daysArr) {
    String rem = remainingDays == null ? "null" : String.valueOf(remainingDays);
    String pu = paidUntil == null ? "null" : ("\\"" + paidUntil + "\\"");
    String gu = graceUntil == null ? "null" : ("\\"" + graceUntil + "\\"");
    String np = nextPay == null ? "null" : ("\\"" + nextPay + "\\"");
    String ut = unpaidText == null ? "null" : ("\\"" + unpaidText + "\\"");
    return "{\\"schema\\":1,\\"timezone\\":\\"Europe/Moscow\\",\\"today\\":\\"2026-12-09\\","
        + "\\"tariff\\":\\"" + tariff + "\\",\\"tariff_label\\":\\"" + label + "\\","
        + "\\"access_enabled\\":" + accessEnabled + ",\\"vpn_allowed\\":" + vpnAllowed + ","
        + "\\"status\\":\\"" + status + "\\",\\"in_grace\\":" + inGrace + ","
        + "\\"unpaid_notice\\":" + unpaidNotice + ",\\"unpaid_text\\":" + ut + ","
        + "\\"remaining_days\\":" + rem + ",\\"paid_until\\":" + pu + ","
        + "\\"grace_until\\":" + gu + ",\\"next_payment_date\\":" + np + ","
        + "\\"calendar\\":{\\"year\\":" + year + ",\\"month\\":" + month + ",\\"days\\":" + daysArr + "}}";
  }

  public static void main(String[] args) throws Exception {
    // 1. parseBilling across all 7 statuses + envelope + null/corrupt handling
    String infJson = sampleBillingJson("infinite", "Бесконечный", "active_infinite",
        true, true, false, false, null, null, null, null, null, 2026, 12,
        "[{\\"date\\":\\"2026-12-09\\",\\"state\\":\\"infinite\\"}]");
    Credentials.Billing inf = Credentials.parseBilling("{\\"ok\\":true,\\"billing\\":" + infJson + "}");
    check(inf != null, "infinite parsed");
    checkEq("active_infinite", inf.status, "infinite status");
    check(inf.remainingDays == null, "infinite remainingDays must be null");
    checkEq("", inf.paidUntil, "null paid_until must not stringify to literal null");
    checkEq("", inf.graceUntil, "null grace_until must not stringify to literal null");
    checkEq("", inf.nextPaymentDate, "null next_payment_date must not stringify to literal null");
    checkEq("", inf.unpaidText, "null unpaid_text must not stringify to literal null");
    checkEq(1, inf.calendarDays.size(), "calendar days count");
    checkEq("infinite", inf.calendarDays.get(0).state, "calendar day state");

    String[] statuses = {
      "active_infinite", "active_custom", "active_paid",
      "grace_unpaid", "suspended_calendar", "suspended_unpaid", "disabled_by_admin"
    };
    for (String st : statuses) {
      String t = st.contains("infinite") ? "infinite" : st.contains("custom") ? "custom" : "standard";
      boolean acc = !"disabled_by_admin".equals(st);
      boolean vpn = acc && !st.startsWith("suspended_");
      boolean grace = "grace_unpaid".equals(st);
      boolean notice = grace || "suspended_unpaid".equals(st);
      String raw = sampleBillingJson(t, "", st, acc, vpn, grace, notice,
          notice ? "Текущий месяц не оплачен" : null, "infinite".equals(t) ? null : Integer.valueOf(grace ? 0 : 14),
          "2026-12-08", grace ? "2027-01-08" : null, "2026-12-09", 2026, 12, "[]");
      Credentials.Billing parsed = Credentials.parseBilling(raw);
      check(parsed != null, "parsed " + st);
      checkEq(st, parsed.status, "status " + st);
      checkEq(acc, parsed.accessEnabled, "accessEnabled " + st);
      checkEq(vpn, parsed.vpnAllowed, "vpnAllowed " + st);
    }

    check(Credentials.parseBilling(null) == null, "null json");
    check(Credentials.parseBilling("") == null, "empty json");
    check(Credentials.parseBilling("   ") == null, "blank json");
    check(Credentials.parseBilling("{corrupt") == null, "corrupt json");
    check(Credentials.parseBilling("{\\"ok\\":true,\\"billing\\":null}") == null, "null billing envelope");
    check(Credentials.parseBilling("{\\"schema\\":99,\\"tariff\\":\\"standard\\",\\"status\\":\\"active_paid\\"}") == null, "bad schema");

    // 2. Cache, portal fallback, auth-rejection cache clear, network-failure retention, concurrent enroll guard
    File tmpDir = Files.createTempDirectory("evg_billing_ctx_").toFile();
    try {
    Context ctx = new Context(tmpDir);
    String dev1 = "0123456789abcdef0123456789abcdef";
    String id1 = "device-0123456789abcdef01234567";
    String tok1 = "EVN1-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA";
    writeDeviceProfile(ctx, id1, dev1);

    String graceJson = sampleBillingJson("standard", "Стандартный", "grace_unpaid",
        true, true, true, true, "Текущий месяц не оплачен", Integer.valueOf(0),
        "2026-12-08", "2027-01-08", "2026-12-09", 2026, 12,
        "[{\\"date\\":\\"2026-12-01\\",\\"state\\":\\"paid\\"},{\\"date\\":\\"2026-12-09\\",\\"state\\":\\"grace\\"}]");

    // 2a. Primary success caches billing
    Credentials.BillingTransport okPrimary = new Credentials.BillingTransport() {
      public JSONObject primary(Context c, JSONObject body) throws Exception {
        return new JSONObject("{\\"ok\\":true,\\"billing\\":" + graceJson + "}");
      }
      public JSONObject portal(Context c, JSONObject body) throws Exception {
        throw new AssertionError("portal should not be called when primary succeeds");
      }
    };
    Credentials.Billing res1 = Credentials.billing(ctx, true, tok1, okPrimary);
    check(res1 != null && res1.unpaidNotice && "grace_unpaid".equals(res1.status), "primary cached");
    check(Credentials.cachedBilling(ctx) != null, "cache populated");

    // 2b. refresh=false hits cache without transport
    Credentials.BillingTransport failIfCalled = new Credentials.BillingTransport() {
      public JSONObject primary(Context c, JSONObject body) throws Exception {
        throw new AssertionError("transport must not be called on refresh=false");
      }
      public JSONObject portal(Context c, JSONObject body) throws Exception {
        throw new AssertionError("transport must not be called on refresh=false");
      }
    };
    Credentials.Billing cachedRes = Credentials.billing(ctx, false, tok1, failIfCalled);
    checkEq("grace_unpaid", cachedRes.status, "cached returned on !refresh");

    // 2c. Transient primary error falls back to portal and updates cache
    String disabledJson = sampleBillingJson("standard", "Стандартный", "disabled_by_admin",
        false, false, false, false, null, Integer.valueOf(10),
        "2026-12-19", null, null, 2026, 12, "[]");
    Credentials.BillingTransport fallbackPortal = new Credentials.BillingTransport() {
      public JSONObject primary(Context c, JSONObject body) throws Exception {
        throw new SocketTimeoutException("timeout");
      }
      public JSONObject portal(Context c, JSONObject body) throws Exception {
        return new JSONObject("{\\"ok\\":true,\\"billing\\":" + disabledJson + "}");
      }
    };
    Credentials.Billing res2 = Credentials.billing(ctx, true, tok1, fallbackPortal);
    checkEq("disabled_by_admin", res2.status, "portal fallback succeeded");
    check(!res2.accessEnabled && !res2.vpnAllowed, "disabled flags preserved");

    // 2d. Transient errors on both primary and portal MUST preserve existing cache
    Credentials.BillingTransport bothTransient = new Credentials.BillingTransport() {
      public JSONObject primary(Context c, JSONObject body) throws Exception {
        throw new SocketTimeoutException("timeout");
      }
      public JSONObject portal(Context c, JSONObject body) throws Exception {
        throw new ConnectException("offline");
      }
    };
    Credentials.Billing retained = Credentials.billing(ctx, true, tok1, bothTransient);
    check(retained != null && "disabled_by_admin".equals(retained.status), "cache retained on transient error");
    check(Credentials.cachedBilling(ctx) != null, "cachedBilling still present");

    // 2e. Explicit HTTP_401 on portal clears cache and throws
    Credentials.BillingTransport portal401 = new Credentials.BillingTransport() {
      public JSONObject primary(Context c, JSONObject body) throws Exception {
        throw new SocketTimeoutException("timeout");
      }
      public JSONObject portal(Context c, JSONObject body) throws Exception {
        throw new IOException("HTTP_401");
      }
    };
    boolean threw401 = false;
    try {
      Credentials.billing(ctx, true, tok1, portal401);
    } catch (IOException e) {
      threw401 = "HTTP_401".equals(e.getMessage());
    }
    check(threw401, "HTTP_401 throws");
    check(Credentials.cachedBilling(ctx) == null, "HTTP_401 cleared billing cache");

    // 2f. Explicit bootstrap_rejected skips portal fallback, clears cache, and throws
    Credentials.billing(ctx, true, tok1, okPrimary);
    check(Credentials.cachedBilling(ctx) != null, "cache repopulated");
    Credentials.BillingTransport bootRej = new Credentials.BillingTransport() {
      public JSONObject primary(Context c, JSONObject body) throws Exception {
        throw new IOException("bootstrap_rejected");
      }
      public JSONObject portal(Context c, JSONObject body) throws Exception {
        throw new AssertionError("portal must NOT be called on bootstrap_rejected");
      }
    };
    boolean threwRej = false;
    try {
      Credentials.billing(ctx, true, tok1, bootRej);
    } catch (IOException e) {
      threwRej = "bootstrap_rejected".equals(e.getMessage());
    }
    check(threwRej, "bootstrap_rejected throws");
    check(Credentials.cachedBilling(ctx) == null, "bootstrap_rejected cleared billing cache");

    // 2g. Concurrent enroll() switching identity mid-flight must NOT overwrite new account's cache
    Credentials.billing(ctx, true, tok1, okPrimary);
    String id2 = "device-fedcba9876543210fedcba98";
    String dev2 = "fedcba9876543210fedcba9876543210";
    Credentials.BillingTransport concurrentSwitch = new Credentials.BillingTransport() {
      public JSONObject primary(Context c, JSONObject body) throws Exception {
        // Simulate enroll() completing on another thread before this old request returns
        writeDeviceProfile(c, id2, dev2);
        c.getSharedPreferences("evgenium", 0).edit()
            .putString("billing_json", infJson).commit();
        return new JSONObject("{\\"ok\\":true,\\"billing\\":" + disabledJson + "}");
      }
      public JSONObject portal(Context c, JSONObject body) throws Exception {
        throw new AssertionError("unused");
      }
    };
    Credentials.billing(ctx, true, tok1, concurrentSwitch);
    Credentials.Billing afterSwitch = Credentials.cachedBilling(ctx);
    check(afterSwitch != null && "active_infinite".equals(afterSwitch.status),
        "stale concurrent response must not clobber new account cache");

    // 2h. HTTP_403 / billing_disabled / access_disabled throw HTTP_403 while PRESERVING cached billing;
    // HTTP_401 / billing_rejected clear cached billing
    writeDeviceProfile(ctx, id1, dev1);
    Credentials.billing(ctx, true, tok1, okPrimary);
    check(Credentials.cachedBilling(ctx) != null, "cache populated before 2h");

    // 2h-1: Primary HTTP_403 skips portal, throws HTTP_403, preserves cache
    Credentials.BillingTransport primary403 = new Credentials.BillingTransport() {
      public JSONObject primary(Context c, JSONObject body) throws Exception {
        throw new IOException("HTTP_403");
      }
      public JSONObject portal(Context c, JSONObject body) throws Exception {
        throw new AssertionError("portal must NOT be called on HTTP_403");
      }
    };
    boolean threwPrimary403 = false;
    try {
      Credentials.billing(ctx, true, tok1, primary403);
    } catch (IOException e) {
      threwPrimary403 = "HTTP_403".equals(e.getMessage());
    }
    check(threwPrimary403, "primary HTTP_403 throws");
    check(Credentials.cachedBilling(ctx) != null, "primary HTTP_403 must preserve cached billing");

    // 2h-2: Portal HTTP_403 throws HTTP_403, preserves cache
    Credentials.BillingTransport portal403 = new Credentials.BillingTransport() {
      public JSONObject primary(Context c, JSONObject body) throws Exception {
        throw new SocketTimeoutException("timeout");
      }
      public JSONObject portal(Context c, JSONObject body) throws Exception {
        throw new IOException("HTTP_403");
      }
    };
    boolean threwPortal403 = false;
    try {
      Credentials.billing(ctx, true, tok1, portal403);
    } catch (IOException e) {
      threwPortal403 = "HTTP_403".equals(e.getMessage());
    }
    check(threwPortal403, "portal HTTP_403 throws");
    check(Credentials.cachedBilling(ctx) != null, "portal HTTP_403 must preserve cached billing");

    // 2h-3: JSON {"ok": false, "error": "billing_disabled"} throws HTTP_403 and preserves cache
    Credentials.BillingTransport bodyBillingDisabled = new Credentials.BillingTransport() {
      public JSONObject primary(Context c, JSONObject body) throws Exception {
        return new JSONObject("{\\"ok\\":false,\\"error\\":\\"billing_disabled\\"}");
      }
      public JSONObject portal(Context c, JSONObject body) throws Exception {
        throw new AssertionError("unused");
      }
    };
    boolean threwBillingDisabled = false;
    try {
      Credentials.billing(ctx, true, tok1, bodyBillingDisabled);
    } catch (IOException e) {
      threwBillingDisabled = "HTTP_403".equals(e.getMessage());
    }
    check(threwBillingDisabled, "billing_disabled throws HTTP_403");
    check(Credentials.cachedBilling(ctx) != null, "billing_disabled must preserve cached billing");

    // 2h-4: JSON {"ok": false, "error": "access_disabled"} on portal throws HTTP_403 and preserves cache
    Credentials.BillingTransport bodyAccessDisabled = new Credentials.BillingTransport() {
      public JSONObject primary(Context c, JSONObject body) throws Exception {
        throw new SocketTimeoutException("timeout");
      }
      public JSONObject portal(Context c, JSONObject body) throws Exception {
        return new JSONObject("{\\"ok\\":false,\\"error\\":\\"access_disabled\\"}");
      }
    };
    boolean threwAccessDisabled = false;
    try {
      Credentials.billing(ctx, true, tok1, bodyAccessDisabled);
    } catch (IOException e) {
      threwAccessDisabled = "HTTP_403".equals(e.getMessage());
    }
    check(threwAccessDisabled, "access_disabled throws HTTP_403");
    check(Credentials.cachedBilling(ctx) != null, "access_disabled must preserve cached billing");

    // 2h-5: Primary HTTP_401 skips portal, throws HTTP_401, and clears cache
    Credentials.BillingTransport primary401 = new Credentials.BillingTransport() {
      public JSONObject primary(Context c, JSONObject body) throws Exception {
        throw new IOException("HTTP_401");
      }
      public JSONObject portal(Context c, JSONObject body) throws Exception {
        throw new AssertionError("portal must NOT be called on HTTP_401");
      }
    };
    boolean threwPrimary401 = false;
    try {
      Credentials.billing(ctx, true, tok1, primary401);
    } catch (IOException e) {
      threwPrimary401 = "HTTP_401".equals(e.getMessage());
    }
    check(threwPrimary401, "primary HTTP_401 throws");
    check(Credentials.cachedBilling(ctx) == null, "primary HTTP_401 cleared billing cache");

    // 2h-6: Non-403 error envelope (e.g. invalid_token) throws billing_rejected and clears cache
    Credentials.billing(ctx, true, tok1, okPrimary);
    check(Credentials.cachedBilling(ctx) != null, "cache repopulated before 2h-6");
    Credentials.BillingTransport bodyRejected = new Credentials.BillingTransport() {
      public JSONObject primary(Context c, JSONObject body) throws Exception {
        return new JSONObject("{\\"ok\\":false,\\"error\\":\\"invalid_token\\"}");
      }
      public JSONObject portal(Context c, JSONObject body) throws Exception {
        throw new AssertionError("unused");
      }
    };
    boolean threwBillingRejected = false;
    try {
      Credentials.billing(ctx, true, tok1, bodyRejected);
    } catch (IOException e) {
      threwBillingRejected = "billing_rejected".equals(e.getMessage());
    }
    check(threwBillingRejected, "non-403 rejection throws billing_rejected");
    check(Credentials.cachedBilling(ctx) == null, "billing_rejected cleared billing cache");

    // 3. HomeActivity.BillingPolicy pure-Java tests
    checkEq(HomeActivity.BillingPolicy.BannerKind.NONE,
        HomeActivity.BillingPolicy.resolveBanner(false, false, false, true), "missing data => NONE");
    checkEq(HomeActivity.BillingPolicy.BannerKind.CRITICAL_DISABLED,
        HomeActivity.BillingPolicy.resolveBanner(true, false, false, true), "!access_enabled highest priority");
    checkEq(HomeActivity.BillingPolicy.BannerKind.CRITICAL_SUSPENDED,
        HomeActivity.BillingPolicy.resolveBanner(true, true, false, true), "!vpn_allowed beats unpaid");
    checkEq(HomeActivity.BillingPolicy.BannerKind.WARNING_UNPAID,
        HomeActivity.BillingPolicy.resolveBanner(true, true, true, true), "unpaid_notice warning");
    checkEq(HomeActivity.BillingPolicy.BannerKind.NONE,
        HomeActivity.BillingPolicy.resolveBanner(true, true, true, false), "active paid => NONE");

    checkEq("∞", HomeActivity.BillingPolicy.formatRemainingDays("infinite", null), "infinite symbol");
    checkEq("∞", HomeActivity.BillingPolicy.formatRemainingDays("standard", null), "null days => infinity");
    checkEq("12 дн.", HomeActivity.BillingPolicy.formatRemainingDays("standard", Integer.valueOf(12)), "12 days");
    checkEq("0 дн.", HomeActivity.BillingPolicy.formatRemainingDays("custom", Integer.valueOf(-2)), "clamped 0 days");

    checkEq("Бесконечный", HomeActivity.BillingPolicy.tariffLabel("infinite", ""), "infinite label fallback");
    checkEq("Нестандартный", HomeActivity.BillingPolicy.tariffLabel("custom", null), "custom label fallback");
    checkEq("Стандартный", HomeActivity.BillingPolicy.tariffLabel("standard", ""), "standard label fallback");

    // Calendar month lengths and Monday-zero offsets
    checkEq(31, HomeActivity.BillingPolicy.daysInMonth(2024, 1), "Jan 2024 days");
    checkEq(0, HomeActivity.BillingPolicy.firstDayOffsetMondayZero(2024, 1), "2024-01-01 is Monday (offset 0)");
    checkEq(29, HomeActivity.BillingPolicy.daysInMonth(2024, 2), "Leap Feb 2024 days");
    checkEq(3, HomeActivity.BillingPolicy.firstDayOffsetMondayZero(2024, 2), "2024-02-01 is Thursday (offset 3)");
    checkEq(28, HomeActivity.BillingPolicy.daysInMonth(2026, 2), "Non-leap Feb 2026 days");
    checkEq(6, HomeActivity.BillingPolicy.firstDayOffsetMondayZero(2026, 2), "2026-02-01 is Sunday (offset 6)");
    checkEq(30, HomeActivity.BillingPolicy.daysInMonth(2026, 11), "Nov 2026 days");
    checkEq(6, HomeActivity.BillingPolicy.firstDayOffsetMondayZero(2026, 11), "2026-11-01 is Sunday (offset 6)");
    checkEq(0, HomeActivity.BillingPolicy.firstDayOffsetMondayZero(2026, 6), "2026-06-01 is Monday (offset 0)");

    Map<String, String> states = new HashMap<>();
    states.put("2026-12-01", "paid");
    states.put("2026-12-09", "grace");
    List<HomeActivity.BillingPolicy.CalendarCell> cells = HomeActivity.BillingPolicy.buildMonthCells(
        2026, 12, "standard", "2026-12-09", "Europe/Moscow", states);
    checkEq(31, cells.size(), "Dec 2026 cells");
    checkEq("paid", cells.get(0).state, "Dec 1 paid");
    checkEq("grace", cells.get(8).state, "Dec 9 grace");
    check(cells.get(8).isToday, "Dec 9 isToday");
    check(!cells.get(0).isToday, "Dec 1 not isToday");
    checkEq("off", cells.get(15).state, "Dec 16 unmapped defaults to off");

    List<HomeActivity.BillingPolicy.CalendarCell> infCells = HomeActivity.BillingPolicy.buildMonthCells(
        2026, 12, "infinite", "2026-12-09", "", Collections.emptyMap());
    checkEq("infinite", infCells.get(0).state, "infinite unmapped defaults to infinite");

    System.out.println("BILLING_JVM_TESTS_OK");
    } finally {
      File[] files = tmpDir.listFiles();
      if (files != null) for (File f : files) f.delete();
      tmpDir.delete();
    }
  }
}
"""


class TestAndroidM10Billing(unittest.TestCase):
    def test_bootstrap_tls_and_credentials_contracts(self) -> None:
        btls = (OVERLAY_JAVA / "BootstrapTls.java").read_text(encoding="utf-8")
        self.assertIn('!"/enroll".equals(path)', btls)
        self.assertIn('!"/device".equals(path)', btls)
        self.assertIn('!"/billing".equals(path)', btls)
        self.assertIn("Credentials.RU.equals(host)", btls)
        self.assertIn("NetworkAccess.select(context)", btls)

        creds = (OVERLAY_JAVA / "Credentials.java").read_text(encoding="utf-8")
        # M5 contracts preserved
        self.assertIn('PORTAL = "connect.velikiievgenius.com"', creds)
        self.assertIn("/api/session", creds)
        self.assertIn("/api/ikev2/enroll", creds)
        self.assertIn("/api/ikev2/device", creds)
        self.assertIn("cert.verify(ca(c).getPublicKey())", creds)
        self.assertIn('RU.equals(p.getString("server"))', creds)
        self.assertIn("NetworkAccess.select(c)", creds)
        # M10 billing contracts
        self.assertIn('"/billing".equals(path)', creds)
        self.assertIn('!"/api/billing".equals(path)', creds)
        self.assertIn("class Billing", creds)
        self.assertIn("class CalendarDay", creds)
        self.assertIn("parseBilling(String json)", creds)
        self.assertIn("cachedBilling(Context c)", creds)
        self.assertIn("clearBillingCache(Context c)", creds)
        self.assertIn("billing(Context c, boolean refresh)", creds)
        self.assertIn("BILLING_LOCK", creds)
        self.assertIn('"billing_json"', creds)
        self.assertIn("obj.isNull(key)", creds)

    def test_home_activity_billing_ui_and_m5_contracts(self) -> None:
        home = (OVERLAY_JAVA / "HomeActivity.java").read_text(encoding="utf-8")
        # M5 contracts preserved
        self.assertIn("EvgeniumVPN", home)
        self.assertNotIn("Evgenium Network", home)
        self.assertNotIn("Evgenium VPN", home)
        self.assertIn("FLAG_DEBUGGABLE", home)
        self.assertIn("Тестовая версия · ", home)
        self.assertIn("showUpdateChannelDialog", home)
        self.assertIn("AppUpdates.busy.get() ? 250 : 1000", home)
        self.assertIn("protected void onDestroy()", home)
        self.assertIn("ui.removeCallbacksAndMessages(null)", home)
        # M10 billing UI contracts
        self.assertIn("class BillingPolicy", home)
        self.assertIn("Текущий месяц не оплачен", home)
        self.assertIn("Доступ отключён администратором", home)
        self.assertIn("Подписка приостановлена", home)
        self.assertIn("ТАРИФ И КАЛЕНДАРЬ", home)
        self.assertIn("Тариф и календарь", home)
        self.assertIn('"Обновить"', home)
        self.assertIn('"Закрыть"', home)
        self.assertIn('"∞"', home)
        for wd in ('"Пн"', '"Вт"', '"Ср"', '"Чт"', '"Пт"', '"Сб"', '"Вс"'):
            self.assertIn(wd, home)
        self.assertIn("Europe/Moscow", home)
        self.assertIn("billingDialog.dismiss()", home)
        self.assertIn("billingExecutor.shutdownNow()", home)
        self.assertIn("isDestroyed() || isFinishing()", home)

    def test_stubbed_javac_compile_and_jvm_billing_suite(self) -> None:
        with tempfile.TemporaryDirectory(prefix="evg_m10_android_") as tmp:
            tmp_path = Path(tmp)
            src_root = tmp_path / "src"
            for rel, content in {**ORG_JSON_STUBS, **ANDROID_STUBS}.items():
                target = src_root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")

            driver = src_root / "org/strongswan/android/evgenium/BillingJvmTestRunner.java"
            driver.parent.mkdir(parents=True, exist_ok=True)
            driver.write_text(JVM_BILLING_TEST_DRIVER, encoding="utf-8")

            java_files = [str(p) for p in sorted(src_root.rglob("*.java"))] + [
                str(OVERLAY_JAVA / "BootstrapTls.java"),
                str(OVERLAY_JAVA / "Credentials.java"),
                str(OVERLAY_JAVA / "HomeActivity.java"),
            ]
            classes_dir = tmp_path / "classes"
            classes_dir.mkdir()
            cp_c = subprocess.run(
                ["javac", "-encoding", "UTF-8", "-d", str(classes_dir), *java_files],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(cp_c.returncode, 0, f"javac failed:\n{cp_c.stderr}")

            cp_r = subprocess.run(
                ["java", "-cp", str(classes_dir), "org.strongswan.android.evgenium.BillingJvmTestRunner"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(cp_r.returncode, 0, f"java failed:\n{cp_r.stdout}\n{cp_r.stderr}")
            self.assertIn("BILLING_JVM_TESTS_OK", cp_r.stdout)


if __name__ == "__main__":
    unittest.main()
