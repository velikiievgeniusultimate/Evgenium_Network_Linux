/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;
import java.io.IOException;
import java.util.Locale;
import java.util.ArrayList;
import java.util.concurrent.*;
final class ExitChecks {
  interface Probe { String get(int provider) throws Exception; }
  private static final ExecutorService pool = Executors.newFixedThreadPool(3, r -> {
    Thread t = new Thread(r, "evgenium-exit-check");
    t.setDaemon(true);
    return t;
  });
  private static final class Reply {
    final int index;
    final String ip;
    Reply(int index, String ip) { this.index=index; this.ip=ip; }
  }
  private volatile int preferred;
  String get(Probe probe) throws Exception {
    int first=preferred, pending=0;
    Exception last=new IOException("exit_probe_failed");
    ExecutorCompletionService<Reply> done = new ExecutorCompletionService<>(pool);
    ArrayList<Future<Reply>> calls = new ArrayList<>();
    try {
      while (pending > 0 || calls.size() < 3) {
        if (calls.size() < 3) {
          int index=(first+calls.size())%3;
          calls.add(done.submit(() -> {
            String ip=probe.get(index);
            if (!ipv4(ip)) throw new IOException("exit_probe_format");
            return new Reply(index,ip);
          }));
          pending++;
        }
        Future<Reply> result = calls.size()==3 ? done.take() : done.poll(350,TimeUnit.MILLISECONDS);
        if (result==null) continue;
        pending--;
        try {
          Reply reply=result.get();
          // Return the first valid IP, including a wrong one. Never search
          // for a provider that happens to say what we wanted to hear.
          preferred=reply.index;
          return reply.ip;
        } catch (ExecutionException error) {
          Throwable cause=error.getCause();
          if (cause instanceof InterruptedException) throw (InterruptedException)cause;
          if (cause instanceof Error) throw (Error)cause;
          if (cause instanceof Exception) last=(Exception)cause;
        }
      }
      throw last;
    } catch (InterruptedException interrupted) {
      Thread.currentThread().interrupt();
      throw interrupted;
    } finally {
      for (Future<Reply> call : calls) call.cancel(true);
    }
  }
  static boolean ipv4(String value) {
    if(value==null||!value.matches("[0-9]{1,3}(\\.[0-9]{1,3}){3}"))return false;
    for(String v:value.split("\\."))if(Integer.parseInt(v)>255 || (v.length()>1&&v.startsWith("0")))return false;
    return true;
  }
  static String parse(String reply, boolean trace) throws IOException {
    int split=reply.indexOf("\r\n\r\n");
    if(split<0 || !(reply.startsWith("HTTP/1.1 200 ")||reply.startsWith("HTTP/1.0 200 ")))throw new IOException("exit_probe_http");
    String headers=reply.substring(0,split).toLowerCase(Locale.ROOT),body=reply.substring(split+4);
    if(headers.matches("(?s).*\\r\\ntransfer-encoding: *chunked\\r?($|\\n.*)")) {
      StringBuilder decoded=new StringBuilder();int at=0;
      while(true) {
        int end=body.indexOf("\r\n",at);if(end<0)throw new IOException("exit_probe_chunk");
        int size;try{size=Integer.parseInt(body.substring(at,end).split(";",2)[0].trim(),16);}catch(RuntimeException e){throw new IOException("exit_probe_chunk");}
        if(size==0)break;
        at=end+2;if(size<0 || size>32768 || at+size+2>body.length() || !body.substring(at+size,at+size+2).equals("\r\n"))throw new IOException("exit_probe_chunk");
        decoded.append(body,at,at+size);at+=size+2;
      }
      body=decoded.toString();
    }
    String value=null;
    if(trace){for(String line:body.split("\\r?\\n"))if(line.startsWith("ip=")){if(value!=null)throw new IOException("exit_probe_ambiguous");value=line.substring(3);}}
    else value=body.trim();
    if(!ipv4(value))throw new IOException("exit_probe_format");return value;
  }
}
