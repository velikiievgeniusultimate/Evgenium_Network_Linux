/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import static org.junit.Assert.*;

import org.junit.Test;

public class VpnWidgetStateTest {

  @Test
  public void selectsAdaptiveLayoutForAllTileSizes() {
    // 1x1 compact tile and unknown default size
    assertEquals(VpnWidgetState.SizeMode.COMPACT, VpnWidgetState.selectLayout(0, 0));
    assertEquals(VpnWidgetState.SizeMode.COMPACT, VpnWidgetState.selectLayout(56, 56));
    assertEquals(VpnWidgetState.SizeMode.COMPACT, VpnWidgetState.selectLayout(110, 110));
    assertEquals(VpnWidgetState.SizeMode.COMPACT, VpnWidgetState.selectLayout(70, 220));

    // Horizontal strips: 2x1, 3x1, 4x1
    assertEquals(VpnWidgetState.SizeMode.WIDE, VpnWidgetState.selectLayout(130, 60));
    assertEquals(VpnWidgetState.SizeMode.WIDE, VpnWidgetState.selectLayout(280, 90));
    assertEquals(VpnWidgetState.SizeMode.WIDE, VpnWidgetState.selectLayout(400, 110));

    // Large and full-screen tiles: 2x2, 4x2, 4x4+
    assertEquals(VpnWidgetState.SizeMode.LARGE, VpnWidgetState.selectLayout(120, 120));
    assertEquals(VpnWidgetState.SizeMode.LARGE, VpnWidgetState.selectLayout(250, 180));
    assertEquals(VpnWidgetState.SizeMode.LARGE, VpnWidgetState.selectLayout(420, 600));

    // Portrait 2x2 on One UI / Pixel Launcher: minHeight (landscape) < 120, maxHeight (portrait) >= 120
    assertEquals(VpnWidgetState.SizeMode.LARGE, VpnWidgetState.selectLayout(140, 200, 95, 150, false));
    // Same widget in landscape uses (maxWidth=200, minHeight=95) -> WIDE
    assertEquals(VpnWidgetState.SizeMode.WIDE, VpnWidgetState.selectLayout(140, 200, 95, 150, true));
    // Fallback when launcher only supplies minWidth/minHeight
    assertEquals(VpnWidgetState.SizeMode.WIDE, VpnWidgetState.selectLayout(180, 0, 70, 0, false));
  }

  @Test
  public void mapsEngineStatesToWidgetLabels() {
    VpnWidgetState off = VpnWidgetState.from(false, false, "Отключено");
    assertEquals(VpnWidgetState.VisualState.OFF, off.visual);
    assertEquals("Включить", off.actionTitle);
    assertEquals("Включить Evgenium VPN", off.contentDescription);

    VpnWidgetState connecting = VpnWidgetState.from(false, true, "Подключаю: HSVDS → Эстония");
    assertEquals(VpnWidgetState.VisualState.CONNECTING, connecting.visual);
    assertEquals("Отменить", connecting.actionTitle);
    assertEquals("Подключаю: HSVDS → Эстония", connecting.subtitle);

    VpnWidgetState connected = VpnWidgetState.from(true, true, "Подключено: HSVDS → Эстония");
    assertEquals(VpnWidgetState.VisualState.CONNECTED, connected.visual);
    assertEquals("Отключить", connected.actionTitle);
    assertEquals("HSVDS → Эстония", connected.subtitle);
  }
}
