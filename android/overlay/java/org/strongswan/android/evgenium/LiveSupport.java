/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import android.app.Activity;
import android.app.AlertDialog;
import android.net.Network;
import android.net.ConnectivityManager;
import android.net.LinkProperties;
import android.net.NetworkCapabilities;
import android.net.TrafficStats;
import android.os.Process;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import javax.net.ssl.HttpsURLConnection;
import org.json.JSONObject;

/** One explicitly opened dialog owns one worker. Dismissal cancels collection. */
final class LiveSupport {
    private static final String BASE = "https://connect.velikiievgenius.com/api/";
    private final Activity activity;
    private volatile boolean closed;
    private AlertDialog dialog;
    private Thread worker;
    private String cookie, csrf;

    LiveSupport(Activity activity) { this.activity = activity; }

    void open() {
        dialog = new AlertDialog.Builder(activity).setTitle("Живая заявка")
            .setMessage("Разрешить отправку на HSVDS каждые пять секунд? Разработчик увидит маршрут VPN, тип сети, MTU, количество DNS-серверов и счётчики трафика приложения. Для связи приложение попробует выйти прямо на HSVDS. Закрытие окна остановит передачу.")
            .setNegativeButton("Отмена", null).setPositiveButton("Открыть", null).create();
        dialog.setOnDismissListener(d -> stop());
        dialog.show();
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setVisibility(android.view.View.GONE);
            dialog.getButton(AlertDialog.BUTTON_NEGATIVE).setText("Закрыть заявку");
            dialog.setMessage("Подключаемся к HSVDS…");
            worker = new Thread(this::run, "evgenium-live-support");
            worker.start();
        });
    }

    void dismiss() { if (dialog != null) dialog.dismiss(); }
    private void stop() { closed = true; if (worker != null) worker.interrupt(); }
    private void show(String value) {
        activity.runOnUiThread(() -> { if (!closed && dialog.isShowing()) dialog.setMessage(value); });
    }

    private JSONObject request(String path, JSONObject body) throws Exception {
        Network network = NetworkAccess.select(activity);
        URL url = new URL(BASE + path);
        HttpsURLConnection conn = (HttpsURLConnection)(network == null ? url.openConnection() : network.openConnection(url));
        try {
            conn.setInstanceFollowRedirects(false);
            conn.setConnectTimeout(5000);
            conn.setReadTimeout(5000);
            if (body != null) {
                conn.setRequestMethod("POST");
                conn.setRequestProperty("Content-Type","application/json");
                conn.setRequestProperty("Cookie",cookie);
                conn.setRequestProperty("X-CSRF-Token",csrf);
                conn.setDoOutput(true);
                try (OutputStream out=conn.getOutputStream()) { out.write(body.toString().getBytes(StandardCharsets.UTF_8)); }
            }
            if (conn.getResponseCode()!=200) throw new java.io.IOException("HTTP "+conn.getResponseCode());
            if (body == null) cookie=conn.getHeaderField("Set-Cookie").split(";",2)[0];
            try(InputStream in=conn.getInputStream(); ByteArrayOutputStream bytes=new ByteArrayOutputStream()) {
                byte[] buf=new byte[512]; int n;
                while((n=in.read(buf))!=-1) {
                    if(bytes.size()+n>4096) throw new java.io.IOException("response");
                    bytes.write(buf,0,n);
                }
                return new JSONObject(bytes.toString("UTF-8"));
            }
        } finally { conn.disconnect(); }
    }

    private void run() {
        JSONObject auth = null;
        try {
            csrf=request("session",null).getString("csrf");
            if (closed) return;
            String device=activity.getSharedPreferences("evgenium",0).getString("device-v2","");
            JSONObject reply=request("live/open",new JSONObject().put("platform","android").put("consent",true)
                .put("key","").put("device",device).put("token",Credentials.token(activity)));
            String id=reply.getString("id");
            auth=new JSONObject().put("id",id).put("secret",reply.getString("secret"));
            long end=android.os.SystemClock.elapsedRealtime()+Math.min(1800,reply.getInt("ttl"))*1000L;
            while(!closed && android.os.SystemClock.elapsedRealtime()<end) {
                Network transport=NetworkAccess.select(activity);
                String kind=NetworkAccess.kind(activity,transport);
                JSONObject sample=new JSONObject().put("network",kind).put("running",Engine.running)
                    .put("verified",Engine.verified).put("diagnosing",Engine.diagnosing);
                String route=Engine.current;
                sample.put("route",java.util.Arrays.asList(Engine.IDS).contains(route) ? route : "none");
                ConnectivityManager manager=activity.getSystemService(ConnectivityManager.class);
                if(transport!=null && manager!=null) {
                    LinkProperties link=manager.getLinkProperties(transport);
                    NetworkCapabilities caps=manager.getNetworkCapabilities(transport);
                    if(link!=null) {
                        sample.put("mtu",link.getMtu());
                        sample.put("dns_servers",link.getDnsServers().size());
                    }
                    if(caps!=null) sample.put("validated",caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED));
                }
                long rx=TrafficStats.getUidRxBytes(Process.myUid()), tx=TrafficStats.getUidTxBytes(Process.myUid());
                if(rx>=0) sample.put("rx",rx);
                if(tx>=0) sample.put("tx",tx);
                if(closed) break;
                request("live/pulse",new JSONObject(auth.toString()).put("sample",sample));
                show("Заявка "+id+" открыта.\nСеть: "+kind+"\nVPN: "+
                    (Engine.verified ? "выход подтверждён" : Engine.running ? "подключается" : "выключен")+
                    "\nДанные получены HSVDS. Чтобы завершить, закройте окно.");
                Thread.sleep(5000);
            }
            show("Время заявки истекло. Передача завершена.");
        } catch(Exception error) { show("Передача остановлена. Проверьте связь с HSVDS и токен. Можно открыть новую заявку."); }
        finally {
            Thread.interrupted();
            if(auth!=null) try { request("live/close",auth); } catch(Exception ignored) {}
        }
    }
}
