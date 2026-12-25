/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import java.util.*;
import java.util.concurrent.*;

/** Availability hints for one recovery pass. Never owns an IKE session. */
final class RouteDiscovery {
  interface Check { boolean reachable(int route) throws Exception; }
  private static final ExecutorService pool = Executors.newFixedThreadPool(3, r -> {
    Thread t = new Thread(r, "evgenium-ingress");
    t.setDaemon(true);
    return t;
  });

  static int[] prioritize(int[] order, Check check) throws InterruptedException {
    if (order.length < 2) return order.clone();
    List<Callable<Integer>> calls = new ArrayList<>();
    for (int id : order) {
      if (id != 0) calls.add(() -> check.reachable(id) ? id : -1);
    }
    Set<Integer> ready = new HashSet<>();
    for (Future<Integer> pending : pool.invokeAll(calls, 1200, TimeUnit.MILLISECONDS)) {
      try {
        int id = pending.get();
        if (id > 0) ready.add(id);
      } catch (ExecutionException | CancellationException ignored) {
        // A missing hint cannot disable a route.
      }
    }
    if (ready.isEmpty()) return order.clone();
    ready.add(0); // Native UDP has no TCP handshake to probe.
    int[] result = new int[order.length];
    int n = 0;
    for (int id : order) if (ready.contains(id)) result[n++] = id;
    for (int id : order) if (!ready.contains(id)) result[n++] = id;
    return result;
  }

  static long handshakeMillis(boolean quick, boolean hasAuthenticatedCarrier) {
    if (!quick) return 45000L;
    return hasAuthenticatedCarrier ? 14000L : 7000L;
  }

  static int[] handover(int[] saved, int previous, Check check) throws InterruptedException {
    int[] order = saved.clone();
    if (previous <= 0 || order.length == 0 || order[0] == previous) return order;
    for (int i=1; i<order.length; i++) {
      if (order[i] != previous) continue;
      try {
        if (check.reachable(previous)) {
          System.arraycopy(order, 0, order, 1, i);
          order[0] = previous;
        }
      } catch (InterruptedException stopped) {
        throw stopped;
      } catch (Exception unavailable) {
        // Keep the new network's measured leader.
      }
      break;
    }
    return order;
  }

  /** While an alternative is silent, watch the last good TLS ingress.
   * Stop checks as soon as the real handshake is making progress. */
  static final class Watch implements AutoCloseable {
    private final int previous;
    private final Check check;
    private long next = 1800;
    private Future<Boolean> task;
    Watch(int previous, Check check) { this.previous = previous; this.check = check; }
    boolean restored(long elapsed) throws InterruptedException {
      if (previous <= 0) return false;
      if (task != null && task.isDone() && elapsed >= 3000) {
        try {
          if (task.get()) return true;
        } catch (ExecutionException | CancellationException ignored) {
        }
        task = null;
      }
      if (task == null && elapsed >= next) {
        next = elapsed + 3000;
        task = pool.submit(() -> check.reachable(previous));
      }
      return false;
    }
    public void close() { if (task != null) task.cancel(true); }
  }
}
