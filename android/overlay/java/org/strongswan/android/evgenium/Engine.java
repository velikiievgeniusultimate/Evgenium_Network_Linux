/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;
import android.app.*;
import android.content.*;
import android.net.*;
import android.os.*;
import android.util.Log;
import org.json.*;
import org.strongswan.android.data.*;
import org.strongswan.android.logic.*;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;
import javax.net.ssl.HttpsURLConnection;

/**
 * Single owner of connection orchestration; UI only sends commands and
 * displays state.
 */
public class Engine extends Service {
  public static final String[] IDS = {"ru-udp", "ee-tls", "ee-evgt", "ee-evgt-ru"};
  public static final String[] LABELS = {"HSVDS → Эстония", "Эстония · TLS",
      "Эстония · EvgeniumTunnel", "EvgeniumTunnel · HSVDS → Эстония"};
  public static volatile String status = "Не подключено";
  public static volatile String current = "";
  public static volatile String appliedExclusions = "";
  public static volatile boolean running, verified, diagnosing;
  private static volatile Engine instance;
  public static boolean working() {
    Engine e = instance;
    return e != null && e.busy;
  }
  private volatile VpnStateService vpn;
  private volatile boolean cancel;
  private volatile String diagnosticRun = "";
  private long nextTransferAt;
  private final ExecutorService worker = Executors.newSingleThreadExecutor();
  private final Handler handler = new Handler(Looper.getMainLooper());
  private volatile Network connectedNetwork;
  private Network attemptedNetwork;
  private Network operationNetwork;
  private String operationKind = "unknown";
  private volatile long generation;
  private int consecutive;
  private volatile long nextHealthAt;
  private android.os.PowerManager.WakeLock labWake;
  private volatile boolean busy;
  private final RecoveryPolicy recovery = new RecoveryPolicy();
  private final ConnectionGuard connectionGuard = new ConnectionGuard();
  private final StableRoutePolicy stableRoute = new StableRoutePolicy();
  private volatile Network retryNetwork;
  private int wantedRoute = -1;
  private int lastVerifiedRoute = -1;
  private boolean migratedIndicesNow;
  private final VpnStateService.VpnStateListener nativeStateListener = () -> {
    VpnStateService v = vpn;
    if (v == null || v.getState() != VpnStateService.State.CONNECTED) {
      stableRoute.reset();
      if (!busy && verified) nextHealthAt = 0;
    }
  };
  private final ServiceConnection connection = new ServiceConnection() {
    public void onServiceConnected(ComponentName n, IBinder b) {
      vpn = ((VpnStateService.LocalBinder) b).getService();
      vpn.registerListener(nativeStateListener);
    }
    public void onServiceDisconnected(ComponentName n) {
      stableRoute.reset();
      vpn = null;
    }
  };
  @Override
  public void onCreate() {
    super.onCreate();
    instance = this;
    android.content.SharedPreferences prefs=getSharedPreferences("evgenium",0);
    if(!prefs.getBoolean("simple-route-indices",false)) {
      migratedIndicesNow=true;
      int old=prefs.getInt("wanted-route",-1);
      prefs.edit().putInt("wanted-route",ConnectionCandidates.migrateLegacyIndex(old))
          .putBoolean("simple-route-indices",true).commit();
    }
    // Old hints were written after a single exit probe; never promote them by migration.
    android.content.SharedPreferences.Editor migration = getSharedPreferences("evgenium", 0).edit();
    for (String key : getSharedPreferences("evgenium", 0).getAll().keySet())
      if (key.startsWith("last-working-")) migration.remove(key);
    migration.apply();
    bindService(new Intent(this, VpnStateService.class), connection, BIND_AUTO_CREATE);
    NotificationManager nm = getSystemService(NotificationManager.class);
    nm.createNotificationChannel(new NotificationChannel(
        "evgenium-engine", "EvgeniumVPN · подключение", NotificationManager.IMPORTANCE_LOW));
    PendingIntent pi = PendingIntent.getActivity(
        this, 0, new Intent(this, HomeActivity.class), PendingIntent.FLAG_IMMUTABLE);
    startForeground(200,
        new Notification.Builder(this, "evgenium-engine")
            .setSmallIcon(android.R.drawable.stat_sys_upload)
            .setContentTitle("EvgeniumVPN")
            .setContentText("Управление защищённым подключением")
            .setContentIntent(pi)
            .setOngoing(true)
            .build());
  }
  @Override
  public IBinder onBind(Intent i) {
    return null;
  }
  @Override
  public int onStartCommand(Intent i, int f, int id) {
    if (i == null) {
      if (!getSharedPreferences("evgenium", 0).getBoolean("connection-wanted", false)) {
        stopSelf(); return START_NOT_STICKY;
      }
      i = new Intent().putExtra("command", "connect").putExtra("route-list-schema",2).putExtra("route",
          getSharedPreferences("evgenium", 0).getInt("wanted-route", -1));
    }
    if ((getApplicationInfo().flags & android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0) {
      if (getSharedPreferences("evgenium", 0).getBoolean("lab-wake", false)) {
        if (labWake == null) {
          labWake =
              getSystemService(android.os.PowerManager.class)
                  .newWakeLock(android.os.PowerManager.PARTIAL_WAKE_LOCK, "Evgenium:lab-transfer");
          labWake.setReferenceCounted(false);
        }
        labWake.acquire(300000);
      } else if (labWake != null && labWake.isHeld())
        labWake.release();
    }
    String cmd = i.getStringExtra("command");
    int rawRoute=i.getIntExtra("route", -1);
    final int route=migratedIndicesNow && i.getIntExtra("route-list-schema",1)<2
        ? ConnectionCandidates.migrateLegacyIndex(rawRoute) : rawRoute;
    migratedIndicesNow=false;
    if ("stop".equals(cmd)) {
      connectionGuard.cancel();
      stableRoute.reset();
      getSharedPreferences("evgenium", 0).edit().putBoolean("connection-wanted", false).commit();
      running = false;
      verified = false;
      diagnosing = false;
      cancel = true;
      recovery.stop();
      generation++;
      handler.removeCallbacksAndMessages(null);
      startService(
          new Intent(this, CharonVpnService.class).setAction(CharonVpnService.DISCONNECT_ACTION));
      current = "";
      appliedExclusions = "";
      status = "Отключено";
      VpnWidget.refreshAll(this);
      stopForeground(STOP_FOREGROUND_REMOVE);
      stopSelf();
      return START_NOT_STICKY;
    }
    if ("apply-exclusions".equals(cmd)) {
      if (!running) {
        stopForeground(STOP_FOREGROUND_REMOVE);
        stopSelf();
        return START_NOT_STICKY;
      }
      if (busy) {
        set("Новые исключения применятся после завершения текущей операции");
        return START_STICKY;
      }
      verified = false;
      busy = true;
      cancel = false;
      consecutive = 0;
      final long mineApply = ++generation;
      connectionGuard.activate(mineApply);
      stableRoute.reset();
      final int activeRoute = routeIndex(current);
      worker.execute(() -> {
        try {
          beginNetwork();
          set("Применяю исключения…");
          if (activeRoute >= 0) {
            try {
              connectRoute(activeRoute);
            } catch (Exception e) {
              if (cancel) throw e;
              checkNetwork();
              if (wantedRoute >= 0) noRoutes();
              else connectRanked(best());
            }
          } else {
            connectWanted(false);
          }
        } catch (NetworkChanged e) {
          if (!cancel && instance == this && mineApply == generation) {
            verified = false;
            connectedNetwork = null;
            scheduleRecovery("Ожидаю доступную сеть");
          }
        } catch (Exception e) {
          if (!cancel && instance == this && mineApply == generation) {
            verified = false;
            scheduleRecovery(UserMessages.connection(safe(e)));
          }
        } finally {
          busy = false;
          if (!cancel && mineApply == generation) {
            nextHealthAt = SystemClock.elapsedRealtime() + 15000;
            handler.postDelayed(() -> monitorTick(mineApply), 1000);
          }
        }
      });
      return START_STICKY;
    }
    if (busy) {
      set("Проверка уже идёт. Для отмены нажмите «Отключить».");
      return START_STICKY;
    }
    getSharedPreferences("evgenium", 0).edit().putBoolean("connection-wanted", true)
        .putInt("wanted-route", route).commit();
    running = true;
    if (!"measure".equals(cmd))
      verified = false;
    diagnosing = DiagnosticFlow.isDiagnostic(cmd);
    busy = true;
    cancel = false;
    VpnWidget.refreshAll(this);
    recovery.start();
    wantedRoute = route >= 0 && route < IDS.length ? route : -1;
    consecutive = 0;
    long mine = ++generation;
    connectionGuard.activate(mine);
    stableRoute.reset();
    worker.execute(() -> {
      final String reportRun = DiagnosticFlow.isDiagnostic(cmd) ? UUID.randomUUID().toString() : "";
      diagnosticRun = reportRun;
      try {
        beginNetwork();
        // All routes need the same credential. Fail once with the real cause before ranking.
        if (DiagnosticFlow.isDiagnostic(cmd) || "rank".equals(cmd)) Credentials.ensureFresh(this);
        if ("measure".equals(cmd)
            && (getApplicationInfo().flags & android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE)
                != 0) {
          checkNetwork();
          if (!Credentials.EE.equals(ExitProbe.get(this)))
            throw new IOException("unexpected_exit");
          JSONObject m = measure();
          checkNetwork();
          record
          ("measurement", current, m, "");
          set("Замер завершён: " + label(current));
        } else if ("rank".equals(cmd) || DiagnosticFlow.isDiagnostic(cmd))
          rank();
        else
          connectWanted();
      } catch (NetworkChanged e) {
        if (!cancel && instance == this && mine == generation) {
          verified = false;
          connectedNetwork = null;
          scheduleRecovery("Ожидаю доступную сеть");
        }
      } catch (Exception e) {
        if (!cancel && instance == this && mine == generation) {
          verified = false;
          scheduleRecovery(UserMessages.connection(safe(e)));
        }
        record
        ("failed", current, new JSONObject(), safe(e));
      } finally {
        if (DiagnosticFlow.isDiagnostic(cmd) && !cancel && instance == this && mine == generation) {
          diagnosing = false;
          try {
            DiagnosticFlow.finish(cmd,
                ()
                    -> DiagnosticReports.prepare(this,
                        cancel         ? "cancelled"
                            : verified ? "completed"
                                       : "incomplete", reportRun),
                () -> !cancel && mine == generation, () -> DiagnosticReports.send(this));
          } catch (Exception reportError) {
            DiagnosticReports.progress = "Не удалось сохранить отчёт. Повторите проверку.";
          }
        }
        diagnosticRun = "";
        busy = false;
        if (!cancel && mine == generation) {
          nextHealthAt = SystemClock.elapsedRealtime() + 10000;
          handler.postDelayed(() -> monitorTick(mine), 1000);
        }
      }
    });
    return START_STICKY;
  }
  private void monitorTick(long mine) {
    if (cancel || instance != this || mine != generation)
      return;
    long now = SystemClock.elapsedRealtime();
    connectionGuard.run(mine, () -> stableRoute.observe(stabilitySession(mine), now));
    if (recovery.pending()) {
      Network available = NetworkAccess.select(this);
      if (!Objects.equals(retryNetwork, available)) {
        retryNetwork = available;
        recovery.networkChanged(now);
      }
      if (!busy && recovery.ready(now)) monitor(mine);
      else handler.postDelayed(() -> monitorTick(mine), 1000);
      return;
    }
    if (!busy
        && (now >= nextHealthAt || !Objects.equals(connectedNetwork, NetworkAccess.select(this))
            || TunnelCarrier.delayedHeartbeat() || TunnelCarrier.offlineMillis() >= 3000)) {
      monitor(mine);
    } else
      handler.postDelayed(() -> monitorTick(mine), 1000);
  }
  private void monitor(long mine) {
    if (cancel || instance != this || mine != generation)
      return;
    if (busy) {
      handler.postDelayed(() -> monitorTick(mine), 1000);
      return;
    }
    busy = true;
    worker.execute(() -> {
      try {
        beginNetwork();
        if (recovery.pending() || !operationNetwork.equals(connectedNetwork)) {
          consecutive = 0;
          boolean changed = !operationNetwork.equals(attemptedNetwork);
          record
          (changed ? "network_changed" : "recovery_retry", current, new JSONObject(), "");
          connectWanted(changed);
          return;
        }
        if (TunnelCarrier.offlineMillis() >= 3000)
          throw new IOException("carrier_unavailable");
        final StableRoutePolicy.Session healthSession = stabilitySession(mine);
        if (vpn != null && vpn.getState() == VpnStateService.State.CONNECTED
            && Credentials.EE.equals(ExitProbe.get(this))) {
          checkNetwork();
          Credentials.ensureFresh(this);
          if (SystemClock.elapsedRealtime() >= nextTransferAt) {
            JSONObject health = TransferProbe.health(this);
            checkNetwork();
            record("flow_health", current, health == null ? new JSONObject() : health, health == null ? "http_service_unavailable" : "");
            nextTransferAt = SystemClock.elapsedRealtime() + 120000;
          }
          consecutive = 0;
          record
          ("health_ok", current, new JSONObject(), "");
          if (!connectionGuard.run(mine, () -> {
            if (cancel || instance != this) return;
            verified = true;

            set("Подключено: " + label(current));
          })) throw new InterruptedException();
          return;
        }
        throw new IOException("health_failed");
      } catch (Exception e) {
        if (cancel || instance != this || mine != generation) return;
        if (!sameNetwork()) {
          verified = false;
          connectedNetwork = null;
          consecutive = 0;
          scheduleRecovery("Ожидаю доступную сеть");
          return;
        }
        forgetStable(current);
        verified = false;
        record
        ("health_failed", current, new JSONObject(), safe(e));
        if (++consecutive >= 2 || TunnelCarrier.offlineMillis() >= 3000 || TunnelCarrier.delayedHeartbeat()) {
          consecutive = 0;
          try {
            if (wantedRoute >= 0) {
              noRoutes();
              return;
            }
            int next = next(current);
            record
            ("failover", current, new JSONObject(), safe(e));
            if (next >= 0)
              connectRanked(next, routeIndex(current));
            else
              noRoutes();
          } catch (Exception fail) {
            scheduleRecovery("Восстанавливаю подключение");
          }
        }
      } finally {
        busy = false;
        if (!cancel && mine == generation) {
          nextHealthAt = SystemClock.elapsedRealtime() + (consecutive > 0 ? 350 : 10000);
          handler.postDelayed(() -> monitorTick(mine), consecutive > 0 ? 350 : 1000);
        }
      }
    });
  }
  private void set(String s) {
    connectionGuard.run(generation, () -> {
      if (cancel || instance != this) return;
      status = s;
      Log.i("Evgenium", s);
      VpnWidget.refreshAll(this);
    });
  }
  private static String label(String id) {
    for (int i = 0; i < IDS.length; i++)
      if (IDS[i].equals(id))
        return LABELS[i];
    return id;
  }
  private void connectRoute(int route) throws Exception {
    connectRoute(route, false, -1);
  }
  private static final class RestoredIngress extends IOException {}
  private void connectRoute(int route, boolean quick, int standby) throws Exception {
    final long mine = generation;
    if (cancel || instance != this)
      throw new InterruptedException();
    verified = false;
    stableRoute.reset();
    checkNetwork();
    if (route < 0 || route >= IDS.length)
      throw new IOException("no_available_route");
    Credentials.ensureFresh(this);
    JSONObject credentials = Credentials.profile(this);
    Credentials.certificate(this).checkValidity();
    VpnProfileSource src = new VpnProfileSource(this);
    src.open();
    UUID uuid =
        UUID.nameUUIDFromBytes(("evgenium-android-" + IDS[route]).getBytes(StandardCharsets.UTF_8));
    final String appliedFingerprint;
    try {
      VpnProfile p = src.getVpnProfile(uuid.toString());
      boolean exists = p != null;
      if (!exists) {
        p = new VpnProfile();
        p.setUUID(uuid);
      }
      p.setName(LABELS[route]);
      p.setVpnType(VpnType.IKEV2_EAP_TLS);
      p.setGateway(route == 0 ? Credentials.RU : "127.0.0.1");
      p.setPort(route == 0 ? 24550 : 24573);
      p.setRemoteId(route == 0 ? Credentials.RU : Credentials.EE);
      p.setLocalId(credentials.getString("identity"));
      p.setUserCertificateAlias(Credentials.ALIAS);
      p.setCertificateAlias(Credentials.ALIAS);
      p.setMTU(1280);
      p.setNATKeepAlive(20);
      p.setIkeProposal("aes256gcm16-prfsha384-ecp384");
      p.setEspProposal("chacha20poly1305");
      p.setSplitTunneling(VpnProfile.SPLIT_TUNNELING_BLOCK_IPV6);
      ExclusionPolicy.State exclusions = ExclusionPolicy.load(this);
      List<String> lanSubnets = NetworkAccess.localSubnets(this, operationNetwork);
      p.setExcludedSubnets(exclusions.effectiveExcludedSubnets(lanSubnets));
      SortedSet<String> excludedApps = exclusions.effectiveExcludedApps(getPackageName());
      if (excludedApps.isEmpty()) {
        p.setSelectedAppsHandling(VpnProfile.SelectedAppsHandling.SELECTED_APPS_DISABLE);
        p.setSelectedApps((String) null);
      } else {
        p.setSelectedAppsHandling(VpnProfile.SelectedAppsHandling.SELECTED_APPS_EXCLUDE);
        p.setSelectedApps(excludedApps);
      }
      appliedFingerprint = exclusions.fingerprint();
      p.setDnsServers("1.1.1.1 9.9.9.9");
      if (exists)
        src.updateVpnProfile(p);
      else
        src.insertProfile(p);
    } finally {
      src.close();
    }
    long start = SystemClock.elapsedRealtime();
    VpnStateService previousState = vpn;
    long previousConnection = previousState == null ? -1 : previousState.getConnectionID();
    // Stop can arrive while credentials/profile storage is blocked. Checking a
    // flag before that work is insufficient: serialize the actual start with it.
    if (!connectionGuard.run(mine, () -> {
      if (cancel || instance != this) return;
      current = IDS[route];
      appliedExclusions = appliedFingerprint;
      getSharedPreferences("evgenium", 0).edit().putString("route", current).apply();
      set("Подключаю: " + LABELS[route]);
      startService(new Intent(this, CharonVpnService.class)
          .putExtra(VpnProfileDataSource.KEY_UUID, uuid.toString()));
    })) throw new InterruptedException();
    record("start", current, new JSONObject(), "");
    long budget = RouteDiscovery.handshakeMillis(quick, false);
    final Network network = operationNetwork;
    try (RouteDiscovery.Watch watch = new RouteDiscovery.Watch(standby, id ->
        !cancel && generation == mine && instance == this && TunnelCarrier.available(this,network,id,true))) {
      while (SystemClock.elapsedRealtime() - start < budget) {
        if (cancel || instance != this || mine != generation)
          throw new InterruptedException();
        Thread.sleep(250);
        checkNetwork();
        VpnStateService v = vpn;
        if (v == null || v.getProfile() == null || !uuid.equals(v.getProfile().getUUID()))
          continue;
        // Restarting the same profile must not consume its old CONNECTED/error
        // state before Charon has processed this new connection request.
        if (v == previousState && v.getConnectionID() <= previousConnection) continue;
        if (v.getState() == VpnStateService.State.CONNECTED) {
          String ip = ExitProbe.get(this);
          if (!Credentials.EE.equals(ip))
            throw new IOException("unexpected_exit");
          checkNetwork();
          if (!connectionGuard.run(mine, () -> {
            if (cancel || instance != this) return;
            connectedNetwork = operationNetwork;
            lastVerifiedRoute = route;
            recovery.connected();
            nextTransferAt = 0;
            stableRoute.observe(stabilitySession(mine), SystemClock.elapsedRealtime());
            verified = true;
            set("Подключено: " + LABELS[route]);
          })) throw new InterruptedException();
          record
          ("connected", current,
              new JSONObject()
                  .put("connect_ms", SystemClock.elapsedRealtime() - start)
                  .put("exit", ip),
              "");
          return;
        }
        if (v.getErrorState() != VpnStateService.ErrorState.NO_ERROR)
          throw new IOException("ike_" + v.getErrorState().name());
        String carrier = TunnelCarrier.stabilityToken();
        if (route != 0 && carrier != null && !carrier.isEmpty()) {
          budget = RouteDiscovery.handshakeMillis(quick, true);
        } else if (watch.restored(SystemClock.elapsedRealtime() - start)) {
          throw new RestoredIngress();
        }
      }
    }
    throw new IOException("ike_timeout");
  }
  private void scheduleRecovery(String reason) {
    if (cancel || instance != this) return;
    verified = false;
    stableRoute.reset();
    retryNetwork = NetworkAccess.select(this);
    long delay = recovery.failed(SystemClock.elapsedRealtime());
    if (delay >= 0 && retryNetwork != null && !Objects.equals(retryNetwork, operationNetwork)) {
      recovery.networkChanged(SystemClock.elapsedRealtime());
      set("Сеть сменилась. Подключаюсь заново.");
      return;
    }
    if (delay >= 0) set(reason.replaceAll("[.\\s]+$", "") + ". Повторю автоматически через " + (delay / 1000) + " с.");
  }
  private void noRoutes() {
    connectionGuard.run(generation, () -> {
      if (cancel || instance != this) return;
      TunnelCarrier.stopCurrent();
      startService(
          new Intent(this, CharonVpnService.class).setAction(CharonVpnService.DISCONNECT_ACTION));
      scheduleRecovery(wantedRoute >= 0 ? "Выбранный маршрут пока недоступен" : "Ищу рабочий маршрут");
    });
  }
  private StableRoutePolicy.Session stabilitySession(long mine) {
    VpnStateService v = vpn;
    VpnProfile activeProfile = v == null ? null : v.getProfile();
    if (cancel || diagnosing || instance != this || mine != generation || recovery.pending()
        || v == null || v.getState() != VpnStateService.State.CONNECTED || activeProfile == null
        || connectedNetwork == null || !Objects.equals(connectedNetwork, NetworkAccess.select(this))) return null;
    int route = routeIndex(current);
    if (route < 0) return null;
    UUID expected = UUID.nameUUIDFromBytes(("evgenium-android-" + current).getBytes(StandardCharsets.UTF_8));
    UUID profile = activeProfile.getUUID();
    if (!expected.equals(profile)) return null;
    String carrier = TunnelCarrier.stabilityToken();
    if (carrier == null || (route >= 1 && carrier.isEmpty())) return null;
    return new StableRoutePolicy.Session(mine, v.getConnectionID(), route,
        profile.toString(), connectedNetwork, carrier);
  }
  private static int routeIndex(String id) {
    for (int i=0; i<IDS.length; i++) if (IDS[i].equals(id)) return i;
    return -1;
  }
  private void forgetStable(String id) {
    stableRoute.reset();
    connectionGuard.run(generation, () -> {
      if (cancel || instance != this) return;
      int saved = getSharedPreferences("evgenium", 0).getInt("last-stable-" + operationKind, -1);
      if (saved >= 0 && saved < IDS.length && IDS[saved].equals(id))
        getSharedPreferences("evgenium", 0).edit().remove("last-stable-" + operationKind).apply();
    });
  }
  private void connectWanted() throws Exception { connectWanted(false); }
  private void connectWanted(boolean handover) throws Exception {
    Credentials.ensureFresh(this);
    attemptedNetwork = operationNetwork;
    if (wantedRoute >= 0) {
      try { connectRoute(wantedRoute); }
      catch (Exception error) {
        if (cancel) throw error;
        checkNetwork();
        forgetStable(IDS[wantedRoute]);
        record("candidate_failed", IDS[wantedRoute], new JSONObject(), safe(error));
        noRoutes();
      }
      return;
    }
    connectRanked(best(), -1, handover);
  }
  private void connectRanked(int route) throws Exception { connectRanked(route, -1); }
  private int[] discover(int[] routes) throws Exception {
    final Network network = operationNetwork;
    checkNetwork();
    final long mine = generation;
    int[] result = RouteDiscovery.prioritize(routes, route ->
        !cancel && generation == mine && instance == this && TunnelCarrier.available(this,network,route,false));
    checkNetwork();
    return result;
  }
  private void connectRanked(int first, int exclude) throws Exception {
    connectRanked(first, exclude, false);
  }
  private void connectRanked(int first, int exclude, boolean handover) throws Exception {
    int[] order = ConnectionCandidates.attemptOrder(candidates(), first, exclude);
    if (handover) {
      // Only a live network change can reuse the previous ingress first.
      // A user-initiated connection always starts at the saved leader.
      order = RouteDiscovery.handover(order, lastVerifiedRoute, id ->
          !cancel && instance == this && TunnelCarrier.available(this,operationNetwork,id,false));
      checkNetwork();
    }
    boolean quick = order.length > 1 && !recovery.slowPass();
    // On a fresh start the saved leader always goes first. A failed
    // connection triggers only one parallel preflight of the remaining list.
    if (exclude >= 0) order = discover(order);
    int standby = (exclude >= 0 || recovery.pending()) ? lastVerifiedRoute : -1;
    int retried = -1;
    for (int i = 0; i < order.length; i++) {
      if (cancel) throw new InterruptedException();
      int route = order[i];
      if (route == retried) continue;
      try {
        connectRoute(route, quick, route == standby ? -1 : standby);
        return;
      } catch (RestoredIngress restored) {
        checkNetwork();
        if (cancel) throw new InterruptedException();
        retried = standby;
        standby = -1;
        record("failover", IDS[retried], new JSONObject(), "ingress_restored");
        try {
          connectRoute(retried, true, -1);
          return;
        } catch (Exception failed) {
          if (cancel || failed instanceof InterruptedException) throw failed;
          checkNetwork();
          record("candidate_failed", IDS[retried], new JSONObject(), safe(failed));
          // A TLS handshake is only a hint. Resume the interrupted candidate
          // once, with the watch disarmed, if VPN authentication failed.
          i--;
        }
      } catch (Exception e) {
        if (cancel || e instanceof InterruptedException)
          throw e;
        checkNetwork();
        record
        ("candidate_failed", IDS[route], new JSONObject(), safe(e));
        if (exclude < 0 && i == 0 && order.length > 2) {
          int[] backups = discover(Arrays.copyOfRange(order, 1, order.length));
          System.arraycopy(backups, 0, order, 1, backups.length);
        }
      }
    }
    if (!cancel)
      noRoutes();
  }
  private void rank() throws Exception {
    JSONObject ranking =
        new JSONObject().put("schema",2).put("created", System.currentTimeMillis()).put("network", operationKind)
            .put("run_id", diagnosticRun);
    JSONArray results = new JSONArray();
    for (int i = 0; i < IDS.length && !cancel; i++) {
      JSONObject r = new JSONObject().put("id", IDS[i]);
      long start = SystemClock.elapsedRealtime();
      try {
        connectRoute(i);
        if (diagnosing) {
          set("Пакетная диагностика: " + LABELS[i]);
          try {
            PacketDiagnostics.run(this, () -> {
              if (cancel)
                throw new InterruptedException();
              checkNetwork();
            }, (phase, values, error) -> record(phase, current, values, error));
          } catch (Exception diagnosticError) {
            if (cancel)
              throw diagnosticError;
            checkNetwork();
            record
            ("packet", current, new JSONObject(), safe(diagnosticError));
          }
        }
        if (diagnosing) TransferProbe.diagnose(this, () -> {
          if (cancel) throw new InterruptedException();
          checkNetwork();
        }, (phase, values, error) -> record(phase, current, values, error));
        set("Измеряю: " + LABELS[i]);
        JSONObject m;
        try {
          m = measure();
        } catch (Exception benchmark) {
          checkNetwork();
          if (!Credentials.EE.equals(ExitProbe.get(this)))
            throw benchmark;
          r.put("score", 0.001).put("warning", "speed_test_unavailable:" + safe(benchmark));
          m = null;
        }
        if (m != null) {
          JSONObject load = m.optJSONObject("load");
          boolean degraded = load != null && RouteQuality.degraded(false,
              load.optInt("tcp_attempts"), load.optInt("tcp_failed"));
          r.put("metrics", m).put("score", RouteQuality.score(m.getDouble("down"),
              m.getDouble("up"), m.getDouble("latency"), degraded));
          if (degraded) r.put("warning", "network_degraded_under_load");
        }
      } catch (Exception e) {
        if (cancel)
          throw e;
        checkNetwork();
        r.put("score", 0).put("error", safe(e));
      }
      checkNetwork();
      r.put("elapsed_ms", SystemClock.elapsedRealtime() - start);
      results.put(r);
      record
      ("rank", IDS[i], r, r.optString("error", r.optString("warning", "")));
    }
    if (!cancel) {
      checkNetwork();
      java.util.List<JSONObject> ordered=new java.util.ArrayList<>();
      for(int i=0;i<results.length();i++) ordered.add(results.getJSONObject(i));
      ordered.sort((a,b)->Double.compare(b.optDouble("score",0),a.optDouble("score",0)));
      JSONArray sorted=new JSONArray();for(JSONObject item:ordered) sorted.put(item);
      ranking.put("paths", sorted);
      saveRanking(ranking);
      // Explicit measurement should select its new winner, not the old hint;
      // individual measurement connections never update last-stable.
      getSharedPreferences("evgenium", 0).edit().remove("last-stable-" + operationKind).apply();
      if (wantedRoute >= 0) connectWanted();
      else connectRanked(best());
    }
  }
  private JSONObject measure() throws Exception {
    Future<JSONObject> task = requests.submit(this::measureBlocking);
    long deadline = SystemClock.elapsedRealtime() + 70000;
    try {
      while (SystemClock.elapsedRealtime() < deadline) {
        if (cancel)
          throw new InterruptedException();
        checkNetwork();
        try {
          return task.get(500, TimeUnit.MILLISECONDS);
        } catch (TimeoutException pending) { /* Check network/cancellation again. */
        }
      }
      throw new IOException("measurement_deadline");
    } finally {
      task.cancel(true);
    }
  }
  private JSONObject measureBlocking() throws Exception {
    final String measuredRoute = current;
    final String measuredRun = diagnosticRun;
    final boolean detailed = diagnosing;
    final long measurementStart = SystemClock.elapsedRealtime();
    JSONObject timing = new JSONObject();
    LoadProbe load = null;
    JSONObject measured = null;
    int stage = 1;
    String transferError = "";
    try {
      final int size = 4 * 1024 * 1024;
      boolean privateLab =
          (getApplicationInfo().flags & android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0
          && getSharedPreferences("evgenium", 0).getBoolean("lab-private-speed", false);
      String origin = privateLab ? "https://10.77.0.1:24583" : "https://speed.cloudflare.com";
      long t = SystemClock.elapsedRealtime();
      String discord = "ok";
      try {
        textGet("https://discord.com/api/v10/gateway", 4096);
      } catch (Exception e) {
        discord = safe(e); // An individual service outage is not a broken VPN route.
      }
      timing.put("discord_ms", SystemClock.elapsedRealtime() - t);
      stage = 2;
      if (Thread.currentThread().isInterrupted())
        throw new InterruptedException();
      long latency;
      try (Socket probe = new Socket()) {
        t = SystemClock.elapsedRealtime();
        probe.connect(new InetSocketAddress("1.1.1.1", 443), 5000);
        latency = SystemClock.elapsedRealtime() - t;
      }
      stage = 3;
      t = SystemClock.elapsedRealtime();
      HttpsURLConnection down =
          (HttpsURLConnection) new URL(origin + "/__down?bytes=" + size).openConnection();
      if (privateLab)
        down.setSSLSocketFactory(Credentials.tls(this, true).getSocketFactory());
      down.setConnectTimeout(5000);
      down.setReadTimeout(10000);
      down.setInstanceFollowRedirects(false);
      int count;
      long downMaxReadMs = 0, upMaxWriteMs = 0;
      ScheduledFuture<?> downDeadline =
          httpDeadlines.schedule(down::disconnect, 25, TimeUnit.SECONDS);
      try {
        if (down.getResponseCode() != 200)
          throw new IOException("download_http");
        if (Thread.currentThread().isInterrupted())
          throw new InterruptedException();
        timing.put("down_setup_ms", SystemClock.elapsedRealtime() - t);
        stage = 4;
        load = new LoadProbe(32);
        // Measure body transfer separately from TLS/DNS setup.
        t = SystemClock.elapsedRealtime();
        try (InputStream in = down.getInputStream()) {
          count = 0;
          byte[] buffer = new byte[32768];
          int n;
          while (true) {
            long readStart = SystemClock.elapsedRealtime();
            n = in.read(buffer);
            downMaxReadMs = Math.max(downMaxReadMs, SystemClock.elapsedRealtime() - readStart);
            if (n == -1)
              break;
            if (Thread.currentThread().isInterrupted())
              throw new InterruptedException();
            count += n;
            if (count > size)
              throw new IOException("download_size");
          }
        }
      } finally {
        downDeadline.cancel(false);
        down.disconnect();
      }
      if (count != size)
        throw new IOException("download_size");
      timing.put("down_body_ms", SystemClock.elapsedRealtime() - t);
      double d = size * 8.0 / Math.max(1, SystemClock.elapsedRealtime() - t) / 1000;
      if (Thread.currentThread().isInterrupted())
        throw new InterruptedException();
      byte[] data = new byte[size];
      new java.security.SecureRandom().nextBytes(data);
      stage = 5;
      HttpsURLConnection up = (HttpsURLConnection) new URL(origin + "/__up").openConnection();
      if (privateLab)
        up.setSSLSocketFactory(Credentials.tls(this, true).getSocketFactory());
      up.setConnectTimeout(5000);
      // A locally buffered upload can still be crossing a slow carrier. The
      // existing 25-second total deadline bounds write + response together.
      up.setReadTimeout(25000);
      up.setRequestMethod("POST");
      up.setDoOutput(true);
      up.setFixedLengthStreamingMode(size);
      up.setInstanceFollowRedirects(false);
      t = SystemClock.elapsedRealtime();
      ScheduledFuture<?> upDeadline = httpDeadlines.schedule(up::disconnect, 25, TimeUnit.SECONDS);
      try {
        try (OutputStream out = up.getOutputStream()) {
          timing.put("up_setup_ms", SystemClock.elapsedRealtime() - t);
          stage = 6;
          if (Thread.currentThread().isInterrupted())
            throw new InterruptedException();
          t = SystemClock.elapsedRealtime();
          for (int offset = 0; offset < data.length; offset += 32768) {
            if (Thread.currentThread().isInterrupted())
              throw new InterruptedException();
            long writeStart = SystemClock.elapsedRealtime();
            out.write(data, offset, Math.min(32768, data.length - offset));
            upMaxWriteMs = Math.max(upMaxWriteMs, SystemClock.elapsedRealtime() - writeStart);
          }
        }
        timing.put("up_write_ms", SystemClock.elapsedRealtime() - t);
        stage = 7;
        if (up.getResponseCode() != 200)
          throw new IOException("upload_http");
        try (InputStream in = up.getInputStream()) {
          Credentials.read(in, 65536);
        }
      } finally {
        upDeadline.cancel(false);
        up.disconnect();
      }
      timing.put("up_body_ack_ms", SystemClock.elapsedRealtime() - t);
      stage = 8;
      double u = size * 8.0 / Math.max(1, SystemClock.elapsedRealtime() - t) / 1000;
      measured = new JSONObject()
          .put("screen_on", getSystemService(android.os.PowerManager.class).isInteractive())
          .put("cpu_lock", labWake != null && labWake.isHeld())
          .put("endpoint", privateLab ? "private-estonia" : "cloudflare")
          .put("down_max_read_ms", downMaxReadMs)
          .put("up_max_write_ms", upMaxWriteMs)
          .put("down", d)
          .put("up", u)
          .put("latency", latency)
          .put("bytes_per_direction", size)
          .put("method", "body-4mib-v2")
          .put("discord", discord);
      return measured;
    } catch (Exception e) {
      transferError = safe(e);
      throw e;
    } finally {
      if (load != null) {
        load.close();
        if (measured != null) measured.put("load", load.metrics());
      }
      if (detailed && measuredRun.equals(diagnosticRun)) {
        if (load != null) {
          record
          ("load", measuredRoute, load.metrics(), "", measuredRun);
        }
        timing.put("stage", stage)
            .put("elapsed_ms", SystemClock.elapsedRealtime() - measurementStart);
        record
        ("transfer", measuredRoute, timing, transferError, measuredRun);
      }
    }
  }

  private static final class NetworkChanged extends IOException {}
  private void beginNetwork() throws NetworkChanged {
    operationNetwork = NetworkAccess.select(this);
    operationKind = NetworkAccess.kind(this, operationNetwork);
    checkNetwork();
  }
  private boolean sameNetwork() {
    return operationNetwork != null && operationNetwork.equals(NetworkAccess.select(this));
  }
  private void checkNetwork() throws NetworkChanged {
    if (!sameNetwork())
      throw new NetworkChanged();
  }
  private String networkKind() {
    return NetworkAccess.kind(this, NetworkAccess.select(this));
  }
  private JSONObject ranking() throws Exception {
    android.util.AtomicFile file =
        new android.util.AtomicFile(new File(getFilesDir(), "ranking-" + operationKind + ".json"));
    try (InputStream in = file.openRead()) {
      return new JSONObject(new String(Credentials.read(in, 65536), StandardCharsets.UTF_8));
    }
  }
  private void saveRanking(JSONObject r) throws Exception {
    checkNetwork();
    android.util.AtomicFile file = new android.util.AtomicFile(
        new File(getFilesDir(), "ranking-" + r.getString("network") + ".json"));
    FileOutputStream out = file.startWrite();
    try {
      out.write(r.toString(2).getBytes(StandardCharsets.UTF_8));
      file.finishWrite(out);
    } catch (Exception e) {
      file.failWrite(out);
      throw e;
    }
  }
  private boolean hasRanking() {
    try {
      JSONObject stored=ranking();
      if(stored.optInt("schema")!=2 || stored.optBoolean("provisional")) return false;
      JSONArray paths = stored.getJSONArray("paths");
      java.util.Set<String> found = new java.util.HashSet<>();
      for (int i = 0; i < paths.length(); i++) found.add(paths.getJSONObject(i).getString("id"));
      return paths.length() == IDS.length
          && found.equals(new java.util.HashSet<>(java.util.Arrays.asList(IDS)));
    } catch (Exception e) {
      return false;
    }
  }
  private int[] candidates() throws Exception {
    if (!hasRanking()) {
      return new int[] {0, 3, 1, 2};
    }
    JSONArray paths=ranking().getJSONArray("paths");
    double[] scores=new double[IDS.length];
    for(int i=0;i<paths.length();i++) {
      JSONObject p=paths.getJSONObject(i);
      int j=routeIndex(p.optString("id"));
      if(j>=0) scores[j]=p.optDouble("score",0);
    }
    return ConnectionCandidates.order(scores);
  }
  private int best() {
    try { return ConnectionCandidates.initial(candidates(),-1); }
    catch(Exception error) { return 0; }
  }
  private int next(String id) throws Exception {
    return ConnectionCandidates.after(candidates(),routeIndex(id));
  }
  private static final ScheduledExecutorService httpDeadlines =
      Executors.newScheduledThreadPool(2, r -> {
        Thread t = new Thread(r, "evgenium-http-deadline");
        t.setDaemon(true);
        return t;
      });
  private static final ThreadPoolExecutor requests =
      new ThreadPoolExecutor(2, 2, 30, TimeUnit.SECONDS, new ArrayBlockingQueue<>(2), r -> {
        Thread t = new Thread(r, "evgenium-http");
        t.setDaemon(true);
        return t;
      });
  public static String textGet(String url, int max) throws Exception {
    Future<String> task;
    try {
      task = requests.submit(() -> textGetBlocking(url, max));
    } catch (RejectedExecutionException e) {
      throw new IOException("probe_busy", e);
    }
    try {
      return task.get(12, TimeUnit.SECONDS);
    } catch (TimeoutException e) {
      task.cancel(true);
      throw new IOException("probe_deadline", e);
    } catch (ExecutionException e) {
      Throwable cause = e.getCause();
      if (cause instanceof Exception)
        throw (Exception) cause;
      throw new IOException("probe_failed", cause);
    } catch (InterruptedException e) {
      task.cancel(true);
      Thread.currentThread().interrupt();
      throw e;
    }
  }
  private static String textGetBlocking(String url, int max) throws Exception {
    HttpsURLConnection c = (HttpsURLConnection) new URL(url).openConnection();
    c.setConnectTimeout(5000);
    c.setReadTimeout(7000);
    c.setInstanceFollowRedirects(false);
    try {
      if (c.getResponseCode() != 200)
        throw new IOException("http_" + c.getResponseCode());
      try (InputStream in = c.getInputStream()) {
        return new String(Credentials.read(in, max), StandardCharsets.UTF_8);
      }
    } finally {
      c.disconnect();
    }
  }
  private void record(String phase, String route, JSONObject values, String error) {
    record(phase, route, values, error, diagnosticRun);
  }
  private synchronized void record(String phase, String route, JSONObject values, String error, String runId) {
    try {
      JSONObject r =
          new JSONObject()
              .put("time", System.currentTimeMillis())
              .put("phase", phase)
              .put("run_id", runId)
              .put("route", route)
              .put("network", networkKind())
              .put("screen_on", getSystemService(android.os.PowerManager.class).isInteractive())
              .put(
                  "device_idle", getSystemService(android.os.PowerManager.class).isDeviceIdleMode())
              .put("values", values)
              .put("carrier", phase.equals("start") ? new JSONObject() : TunnelCarrier.activeMetrics())
              .put("error", error);
      File file = new File(getFilesDir(), "diagnostics.jsonl");
      if (file.length() > 1024 * 1024)
        file.renameTo(new File(getFilesDir(), "diagnostics.previous.jsonl"));
      try (FileOutputStream out = new FileOutputStream(file, true)) {
        out.write((r.toString() + "\n").getBytes(StandardCharsets.UTF_8));
      }
    } catch (Exception ignored) {
    }
  }
  private static String safe(Exception e) {
    return e.getClass().getSimpleName() + ":"
        + (e.getMessage() == null ? "unknown"
                                  : e.getMessage().replaceAll("EVN1-[A-Za-z0-9_-]+", "[redacted]"));
  }
  @Override
  public void onDestroy() {
    connectionGuard.cancel();
    stableRoute.reset();
    if (instance == this) {
      instance = null;
      running = false;
      verified = false;
      diagnosing = false;
      current = "";
      appliedExclusions = "";
      status = "Отключено";
      VpnWidget.refreshAll(this);
    }
    cancel = true;
    recovery.stop();
    handler.removeCallbacksAndMessages(null);
    worker.shutdownNow();
    try {
      if (vpn != null) vpn.unregisterListener(nativeStateListener);
      unbindService(connection);
    } catch (Exception ignored) {
    }
    if (labWake != null && labWake.isHeld())
      labWake.release();
    super.onDestroy();
  }
}
