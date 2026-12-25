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
    private static final class Refused extends java.io.IOException {
        final int code;
        Refused(int code) { this.code = code; }
    }

    LiveSupport(Activity activity) { this.activity = activity; }

    void open() {
        dialog = new AlertDialog.Builder(activity).setTitle("Живая заявка")
            .setMessage("Передавать состояние VPN каждые 5 секунд до закрытия окна (не более 30 минут)? Разработчик увидит маршрут, тип сети, MTU, число DNS-серверов и счётчики приложения. Если HSVDS недоступен, заявка пойдёт через StarFive. Для связи возможен выход без VPN. Токен на StarFive не передаётся. Доступа к файлам или управлению телефоном нет.")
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
        HttpsURLConnection conn = StarFiveReports.connect(activity, new URL(BASE + path));
        try {
            conn.setInstanceFollowRedirects(false);
            conn.setUseCaches(false);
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
            int status = conn.getResponseCode();
            if (status >= 400 && status < 500) throw new Refused(status);
            if (status != 200) throw new java.io.IOException("live_unavailable");
            if (body == null) {
                String header = conn.getHeaderField("Set-Cookie");
                if (header == null) throw new java.io.IOException("live_session");
                cookie = header.split(";",2)[0];
            }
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

    private JSONObject sample(Network transport, String kind) throws Exception {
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
        return sample;
    }

    private JSONObject primaryOpen() throws Exception {
        csrf = request("session", null).getString("csrf");
        if (closed) throw new InterruptedException();
        String device = activity.getSharedPreferences("evgenium", 0).getString("device-v2", "");
        return request("live/open", new JSONObject().put("platform","android").put("consent",true)
                .put("key","").put("device",device).put("token",Credentials.token(activity)));
    }

    private static String failure(Exception error) {
        String msg = String.valueOf(error.getMessage());
        int code = error instanceof Refused ? ((Refused) error).code : 0;
        if (code == 404 || "standby_http_404".equals(msg))
            return "Заявка закрыта. Передача завершена.";
        if (code == 409 || "standby_http_409".equals(msg))
            return "Заявка уже открыта или все места заняты. Повторите через минуту.";
        if (code == 429 || "standby_http_429".equals(msg))
            return "Слишком много попыток. Повторите позже.";
        if (code == 401 || code == 403 || "standby_http_403".equals(msg))
            return "Сервер не подтвердил доступ. Проверьте токен и запустите полную диагностику.";
        return "Передача остановлена. Проверьте соединение и откройте заявку ещё раз.";
    }

    private void run() {
        // A failover never grants more time or reopens an explicitly closed ticket.
        long end = android.os.SystemClock.elapsedRealtime() + 1800000L;
        for (int attempt = 0; attempt < 2 && !closed; attempt++) {
            boolean standby = attempt == 1;
            JSONObject auth = null;
            String owner = null;
            int seq = 0;
            try {
                if (android.os.SystemClock.elapsedRealtime() >= end) break;
                owner = Credentials.profile(activity).getString("identity");
                JSONObject opened;
                if (standby) {
                    show("Нет связи с HSVDS. Открываем заявку через StarFive…");
                    opened = StarFiveReports.live(activity, owner, new JSONObject()
                        .put("action","open").put("consent",true)
                        .put("nonce", java.util.UUID.randomUUID().toString().replace("-","")));
                } else {
                    opened = primaryOpen();
                }
                String id = opened.getString("id");
                if (!id.matches(standby ? "sf-[a-f0-9]{16}" : "[a-f0-9]{16}"))
                    throw new java.io.IOException("live_ticket");
                auth = new JSONObject().put("id",id);
                if (!standby) auth.put("secret",opened.getString("secret"));
                end = Math.min(end, android.os.SystemClock.elapsedRealtime()
                    + Math.min(1800, opened.getInt("ttl"))*1000L);
                while (!closed && android.os.SystemClock.elapsedRealtime() < end) {
                    if (!owner.equals(Credentials.profile(activity).getString("identity"))) {
                        show("Профиль сменился. Передача завершена.");
                        return;
                    }
                    Network transport = NetworkAccess.select(activity);
                    String kind = NetworkAccess.kind(activity,transport);
                    JSONObject body = new JSONObject(auth.toString()).put("sample", sample(transport, kind));
                    if (closed) break;
                    if (standby) {
                        JSONObject receipt = StarFiveReports.live(activity,owner,
                            body.put("action","pulse").put("seq",++seq));
                        if (!receipt.optBoolean("ok") || !id.equals(receipt.optString("id")))
                            throw new java.io.IOException("live_ack");
                    } else if (!request("live/pulse",body).optBoolean("active")) {
                        throw new Refused(404);
                    }
                    show("Заявка "+id+" открыта.\nСеть: "+kind+"\nVPN: "+
                        (Engine.verified ? "выход подтверждён" : Engine.running ? "подключается" : "выключен")+
                        "\nДанные приняты через "+(standby ? "StarFive" : "HSVDS")+
                        ". Чтобы завершить, закройте окно.");
                    Thread.sleep(5000);
                }
                break;
            } catch (Exception error) {
                if (closed || error instanceof InterruptedException) return;
                if (standby || error instanceof Refused || !(error instanceof java.io.IOException
                        || error instanceof org.json.JSONException)) {
                    show(failure(error));
                    return;
                }
            } finally {
                Thread.interrupted();
                if (auth != null) try {
                    if (standby)
                        StarFiveReports.live(activity,owner,auth.put("action","close").put("seq",++seq));
                    else request("live/close",auth);
                } catch (Exception ignored) { /* Lease expires after 45s without pulses. */ }
            }
        }
        show("Время заявки истекло. Передача завершена.");
    }
}
