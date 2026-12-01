/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.VpnService;
import java.util.Arrays;

/**
 * Non-exported receiver for 1-tap widget toggle broadcasts.
 * External applications cannot trigger this receiver.
 */
public class VpnWidgetToggleReceiver extends BroadcastReceiver {
  static final String ACTION_TOGGLE = "org.strongswan.android.evgenium.WIDGET_TOGGLE";

  @Override
  public void onReceive(Context context, Intent intent) {
    if (intent == null || !ACTION_TOGGLE.equals(intent.getAction())) return;
    Context app = context.getApplicationContext();

    if (Engine.running) {
      if (Protection.lockdown(app)) {
        openHome(app, org.strongswan.android.ui.VpnProfileControlActivity.DISCONNECT, null);
        return;
      }
      try {
        app.startService(new Intent(app, Engine.class).putExtra("command", "stop"));
      } catch (Exception e) {
        try {
          app.startForegroundService(new Intent(app, Engine.class).putExtra("command", "stop"));
        } catch (Exception fallback) {
          openHome(app, org.strongswan.android.ui.VpnProfileControlActivity.DISCONNECT, null);
          return;
        }
      }
      VpnWidget.refreshAll(app);
      return;
    }

    if (!isEnrolled(app)) {
      openHome(app, null, null);
      return;
    }

    if (VpnService.prepare(app) != null) {
      openHome(app, null, "connect");
      return;
    }

    SharedPreferences prefs = app.getSharedPreferences("evgenium", 0);
    int route = prefs.getInt("wanted-route", -1);
    int schema = prefs.getBoolean("simple-route-indices", false) ? 2 : 1;
    try {
      app.startForegroundService(new Intent(app, Engine.class)
          .putExtra("command", "connect")
          .putExtra("route-list-schema", schema)
          .putExtra("route", route));
      VpnWidget.refreshAll(app);
    } catch (Exception e) {
      // Aggressive OEM background restrictions: hand off cleanly to Activity.
      openHome(app, null, "connect");
    }
  }

  private static boolean isEnrolled(Context c) {
    try {
      return Credentials.profile(c).optString("identity").matches("device-[a-f0-9]{24}")
          && Credentials.key() != null
          && Arrays.equals(Credentials.certificate(c).getPublicKey().getEncoded(),
              Credentials.store().getCertificate(Credentials.ALIAS).getPublicKey().getEncoded());
    } catch (Exception e) {
      return false;
    }
  }

  private static void openHome(Context context, String action, String widgetAction) {
    Intent i = new Intent(context, HomeActivity.class)
        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
    if (action != null) i.setAction(action);
    if (widgetAction != null) i.putExtra("widget-action", widgetAction);
    context.startActivity(i);
  }
}
