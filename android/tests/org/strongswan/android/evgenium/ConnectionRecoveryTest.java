/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;
import org.junit.Test;
import static org.junit.Assert.*;
public class ConnectionRecoveryTest {
  @Test public void legacyManualSelectionKeepsItsTunnelIdentity() {
    assertEquals(-1,ConnectionCandidates.migrateLegacyIndex(1));
    assertEquals(1,ConnectionCandidates.migrateLegacyIndex(2));
    assertEquals(2,ConnectionCandidates.migrateLegacyIndex(3));
    assertEquals(3,ConnectionCandidates.migrateLegacyIndex(4));
    assertEquals(0,ConnectionCandidates.migrateLegacyIndex(0));
    assertEquals(-1,ConnectionCandidates.migrateLegacyIndex(-1));
  }
  @Test public void measuredLeaderAlwaysStartsEachNewConnection() {
    int[] order=ConnectionCandidates.order(new double[]{1,100,90,80});
    assertEquals(1,ConnectionCandidates.initial(order,3));
    assertEquals(1,ConnectionCandidates.initial(order,0));
  }
  @Test public void zeroAndInvalidMeasurementsRemainRetryableFallbacks() {
    assertArrayEquals(new int[]{2,0,1,3},ConnectionCandidates.order(new double[]{Double.NaN,0,10,-1}));
  }
  @Test public void failoverWalksSavedOrderAndWrapsWithoutPenalties() {
    int[] order=ConnectionCandidates.order(new double[]{10,20,30,40});
    int route=3;
    for(int cycle=0;cycle<10;cycle++) {
      assertEquals(2,route=ConnectionCandidates.after(order,route));
      assertEquals(1,route=ConnectionCandidates.after(order,route));
      assertEquals(0,route=ConnectionCandidates.after(order,route));
      assertEquals(3,route=ConnectionCandidates.after(order,route));
    }
    assertArrayEquals(new int[]{2,1,0,3},ConnectionCandidates.attemptOrder(order,2,-1));
    assertArrayEquals(new int[]{2,1,0},ConnectionCandidates.attemptOrder(order,2,3));
    assertEquals(-1,ConnectionCandidates.initial(new int[0],-1));
  }
  @Test public void outageRetriesHaveABoundedBackoff() {
    RecoveryPolicy p = new RecoveryPolicy(); p.start();
    long now=1000;
    for(long delay : new long[]{2000,4000,8000,16000,30000,30000}) {
      assertEquals(delay, p.failed(now));
      assertFalse(p.ready(now + delay - 1));
      assertTrue(p.ready(now + delay));
      now += delay;
    }
  }
  @Test public void newNetworkWakesPendingRetryWithoutCreatingOneWhileConnected() {
    RecoveryPolicy p = new RecoveryPolicy(); p.start(); p.failed(1000);
    assertTrue(p.slowPass());
    p.networkChanged(2000); assertTrue(p.ready(2000)); assertFalse(p.slowPass());
    p.connected(); p.networkChanged(3000); assertFalse(p.pending());
  }
  @Test public void stopRevokesRetryEvenIfLateFailureOrNetworkCallbackArrives() {
    RecoveryPolicy p = new RecoveryPolicy(); p.start(); p.failed(1000); p.stop();
    p.networkChanged(10000);
    assertEquals(-1, p.failed(10000));
    assertFalse(p.ready(Long.MAX_VALUE)); assertFalse(p.pending());
    p.start(); assertEquals(2000, p.failed(10001));
  }
  @Test public void successResetsTheOutageBackoff() {
    RecoveryPolicy p = new RecoveryPolicy(); p.start(); p.failed(0); p.failed(5000);
    p.connected(); assertFalse(p.pending()); assertEquals(2000, p.failed(20000));
  }
  @Test public void parallelHintsOnlyChangeTheTemporaryPass() throws Exception {
    int[] order={2,1,3,0};
    java.util.concurrent.CountDownLatch simultaneous = new java.util.concurrent.CountDownLatch(3);
    int[] pass=RouteDiscovery.prioritize(order, id -> {
      simultaneous.countDown();
      if (!simultaneous.await(600,java.util.concurrent.TimeUnit.MILLISECONDS)) return false;
      if (id==1) throw new java.io.IOException();
      return id==3;
    });
    assertArrayEquals(new int[]{3,0,2,1},pass);
    assertArrayEquals(new int[]{2,1,3,0},order);
    assertArrayEquals(order,RouteDiscovery.prioritize(order, id -> false));
    assertArrayEquals(new int[]{2},RouteDiscovery.prioritize(new int[]{2}, id -> {fail();return false;}));
  }
  @Test public void manualAndSlowRetriesKeepCompleteBudget() {
    assertEquals(7000,RouteDiscovery.handshakeMillis(true,false));
    assertEquals(14000,RouteDiscovery.handshakeMillis(true,true));
    assertEquals(45000,RouteDiscovery.handshakeMillis(false,false));
    assertEquals(45000,RouteDiscovery.handshakeMillis(false,true));
  }
  @Test public void standbyNeedsVerifiedReplyAndCannotCutShortNormalStartup() throws Exception {
    java.util.concurrent.CountDownLatch checked = new java.util.concurrent.CountDownLatch(1);
    try (RouteDiscovery.Watch watch = new RouteDiscovery.Watch(3, id -> {
      checked.countDown(); return id == 3;
    })) {
      assertFalse(watch.restored(1799));
      assertFalse(watch.restored(1800));
      assertTrue(checked.await(1, java.util.concurrent.TimeUnit.SECONDS));
      assertFalse(watch.restored(2900));
      boolean ready=false;
      for (int i=0;i<100 && !ready;i++) { ready=watch.restored(3000); if (!ready) Thread.sleep(5); }
      assertTrue(ready);
    }
    try (RouteDiscovery.Watch manual = new RouteDiscovery.Watch(-1, id -> {fail();return true;})) {
      assertFalse(manual.restored(45000));
    }
  }
  @Test public void heartbeatSuspicionIsNotADisconnect() {
    Heartbeat h=new Heartbeat(3000,12000);
    byte[] nonce = h.probe(5);
    assertFalse(h.delayed(2504)); assertTrue(h.delayed(2505)); assertFalse(h.expired(2505));
    h.ack(nonce,2600); assertFalse(h.delayed(20000));
  }
  @Test public void handoverHintsOnlyReorderTheNextPass() throws Exception {
    int[] saved={0,2,3,1};
    assertArrayEquals(new int[]{3,0,2,1}, RouteDiscovery.handover(saved,3,i->true));
    assertArrayEquals(saved, RouteDiscovery.handover(saved,3,i->false));
    assertArrayEquals(saved, RouteDiscovery.handover(saved,3,i->{throw new java.io.IOException();}));
    assertArrayEquals(saved, RouteDiscovery.handover(saved,0,i->{fail();return true;}));
    assertArrayEquals(new int[]{0,2,3,1},saved);
  }
}
