package org.strongswan.android.evgenium;
import static org.junit.Assert.*;
import java.io.IOException;
import java.security.*;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.Test;

public class StandbyDeliveryTest {
  private static final String ID = "0123456789abcdef0123456789abcdef";
  @Test public void stableAndDuplicateAreNotAnExperiment() {
    assertFalse(UpdatePolicy.hasExperimental(24, "a", 24, "a"));
    assertFalse(UpdatePolicy.hasExperimental(25, "b", 24, "a"));
    assertFalse(UpdatePolicy.hasExperimental(25, "b", 26, "b"));
    assertTrue(UpdatePolicy.hasExperimental(25, "b", 26, "c"));
  }
  @Test public void onlyOneConfirmedDelivery() throws Exception {
    AtomicInteger n = new AtomicInteger();
    assertFalse(StandbyDelivery.deliver(ID, () -> ID, e -> {n.incrementAndGet();return ID;}));
    assertEquals(0,n.get());
    assertTrue(StandbyDelivery.deliver(ID, () -> {throw new java.net.SocketTimeoutException();},
        e -> {n.incrementAndGet();return ID;}));
    assertEquals(1,n.get());
    assertTrue(StandbyDelivery.deliver(ID, () -> "wrong", e -> ID));
    assertTrue(StandbyDelivery.deliver(ID, () -> {throw new IOException("certificate_expired");}, e -> ID));
  }
  @Test public void refusalsAndBadReceiptsFailClosed() throws Exception {
    for (String code : new String[]{"report_size","report_refused"}) {
      try {
        StandbyDelivery.deliver(ID, () -> {throw new IOException(code);}, e -> {fail();return ID;});
        fail();
      } catch (IOException expected) {assertEquals(code,expected.getMessage());}
    }
    try { StandbyDelivery.deliver(ID, () -> "", e -> "other");fail(); }
    catch(IOException expected) {assertEquals("ack_mismatch",expected.getMessage());}
  }
  @Test public void signatureBoundToDomainAndPayload() throws Exception {
    KeyPairGenerator gen=KeyPairGenerator.getInstance("RSA");
    gen.initialize(3072);
    KeyPair key=gen.generateKeyPair();
    byte[] body={1,2,3};
    byte[] proof=StandbyDelivery.sign(key.getPrivate(),body);
    Signature verify=Signature.getInstance("SHA256withRSA");
    verify.initVerify(key.getPublic());
    verify.update("Evgenium Android support v1\n".getBytes("US-ASCII"));
    verify.update(body);
    assertTrue(verify.verify(proof));
    verify.update("Evgenium Android live v1\n".getBytes("US-ASCII"));
    verify.update(body);
    assertFalse(verify.verify(proof));
    verify.update("Evgenium Android live v1\n".getBytes("US-ASCII"));
    verify.update(body);
    assertTrue(verify.verify(StandbyDelivery.sign(key.getPrivate(), body, true)));
  }
}
