/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import android.app.Activity;
import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.res.Configuration;
import android.os.Bundle;
import android.widget.RemoteViews;
import org.strongswan.android.R;

/** Resizable 1-tap home-screen widget (from 1x1 up to full-screen tiles). */
public class VpnWidget extends AppWidgetProvider {

  @Override
  public void onUpdate(Context context, AppWidgetManager manager, int[] appWidgetIds) {
    for (int id : appWidgetIds) {
      updateWidget(context, manager, id, manager.getAppWidgetOptions(id));
    }
  }

  @Override
  public void onAppWidgetOptionsChanged(
      Context context, AppWidgetManager manager, int appWidgetId, Bundle newOptions) {
    updateWidget(context, manager, appWidgetId, newOptions);
  }

  public static void refreshAll(Context context) {
    if (context == null) return;
    try {
      Context app = context.getApplicationContext();
      AppWidgetManager manager = AppWidgetManager.getInstance(app);
      if (manager == null) return;
      int[] ids = manager.getAppWidgetIds(new ComponentName(app, VpnWidget.class));
      if (ids == null || ids.length == 0) return;
      for (int id : ids) {
        updateWidget(app, manager, id, manager.getAppWidgetOptions(id));
      }
    } catch (Exception ignored) {
    }
  }

  public static boolean requestPin(Activity activity) {
    try {
      AppWidgetManager manager = AppWidgetManager.getInstance(activity);
      if (manager == null || !manager.isRequestPinAppWidgetSupported()) return false;
      return manager.requestPinAppWidget(new ComponentName(activity, VpnWidget.class), null, null);
    } catch (Exception e) {
      return false;
    }
  }

  private static void updateWidget(
      Context context, AppWidgetManager manager, int appWidgetId, Bundle options) {
    int minW = options == null ? 0 : options.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH, 0);
    int maxW = options == null ? 0 : options.getInt(AppWidgetManager.OPTION_APPWIDGET_MAX_WIDTH, 0);
    int minH = options == null ? 0 : options.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT, 0);
    int maxH = options == null ? 0 : options.getInt(AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT, 0);
    boolean landscape = context.getResources().getConfiguration().orientation
        == Configuration.ORIENTATION_LANDSCAPE;
    VpnWidgetState.SizeMode mode = VpnWidgetState.selectLayout(minW, maxW, minH, maxH, landscape);
    VpnWidgetState state = VpnWidgetState.from(Engine.verified, Engine.running, Engine.status);

    int layoutId;
    if (mode == VpnWidgetState.SizeMode.LARGE) layoutId = R.layout.evgenium_widget_large;
    else if (mode == VpnWidgetState.SizeMode.WIDE) layoutId = R.layout.evgenium_widget_wide;
    else layoutId = R.layout.evgenium_widget_compact;

    RemoteViews views = new RemoteViews(context.getPackageName(), layoutId);

    int bgRes;
    int circleRes;
    int dotRes;
    if (state.visual == VpnWidgetState.VisualState.CONNECTED) {
      bgRes = R.drawable.evgenium_widget_bg_on;
      circleRes = R.drawable.evgenium_widget_circle_on;
      dotRes = R.drawable.evgenium_widget_dot_on;
    } else if (state.visual == VpnWidgetState.VisualState.CONNECTING) {
      bgRes = R.drawable.evgenium_widget_bg_busy;
      circleRes = R.drawable.evgenium_widget_circle_busy;
      dotRes = R.drawable.evgenium_widget_dot_busy;
    } else {
      bgRes = R.drawable.evgenium_widget_bg_off;
      circleRes = R.drawable.evgenium_widget_circle_off;
      dotRes = R.drawable.evgenium_widget_dot_off;
    }

    views.setInt(R.id.widget_root, "setBackgroundResource", bgRes);
    views.setImageViewResource(R.id.widget_status_dot, dotRes);

    PendingIntent toggleIntent = PendingIntent.getBroadcast(
        context,
        1001,
        new Intent(context, VpnWidgetToggleReceiver.class)
            .setAction(VpnWidgetToggleReceiver.ACTION_TOGGLE)
            .setPackage(context.getPackageName()),
        PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);

    PendingIntent openAppIntent = PendingIntent.getActivity(
        context,
        1002,
        new Intent(context, HomeActivity.class)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP),
        PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);

    if (mode == VpnWidgetState.SizeMode.COMPACT) {
      views.setContentDescription(R.id.widget_root, state.contentDescription);
      views.setOnClickPendingIntent(R.id.widget_root, toggleIntent);
    } else {
      views.setOnClickPendingIntent(R.id.widget_root, toggleIntent);
      views.setInt(R.id.widget_power_circle, "setBackgroundResource", circleRes);
      views.setContentDescription(R.id.widget_toggle_area, state.contentDescription);
      views.setOnClickPendingIntent(R.id.widget_toggle_area, toggleIntent);
      views.setOnClickPendingIntent(R.id.widget_open_app, openAppIntent);
      views.setTextViewText(R.id.widget_title,
          mode == VpnWidgetState.SizeMode.LARGE ? state.actionTitle : state.wideTitle);
      views.setTextViewText(R.id.widget_subtitle,
          state.visual == VpnWidgetState.VisualState.OFF && mode == VpnWidgetState.SizeMode.WIDE
              ? "Отключено" : state.subtitle);
    }

    manager.updateAppWidget(appWidgetId, views);
  }
}
