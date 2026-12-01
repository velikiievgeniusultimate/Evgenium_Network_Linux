/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

/** Pure layout and label selection for the resizable home-screen widget. */
final class VpnWidgetState {
  enum SizeMode { COMPACT, WIDE, LARGE }
  enum VisualState { OFF, CONNECTING, CONNECTED }

  final VisualState visual;
  final String actionTitle;
  final String wideTitle;
  final String subtitle;
  final String contentDescription;

  VpnWidgetState(VisualState visual, String actionTitle, String wideTitle,
      String subtitle, String contentDescription) {
    this.visual = visual;
    this.actionTitle = actionTitle;
    this.wideTitle = wideTitle;
    this.subtitle = subtitle;
    this.contentDescription = contentDescription;
  }

  static SizeMode selectLayout(int widthDp, int heightDp) {
    if (widthDp >= 120 && heightDp >= 120) return SizeMode.LARGE;
    if (widthDp >= 125) return SizeMode.WIDE;
    return SizeMode.COMPACT;
  }

  /**
   * Resolves actual widget dp size across Pixel, One UI, HyperOS/MIUI, EMUI and Nova launchers.
   * Portrait widgets use (minWidth, maxHeight); landscape widgets use (maxWidth, minHeight).
   */
  static SizeMode selectLayout(int minW, int maxW, int minH, int maxH, boolean landscape) {
    int width = landscape ? (maxW > 0 ? maxW : minW) : (minW > 0 ? minW : maxW);
    int height = landscape ? (minH > 0 ? minH : maxH) : (maxH > 0 ? maxH : minH);
    return selectLayout(width, height);
  }

  static VisualState visualState(boolean verified, boolean running) {
    if (verified && running) return VisualState.CONNECTED;
    if (running) return VisualState.CONNECTING;
    return VisualState.OFF;
  }

  static VpnWidgetState from(boolean verified, boolean running, String rawStatus) {
    VisualState visual = visualState(verified, running);
    String clean = rawStatus == null ? "" : rawStatus.trim();
    if (visual == VisualState.CONNECTED) {
      String route = clean.startsWith("Подключено:") ? clean.substring("Подключено:".length()).trim() : "";
      String sub = route.isEmpty() ? "Соединение защищено" : route;
      return new VpnWidgetState(visual, "Отключить", "Evgenium VPN", sub, "Отключить Evgenium VPN");
    }
    if (visual == VisualState.CONNECTING) {
      String sub = clean.isEmpty() ? "Подключение…" : clean;
      return new VpnWidgetState(visual, "Отменить", "Evgenium VPN", sub, "Отменить подключение Evgenium VPN");
    }
    return new VpnWidgetState(visual, "Включить", "Evgenium VPN", "Отключено · нажмите для входа", "Включить Evgenium VPN");
  }
}
