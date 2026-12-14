/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;
import android.app.*;
import android.content.*;
import android.content.pm.*;
import android.graphics.*;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.net.VpnService;
import android.os.*;
import android.text.Editable;
import android.text.InputType;
import android.text.TextWatcher;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.YearMonth;
import java.time.ZoneId;
import java.util.*;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class HomeActivity extends Activity {
  private static final int BG = 0xff141217, CARD = 0xff211c24, INK = 0xfffff1e9, MUTED = 0xffbaa8af,
                           ACCENT = 0xffff586d, ACCENT_INK = 0xff180d13, DANGER_BG = 0xff3a202d,
                           DANGER_INK = 0xffffad9e;
  private TextView status, deviceName, diagnosticStatus, protectionStatus, exclusionsSummaryView, proxiesSummaryView;
  private TextView billingBannerTitle, billingBannerBody, billingSummaryView, billingDatesView;
  private LinearLayout billingBanner, billingCard;
  private Button billingRefreshBtn;
  private AlertDialog billingDialog, proxyDialog, routeDialog;
  private final ExecutorService billingExecutor = Executors.newSingleThreadExecutor(r -> {
    Thread t = new Thread(r, "evgenium-billing");
    t.setDaemon(true);
    return t;
  });
  private volatile boolean billingRefreshing;
  private volatile boolean billingPendingForce;
  private volatile String billingError = "";
  private long lastBillingRefreshAt;
  private static final long BILLING_AUTO_COOLDOWN_MS = 15_000L;
  private EditText token;
  private Spinner route;
  private PowerControl power;
  private Button runDiagnostic, tokenAction, updateAction, applyExclusionsButton;
  private LinearLayout appPickerContainer;
  private String exclusionsReturnPage = "home";
  private int exclusionsTab = 0; // 0 = applications, 1 = ip/networks
  private boolean showBaseExclusions = false;
  private boolean showSystemApps = false;
  private String appSearchQuery = "";
  private volatile List<AppEntry> installedAppsCache;
  private final Map<String, Drawable> appIconCache = new HashMap<>();
  private volatile boolean loadingApps;
  private boolean editingToken;
  private static volatile boolean enrollingToken;
  private boolean permissionPending;
  private static volatile int enrollmentRevision;
  private static volatile String enrollmentMessage = "";
  private int observedEnrollment;
  private String pending = "connect", page = "home";

  private static final class AppEntry {
    final String packageName;
    final String label;
    final Drawable icon;
    final boolean launchable;
    final boolean system;

    AppEntry(String packageName, String label, Drawable icon, boolean launchable, boolean system) {
      this.packageName = packageName;
      this.label = label;
      this.icon = icon;
      this.launchable = launchable;
      this.system = system;
    }
  }
  public static final class BillingPolicy {
    public enum BannerKind { NONE, WARNING_UNPAID, CRITICAL_DISABLED, CRITICAL_SUSPENDED }

    public static final class CalendarCell {
      public final int day;
      public final String isoDate;
      public final String state;
      public final boolean isToday;

      public CalendarCell(int day, String isoDate, String state, boolean isToday) {
        this.day = day;
        this.isoDate = isoDate;
        this.state = state;
        this.isToday = isToday;
      }
    }

    private static final ZoneId MOSCOW_ZONE = ZoneId.of("Europe/Moscow");
    private static final String[] MONTHS_RU = {
      "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
      "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
    };

    private BillingPolicy() {}

    public static String tariffLabel(String tariff, String serverLabel) {
      if (serverLabel != null && !serverLabel.trim().isEmpty())
        return serverLabel.trim();
      if ("infinite".equals(tariff))
        return "Бесконечный";
      if ("custom".equals(tariff))
        return "Нестандартный";
      if ("standard".equals(tariff))
        return "Стандартный";
      return "Подписка";
    }

    public static String formatRemainingDays(String tariff, Integer remainingDays) {
      if ("infinite".equals(tariff) || remainingDays == null)
        return "∞";
      return Math.max(0, remainingDays) + " дн.";
    }

    public static BannerKind resolveBanner(
        boolean hasData, boolean accessEnabled, boolean vpnAllowed, boolean unpaidNotice) {
      if (!hasData)
        return BannerKind.NONE;
      if (!accessEnabled)
        return BannerKind.CRITICAL_DISABLED;
      if (!vpnAllowed)
        return BannerKind.CRITICAL_SUSPENDED;
      if (unpaidNotice)
        return BannerKind.WARNING_UNPAID;
      return BannerKind.NONE;
    }

    public static String bannerTitle(BannerKind kind) {
      if (kind == BannerKind.CRITICAL_DISABLED)
        return "Доступ отключён администратором";
      if (kind == BannerKind.CRITICAL_SUSPENDED)
        return "Подписка приостановлена";
      if (kind == BannerKind.WARNING_UNPAID)
        return "Текущий месяц не оплачен";
      return "";
    }

    public static String bannerBody(
        BannerKind kind, String unpaidText, String graceUntil, String paidUntil) {
      if (kind == BannerKind.CRITICAL_DISABLED) {
        return "Администратор временно отключил доступ для этого устройства.";
      }
      if (kind == BannerKind.CRITICAL_SUSPENDED) {
        if (paidUntil != null && !paidUntil.isEmpty())
          return "Оплаченный период завершён (" + paidUntil + "). Обратитесь к администратору.";
        return "Оплаченные дни закончились. Обратитесь к администратору для продления.";
      }
      if (kind == BannerKind.WARNING_UNPAID) {
        StringBuilder sb = new StringBuilder();
        if (unpaidText != null && !unpaidText.isEmpty()
            && !"Текущий месяц не оплачен".equals(unpaidText)) {
          sb.append(unpaidText).append(". ");
        }
        sb.append("VPN продолжает работать в льготный месяц");
        if (graceUntil != null && !graceUntil.isEmpty())
          sb.append(" (до ").append(graceUntil).append(")");
        sb.append(".");
        return sb.toString();
      }
      return "";
    }

    public static ZoneId safeZone(String timezone) {
      if (timezone != null && !timezone.trim().isEmpty()) {
        try {
          return ZoneId.of(timezone.trim());
        } catch (Exception ignored) {
        }
      }
      return MOSCOW_ZONE;
    }

    public static YearMonth resolveYearMonth(int year, int month, String timezone) {
      if (year >= 2000 && year <= 2100 && month >= 1 && month <= 12)
        return YearMonth.of(year, month);
      return YearMonth.now(safeZone(timezone));
    }

    public static String resolveTodayIso(String todayIso, String timezone) {
      if (todayIso != null && todayIso.matches("\\d{4}-\\d{2}-\\d{2}"))
        return todayIso;
      return LocalDate.now(safeZone(timezone)).toString();
    }

    public static int daysInMonth(int year, int month) {
      return daysInMonth(year, month, "Europe/Moscow");
    }

    public static int daysInMonth(int year, int month, String timezone) {
      return resolveYearMonth(year, month, timezone).lengthOfMonth();
    }

    public static int firstDayOffsetMondayZero(int year, int month) {
      return firstDayOffsetMondayZero(year, month, "Europe/Moscow");
    }

    public static int firstDayOffsetMondayZero(int year, int month, String timezone) {
      YearMonth ym = resolveYearMonth(year, month, timezone);
      return ym.atDay(1).getDayOfWeek().getValue() - 1;
    }

    public static String normalizeDayState(String state, String tariff) {
      if ("paid".equals(state) || "infinite".equals(state)
          || "grace".equals(state) || "off".equals(state)) {
        return state;
      }
      return "infinite".equals(tariff) ? "infinite" : "off";
    }

    public static List<CalendarCell> buildMonthCells(int year, int month, String tariff,
        String todayIso, String timezone, Map<String, String> serverStates) {
      YearMonth ym = resolveYearMonth(year, month, timezone);
      String resolvedToday = resolveTodayIso(todayIso, timezone);
      int len = ym.lengthOfMonth();
      List<CalendarCell> cells = new ArrayList<>(len);
      for (int day = 1; day <= len; day++) {
        String iso = String.format(Locale.ROOT, "%04d-%02d-%02d", ym.getYear(), ym.getMonthValue(), day);
        String raw = serverStates == null ? null : serverStates.get(iso);
        String state = normalizeDayState(raw, tariff);
        cells.add(new CalendarCell(day, iso, state, iso.equals(resolvedToday)));
      }
      return Collections.unmodifiableList(cells);
    }

    public static String monthTitleRu(int year, int month) {
      return monthTitleRu(year, month, "Europe/Moscow");
    }

    public static String monthTitleRu(int year, int month, String timezone) {
      YearMonth ym = resolveYearMonth(year, month, timezone);
      return MONTHS_RU[ym.getMonthValue() - 1] + " " + ym.getYear();
    }
  }

  private final Handler ui = new Handler(Looper.getMainLooper());
  private final Runnable refresh = new Runnable() {
    public void run() {
      if (observedEnrollment != enrollmentRevision) {
        observedEnrollment = enrollmentRevision;
        if ("settings".equals(page)) settings();
        toast(enrollmentMessage);
        if (enrolled()) refreshBillingAsync(true);
        else updateBillingViews();
      }
      if (protectionStatus != null) textIfChanged(protectionStatus, Protection.summary(HomeActivity.this));
      if (status != null)
        textIfChanged(status, Engine.status + ("home".equals(page) && Engine.running ? "\n" + Protection.summary(HomeActivity.this) : ""));
      if (power != null)
        power.state(Engine.verified, Engine.running);
      if (diagnosticStatus != null)
        textIfChanged(diagnosticStatus, DiagnosticReports.summary(HomeActivity.this));
      if (runDiagnostic != null) {
        runDiagnostic.setEnabled(!Engine.working() && !DiagnosticReports.sending);
        textIfChanged(runDiagnostic, DiagnosticReports.pendingUpload(HomeActivity.this)
                ? "Повторить отправку отчёта"
                : "Полная диагностика");
        runDiagnostic.setAlpha(runDiagnostic.isEnabled() ? 1f : .4f);
      }
      if (updateAction != null) { textIfChanged(updateAction, AppUpdates.status); updateAction.setEnabled(!AppUpdates.busy.get()); }
      if (tokenAction != null) {
        tokenAction.setEnabled(!enrollingToken);
        textIfChanged(tokenAction, enrollingToken ? "Проверяю…" : editingToken ? "Подтвердить" : "Изменить");
        if (token != null) token.setEnabled(editingToken && !enrollingToken);
        tokenAction.setAlpha(tokenAction.isEnabled() ? 1f : .4f);
      }
      if (exclusionsSummaryView != null) {
        textIfChanged(exclusionsSummaryView, ExclusionPolicy.shortSummary(ExclusionPolicy.load(HomeActivity.this)));
      }
      if (proxiesSummaryView != null) {
        textIfChanged(proxiesSummaryView, ProxyVault.shortSummary(ProxyVault.cached(HomeActivity.this)));
      }
      if (applyExclusionsButton != null) {
        boolean dirty = exclusionsDirty(ExclusionPolicy.load(HomeActivity.this));
        applyExclusionsButton.setVisibility(dirty ? View.VISIBLE : View.GONE);
        applyExclusionsButton.setEnabled(dirty && !Engine.working());
        applyExclusionsButton.setAlpha(applyExclusionsButton.isEnabled() ? 1f : .5f);
      }
      ui.postDelayed(this, AppUpdates.busy.get() ? 250 : 1000);
    }
  };
  private static void textIfChanged(TextView view, String value) {
    if (!value.contentEquals(view.getText())) view.setText(value);
  }
  private int dp(float n) {
    return Math.round(n * getResources().getDisplayMetrics().density);
  }
  private GradientDrawable shape(int color, int radius) {
    GradientDrawable d = new GradientDrawable();
    d.setColor(color);
    d.setCornerRadius(dp(Math.min(radius, 8)));
    d.setStroke(dp(1), 0xff48303c);
    return d;
  }
  private LinearLayout column() {
    LinearLayout v = new LinearLayout(this);
    v.setOrientation(LinearLayout.VERTICAL);
    return v;
  }
  private LinearLayout frame(String title) {
    status = null;
    protectionStatus = null;
    power = null;
    deviceName = null;
    diagnosticStatus = null;
    runDiagnostic = null;
    tokenAction = null;
    updateAction = null;
    token = null;
    exclusionsSummaryView = null;
    proxiesSummaryView = null;
    applyExclusionsButton = null;
    appPickerContainer = null;
    billingBanner = null;
    billingBannerTitle = null;
    billingBannerBody = null;
    billingCard = null;
    billingSummaryView = null;
    billingDatesView = null;
    billingRefreshBtn = null;
    editingToken = false;
    getWindow().clearFlags(WindowManager.LayoutParams.FLAG_SECURE);
    LinearLayout root = column();
    root.setBackgroundColor(BG);
    root.setPadding(dp(24), dp(12), dp(24), dp(16));
    root.setOnApplyWindowInsetsListener((v, insets) -> {
      v.setPadding(dp(24) + insets.getSystemWindowInsetLeft(),
          dp(12) + insets.getSystemWindowInsetTop(), dp(24) + insets.getSystemWindowInsetRight(),
          dp(16) + insets.getSystemWindowInsetBottom());
      return insets.consumeSystemWindowInsets();
    });
    setContentView(root);
    root.requestApplyInsets();
    LinearLayout header = new LinearLayout(this);
    header.setGravity(Gravity.CENTER_VERTICAL);
    Button gear = new Button(this);
    gear.setAllCaps(false);
    gear.setText(title == null ? "⚙" : "‹");
    gear.setTextSize(28);
    gear.setTextColor(INK);
    gear.setPadding(0, 0, 0, 0);
    gear.setBackground(shape(CARD, 16));
    gear.setContentDescription(title == null ? "Настройки" : "Назад");
    header.addView(gear, new LinearLayout.LayoutParams(dp(52), dp(52)));
    gear.setOnClickListener(v -> {
      if (title == null)
        settings();
      else
        navigateBack();
    });
    TextView brand = new TextView(this);
    brand.setText(title == null ? "EvgeniumVPN" : title);
    brand.setTextSize(title == null ? 15 : 22);
    brand.setTypeface(Typeface.create("sans-serif-medium", 0));
    brand.setTextColor(INK);
    if (title == null)
      brand.setLetterSpacing(.09f);
    brand.setPadding(dp(18), 0, 0, 0);
    header.addView(brand, new LinearLayout.LayoutParams(0, dp(52), 1));
    brand.setGravity(Gravity.CENTER_VERTICAL);
    root.addView(header);
    View rule = new View(this);
    rule.setBackgroundColor(ACCENT);
    LinearLayout.LayoutParams ruleParams = new LinearLayout.LayoutParams(dp(44), dp(3));
    ruleParams.topMargin = dp(16);
    root.addView(rule, ruleParams);
    return root;
  }
  @Override
  public void onCreate(Bundle state) {
    setTheme(org.strongswan.android.R.style.EvgeniumTheme);
    super.onCreate(state);
    getWindow().setStatusBarColor(BG);
    getWindow().setNavigationBarColor(BG);
    getWindow().getDecorView().setSystemUiVisibility(0);
    if (Build.VERSION.SDK_INT >= 33)
      getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
          android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::navigateBack);
    route = new Spinner(this);
    String[] options = new String[Engine.LABELS.length + 1];
    options[0] = "Автоматически";
    if(!getPreferences(0).getBoolean("simple-route-indices",false)) {
      int old=getPreferences(0).getInt("selected-route",-1);
      getPreferences(0).edit().putInt("selected-route",ConnectionCandidates.migrateLegacyIndex(old))
          .putBoolean("simple-route-indices",true).commit();
    }
    System.arraycopy(Engine.LABELS, 0, options, 1, Engine.LABELS.length);
    route.setAdapter(
        new ArrayAdapter<String>(this, android.R.layout.simple_spinner_dropdown_item, options));
    route.setSelection(Math.min(
        Engine.IDS.length, Math.max(0, getPreferences(0).getInt("selected-route", -1) + 1)));
    route.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener() {
      public void onItemSelected(AdapterView<?> p, View v, int position, long id) {
        int chosen = position - 1;
        getPreferences(0).edit().putInt("selected-route", chosen).apply();
        getSharedPreferences("evgenium", 0).edit()
            .putInt("wanted-route", chosen)
            .putBoolean("simple-route-indices", true)
            .apply();
      }
      public void onNothingSelected(AdapterView<?> p) {}
    });
    if (state != null) {
      pending = state.getString("pending", "connect");
      permissionPending = state.getBoolean("permission-pending", false);
      exclusionsReturnPage = state.getString("exclusions-return", "home");
      exclusionsTab = state.getInt("exclusions-tab", 0);
      showBaseExclusions = state.getBoolean("show-base-exclusions", false);
      showSystemApps = state.getBoolean("show-system-apps", false);
      appSearchQuery = state.getString("app-search-query", "");
    }
    observedEnrollment = state == null ? enrollmentRevision : state.getInt("enrollment-revision", enrollmentRevision);
    home();
    if (state != null && "settings".equals(state.getString("page")))
      settings();
    else if (state != null && "diagnostics".equals(state.getString("page")))
      settings();
    else if (state != null && "exclusions".equals(state.getString("page")))
      exclusions(exclusionsReturnPage);
    else if (state != null && "proxies".equals(state.getString("page")))
      proxiesSettings();
    if (!getPreferences(0).getBoolean("notifications-asked", false) && Build.VERSION.SDK_INT >= 33
        && checkSelfPermission("android.permission.POST_NOTIFICATIONS")
            != getPackageManager().PERMISSION_GRANTED)
    {
      getPreferences(0).edit().putBoolean("notifications-asked", true).apply();
      requestPermissions(new String[] {"android.permission.POST_NOTIFICATIONS"}, 2);
    }
    handleDebug(getIntent());
    importReleaseToken(getIntent());
    notificationAction(getIntent());
    widgetAction(getIntent());
  }
  private boolean enrolled() {
    try {
      return Credentials.profile(this).optString("identity").matches("device-[a-f0-9]{24}")
          && Credentials.key() != null
          && java.util.Arrays.equals(Credentials.certificate(this).getPublicKey().getEncoded(),
              Credentials.store().getCertificate(Credentials.ALIAS).getPublicKey().getEncoded());
    } catch (Exception e) { return false; }
  }
  private void home() {
    page = "home";
    LinearLayout root = frame(null);
    LinearLayout body = column();
    ScrollView homeScroll = new ScrollView(this);
    homeScroll.setFillViewport(true);
    homeScroll.addView(body);
    root.addView(homeScroll, new LinearLayout.LayoutParams(-1, 0, 1));
    power = new PowerControl(this);
    power.setContentDescription("Включить VPN");
    boolean landscape = getResources().getConfiguration().orientation
        == android.content.res.Configuration.ORIENTATION_LANDSCAPE;
    if (landscape)
      body.setOrientation(LinearLayout.HORIZONTAL);
    body.addView(power,
        landscape ? new LinearLayout.LayoutParams(0, dp(260), 6)
                  : new LinearLayout.LayoutParams(-1, dp(Math.max(220, getResources().getConfiguration().screenHeightDp * .50f))));
    power.state(Engine.verified, Engine.running);
    power.setOnClickListener(v -> {
      if (Engine.running) {
        requestStop();
        return;
      }
      if (enrollingToken) { toast("Дождитесь подтверждения токена"); return; }
      if (!enrolled()) {
        settings();
        new AlertDialog.Builder(this)
            .setTitle("Добавьте токен")
            .setMessage(
                "Вставьте токен клиента в настройках. Он подходит для всех ваших устройств.")
            .setPositiveButton("Понятно", null)
            .show();
        return;
      }
      prepare("connect");
    });
    LinearLayout bottom = column();
    bottom.setGravity(Gravity.BOTTOM);
    body.addView(bottom,
        landscape ? new LinearLayout.LayoutParams(0, -2, 4)
                  : new LinearLayout.LayoutParams(-1, -2));
    TextView word = title(bottom, "СВЯЗЬ В ВАШЕМ РИТМЕ", 11);
    word.setLetterSpacing(.16f);
    word.setTextColor(ACCENT);
    billingBanner = column();
    billingBanner.setPadding(dp(16), dp(12), dp(16), dp(12));
    billingBanner.setVisibility(View.GONE);
    LinearLayout.LayoutParams bannerLp = new LinearLayout.LayoutParams(-1, -2);
    bannerLp.bottomMargin = dp(12);
    bottom.addView(billingBanner, bannerLp);
    billingBannerTitle = new TextView(this);
    billingBannerTitle.setTextSize(14);
    billingBannerTitle.setTypeface(Typeface.create("sans-serif-medium", Typeface.BOLD));
    billingBanner.addView(billingBannerTitle);
    billingBannerBody = new TextView(this);
    billingBannerBody.setTextSize(12);
    billingBannerBody.setTextColor(INK);
    LinearLayout.LayoutParams bannerBodyLp = new LinearLayout.LayoutParams(-1, -2);
    bannerBodyLp.topMargin = dp(4);
    billingBanner.addView(billingBannerBody, bannerBodyLp);
    LinearLayout card = column();
    card.setPadding(dp(20), dp(18), dp(20), dp(18));
    card.setBackground(shape(CARD, 22));
    bottom.addView(card, new LinearLayout.LayoutParams(-1, -2));
    title(card, "СОСТОЯНИЕ СОЕДИНЕНИЯ", 11).setTextColor(MUTED);
    status = title(card, Engine.status, 19);
    status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    billingCard = column();
    billingCard.setPadding(dp(18), dp(14), dp(18), dp(14));
    billingCard.setBackground(shape(CARD, 14));
    LinearLayout.LayoutParams billingLp = new LinearLayout.LayoutParams(-1, -2);
    billingLp.topMargin = dp(12);
    bottom.addView(billingCard, billingLp);
    LinearLayout billingHeader = new LinearLayout(this);
    billingHeader.setGravity(Gravity.CENTER_VERTICAL);
    TextView billingLabel = new TextView(this);
    billingLabel.setText("ТАРИФ И КАЛЕНДАРЬ");
    billingLabel.setTextSize(11);
    billingLabel.setTextColor(MUTED);
    billingHeader.addView(billingLabel, new LinearLayout.LayoutParams(0, -2, 1));
    billingRefreshBtn = new Button(this);
    billingRefreshBtn.setText("Обновить");
    billingRefreshBtn.setAllCaps(false);
    billingRefreshBtn.setTextSize(12);
    billingRefreshBtn.setTextColor(INK);
    billingRefreshBtn.setBackground(shape(0xff29202b, 8));
    billingRefreshBtn.setMinHeight(0);
    billingRefreshBtn.setMinWidth(0);
    billingRefreshBtn.setPadding(dp(12), dp(4), dp(12), dp(4));
    billingRefreshBtn.setOnClickListener(v -> refreshBillingAsync(true));
    billingHeader.addView(billingRefreshBtn, new LinearLayout.LayoutParams(-2, dp(34)));
    billingCard.addView(billingHeader);
    billingSummaryView = new TextView(this);
    billingSummaryView.setTextSize(15);
    billingSummaryView.setTypeface(Typeface.create("sans-serif-medium", 0));
    billingSummaryView.setTextColor(INK);
    LinearLayout.LayoutParams sumLp = new LinearLayout.LayoutParams(-1, -2);
    sumLp.topMargin = dp(6);
    billingCard.addView(billingSummaryView, sumLp);
    billingDatesView = new TextView(this);
    billingDatesView.setTextSize(12);
    billingDatesView.setTextColor(MUTED);
    LinearLayout.LayoutParams datesLp = new LinearLayout.LayoutParams(-1, -2);
    datesLp.topMargin = dp(4);
    billingCard.addView(billingDatesView, datesLp);
    TextView billingOpenHint = new TextView(this);
    billingOpenHint.setText("Открыть календарь ›");
    billingOpenHint.setTextSize(12);
    billingOpenHint.setTextColor(ACCENT);
    LinearLayout.LayoutParams openLp = new LinearLayout.LayoutParams(-1, -2);
    openLp.topMargin = dp(6);
    billingCard.addView(billingOpenHint, openLp);
    billingCard.setOnClickListener(v -> showBillingCalendarDialog());
    LinearLayout exclCard = column();
    exclCard.setPadding(dp(18), dp(14), dp(18), dp(14));
    exclCard.setBackground(shape(CARD, 14));
    LinearLayout.LayoutParams exclLp = new LinearLayout.LayoutParams(-1, -2);
    exclLp.topMargin = dp(12);
    bottom.addView(exclCard, exclLp);
    LinearLayout exclRow = new LinearLayout(this);
    exclRow.setGravity(Gravity.CENTER_VERTICAL);
    LinearLayout exclText = column();
    TextView exclTitle = new TextView(this);
    exclTitle.setText("Исключения (в обход VPN)");
    exclTitle.setTextSize(15);
    exclTitle.setTypeface(Typeface.create("sans-serif-medium", 0));
    exclTitle.setTextColor(INK);
    exclText.addView(exclTitle);
    exclusionsSummaryView = new TextView(this);
    exclusionsSummaryView.setText(ExclusionPolicy.shortSummary(ExclusionPolicy.load(this)));
    exclusionsSummaryView.setTextSize(12);
    exclusionsSummaryView.setTextColor(MUTED);
    exclText.addView(exclusionsSummaryView);
    exclRow.addView(exclText, new LinearLayout.LayoutParams(0, -2, 1));
    TextView chevron = new TextView(this);
    chevron.setText("›");
    chevron.setTextSize(24);
    chevron.setTextColor(ACCENT);
    exclRow.addView(chevron);
    exclCard.addView(exclRow);
    exclCard.setOnClickListener(v -> exclusions("home"));
    boolean debuggable = (getApplicationInfo().flags & android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0;
    title(bottom, (debuggable ? "Тестовая версия · " : "EvgeniumVPN · ") + version(), 12).setTextColor(MUTED);
    updateBillingViews();
  }
  private String formatBillingDates(Credentials.Billing b) {
    if ("infinite".equals(b.tariff))
      return "Без ограничения по датам";
    List<String> parts = new ArrayList<>();
    if (!b.paidUntil.isEmpty())
      parts.add("Оплачено до: " + b.paidUntil);
    if (!b.graceUntil.isEmpty())
      parts.add("Льготный месяц до: " + b.graceUntil);
    if (parts.isEmpty() && !b.nextPaymentDate.isEmpty())
      parts.add("Следующая оплата: " + b.nextPaymentDate);
    return parts.isEmpty() ? ("Статус: " + b.status) : String.join(" · ", parts);
  }
  private void updateBillingViews() {
    if (isDestroyed() || isFinishing())
      return;
    Credentials.Billing b = Credentials.cachedBilling(this);
    boolean hasData = b != null;
    BillingPolicy.BannerKind kind = hasData
        ? BillingPolicy.resolveBanner(true, b.accessEnabled, b.vpnAllowed, b.unpaidNotice)
        : BillingPolicy.BannerKind.NONE;
    if (billingBanner != null && billingBannerTitle != null && billingBannerBody != null) {
      if (kind == BillingPolicy.BannerKind.NONE) {
        billingBanner.setVisibility(View.GONE);
      } else {
        billingBanner.setVisibility(View.VISIBLE);
        if (kind == BillingPolicy.BannerKind.WARNING_UNPAID) {
          GradientDrawable bg = shape(0xff382c16, 12);
          bg.setStroke(dp(1), 0xff9a7024);
          billingBanner.setBackground(bg);
          billingBannerTitle.setTextColor(0xffffd782);
        } else {
          GradientDrawable bg = shape(DANGER_BG, 12);
          bg.setStroke(dp(1), 0xff8c394d);
          billingBanner.setBackground(bg);
          billingBannerTitle.setTextColor(DANGER_INK);
        }
        textIfChanged(billingBannerTitle, BillingPolicy.bannerTitle(kind));
        textIfChanged(billingBannerBody,
            BillingPolicy.bannerBody(kind, b.unpaidText, b.graceUntil, b.paidUntil));
      }
    }
    if (billingRefreshBtn != null) {
      billingRefreshBtn.setEnabled(!billingRefreshing && enrolled());
      textIfChanged(billingRefreshBtn, billingRefreshing ? "Обновляю…" : "Обновить");
      billingRefreshBtn.setAlpha(billingRefreshBtn.isEnabled() ? 1f : .5f);
    }
    if (billingSummaryView != null && billingDatesView != null) {
      if (!enrolled()) {
        textIfChanged(billingSummaryView, "Подключите токен в настройках");
        textIfChanged(billingDatesView, "После подтверждения токена появится тариф и календарь");
      } else if (!hasData) {
        textIfChanged(billingSummaryView, billingRefreshing ? "Загружаю тариф…" : "Данные тарифа не загружены");
        textIfChanged(billingDatesView,
            billingError.isEmpty() ? "Нажмите «Обновить» для загрузки данных" : billingError);
      } else {
        String label = BillingPolicy.tariffLabel(b.tariff, b.tariffLabel);
        String rem = BillingPolicy.formatRemainingDays(b.tariff, b.remainingDays);
        textIfChanged(billingSummaryView,
            "∞".equals(rem) ? (label + " · ∞") : (label + " · Осталось: " + rem));
        textIfChanged(billingDatesView, formatBillingDates(b));
      }
    }
  }
  private void refreshBillingAsync(boolean force) {
    if (isDestroyed() || isFinishing() || !enrolled()) {
      updateBillingViews();
      return;
    }
    long now = SystemClock.elapsedRealtime();
    if (!force && (now - lastBillingRefreshAt) < BILLING_AUTO_COOLDOWN_MS)
      return;
    if (billingRefreshing) {
      if (force)
        billingPendingForce = true;
      return;
    }
    billingRefreshing = true;
    billingError = "";
    updateBillingViews();
    final Context appCtx = getApplicationContext();
    String expectedId = "";
    try {
      expectedId = Credentials.profile(appCtx).optString("identity", "");
    } catch (Exception ignored) {
    }
    final String capturedIdentity = expectedId;
    try {
      billingExecutor.execute(() -> {
        String err = "";
        try {
          Credentials.billing(appCtx, true);
        } catch (Exception e) {
          String msg = e.getMessage() == null ? "" : e.getMessage();
          if ("bootstrap_rejected".equals(msg) || "HTTP_401".equals(msg)
              || "HTTP_403".equals(msg) || "billing_rejected".equals(msg)) {
            err = "Устройство отклонено сервером. Проверьте токен в настройках.";
          } else {
            err = "Не удалось обновить статус тарифа";
          }
        } finally {
          final String finalErr = err;
          ui.post(() -> {
            billingRefreshing = false;
            lastBillingRefreshAt = SystemClock.elapsedRealtime();
            if (isDestroyed() || isFinishing())
              return;
            String currentIdentity = "";
            try {
              currentIdentity = Credentials.profile(appCtx).optString("identity", "");
            } catch (Exception ignored) {
            }
            if (capturedIdentity.isEmpty() || capturedIdentity.equals(currentIdentity)) {
              billingError = finalErr;
            }
            updateBillingViews();
            if (force && !finalErr.isEmpty() && Credentials.cachedBilling(HomeActivity.this) != null) {
              toast(finalErr);
            }
            if (billingPendingForce) {
              billingPendingForce = false;
              refreshBillingAsync(true);
            }
          });
        }
      });
    } catch (java.util.concurrent.RejectedExecutionException ignored) {
      billingRefreshing = false;
    }
  }
  private View makeLegendItem(String label, int fillColor, int strokeColor) {
    LinearLayout item = new LinearLayout(this);
    item.setGravity(Gravity.CENTER_VERTICAL);
    View dot = new View(this);
    GradientDrawable d = new GradientDrawable();
    d.setColor(fillColor);
    d.setCornerRadius(dp(4));
    d.setStroke(dp(1), strokeColor);
    dot.setBackground(d);
    LinearLayout.LayoutParams dlp = new LinearLayout.LayoutParams(dp(12), dp(12));
    dlp.rightMargin = dp(5);
    item.addView(dot, dlp);
    TextView tv = new TextView(this);
    tv.setText(label);
    tv.setTextSize(11);
    tv.setTextColor(MUTED);
    item.addView(tv);
    return item;
  }
  private void showBillingCalendarDialog() {
    if (isDestroyed() || isFinishing())
      return;
    if (billingDialog != null && billingDialog.isShowing()) {
      billingDialog.dismiss();
      billingDialog = null;
    }
    Credentials.Billing b = Credentials.cachedBilling(this);
    int year = b != null ? b.calendarYear : 0;
    int month = b != null ? b.calendarMonth : 0;
    String tariff = b != null ? b.tariff : "";
    String todayIso = b != null ? b.today : "";
    String timezone = b != null ? b.timezone : "Europe/Moscow";
    Map<String, String> stateMap = new HashMap<>();
    if (b != null) {
      for (Credentials.CalendarDay day : b.calendarDays) {
        stateMap.put(day.date, day.state);
      }
    }
    List<BillingPolicy.CalendarCell> cells =
        BillingPolicy.buildMonthCells(year, month, tariff, todayIso, timezone, stateMap);
    int offset = BillingPolicy.firstDayOffsetMondayZero(year, month, timezone);

    ScrollView scroll = new ScrollView(this);
    LinearLayout content = column();
    content.setPadding(dp(18), dp(12), dp(18), dp(10));
    scroll.addView(content);

    TextView monthTitle = new TextView(this);
    monthTitle.setText(BillingPolicy.monthTitleRu(year, month, timezone));
    monthTitle.setTextSize(18);
    monthTitle.setTypeface(Typeface.create("sans-serif-medium", Typeface.BOLD));
    monthTitle.setTextColor(INK);
    content.addView(monthTitle);

    TextView summary = new TextView(this);
    summary.setTextSize(13);
    summary.setTextColor(MUTED);
    if (b == null) {
      summary.setText("Данные календаря не загружены — показана сетка по умолчанию");
    } else {
      String label = BillingPolicy.tariffLabel(b.tariff, b.tariffLabel);
      String rem = BillingPolicy.formatRemainingDays(b.tariff, b.remainingDays);
      summary.setText(label + ("∞".equals(rem) ? " · ∞" : (" · Осталось: " + rem))
          + "\n" + formatBillingDates(b));
    }
    LinearLayout.LayoutParams sumLp = new LinearLayout.LayoutParams(-1, -2);
    sumLp.topMargin = dp(4);
    sumLp.bottomMargin = dp(12);
    content.addView(summary, sumLp);

    String[] weekdays = {"Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"};
    LinearLayout weekHeader = new LinearLayout(this);
    for (String wd : weekdays) {
      TextView wtv = new TextView(this);
      wtv.setText(wd);
      wtv.setTextSize(12);
      wtv.setTextColor(MUTED);
      wtv.setGravity(Gravity.CENTER);
      weekHeader.addView(wtv, new LinearLayout.LayoutParams(0, -2, 1));
    }
    LinearLayout.LayoutParams whLp = new LinearLayout.LayoutParams(-1, -2);
    whLp.bottomMargin = dp(6);
    content.addView(weekHeader, whLp);

    int totalSlots = offset + cells.size();
    int rows = (totalSlots + 6) / 7;
    for (int r = 0; r < rows; r++) {
      LinearLayout row = new LinearLayout(this);
      for (int c = 0; c < 7; c++) {
        int slot = r * 7 + c;
        int idx = slot - offset;
        LinearLayout.LayoutParams clp = new LinearLayout.LayoutParams(0, dp(38), 1);
        clp.setMargins(dp(2), dp(2), dp(2), dp(2));
        if (idx < 0 || idx >= cells.size()) {
          View spacer = new View(this);
          row.addView(spacer, clp);
          continue;
        }
        BillingPolicy.CalendarCell cell = cells.get(idx);
        TextView dayView = new TextView(this);
        dayView.setText(String.valueOf(cell.day));
        dayView.setTextSize(13);
        dayView.setGravity(Gravity.CENTER);
        int fillColor;
        int strokeColor;
        int textColor;
        if ("paid".equals(cell.state) || "infinite".equals(cell.state)) {
          fillColor = 0xff1c4030;
          strokeColor = 0xff2f7d58;
          textColor = 0xffb8f2d4;
        } else if ("grace".equals(cell.state)) {
          fillColor = 0xff4a3614;
          strokeColor = 0xffb88628;
          textColor = 0xffffdf8e;
        } else {
          fillColor = 0xff1b171f;
          strokeColor = 0xff382c36;
          textColor = MUTED;
        }
        GradientDrawable cellBg = new GradientDrawable();
        cellBg.setColor(fillColor);
        cellBg.setCornerRadius(dp(6));
        if (cell.isToday) {
          cellBg.setStroke(dp(2), ACCENT);
          dayView.setTypeface(Typeface.DEFAULT_BOLD);
        } else {
          cellBg.setStroke(dp(1), strokeColor);
        }
        dayView.setBackground(cellBg);
        dayView.setTextColor(textColor);
        row.addView(dayView, clp);
      }
      content.addView(row, new LinearLayout.LayoutParams(-1, -2));
    }

    LinearLayout legend = column();
    LinearLayout.LayoutParams legLp = new LinearLayout.LayoutParams(-1, -2);
    legLp.topMargin = dp(12);
    content.addView(legend, legLp);
    LinearLayout legRow1 = new LinearLayout(this);
    legRow1.addView(makeLegendItem("Оплачено", 0xff1c4030, 0xff2f7d58), new LinearLayout.LayoutParams(0, -2, 1));
    legRow1.addView(makeLegendItem("Просрочка", 0xff4a3614, 0xffb88628), new LinearLayout.LayoutParams(0, -2, 1));
    legend.addView(legRow1, new LinearLayout.LayoutParams(-1, -2));
    LinearLayout legRow2 = new LinearLayout(this);
    legRow2.addView(makeLegendItem("Неактивно", 0xff1b171f, 0xff382c36), new LinearLayout.LayoutParams(0, -2, 1));
    legRow2.addView(makeLegendItem("Сегодня", BG, ACCENT), new LinearLayout.LayoutParams(0, -2, 1));
    LinearLayout.LayoutParams lr2Lp = new LinearLayout.LayoutParams(-1, -2);
    lr2Lp.topMargin = dp(6);
    legend.addView(legRow2, lr2Lp);

    billingDialog = new AlertDialog.Builder(this)
        .setTitle("Тариф и календарь")
        .setView(scroll)
        .setNeutralButton("Обновить", (d, w) -> refreshBillingAsync(true))
        .setPositiveButton("Закрыть", null)
        .create();
    billingDialog.show();
  }
  private void requestStop() {
    if (!Engine.running) return;
    if (Protection.lockdown(this)) {
      new AlertDialog.Builder(this).setTitle("Отключить VPN?")
        .setMessage("Android блокирует соединения без VPN. После отключения интернет останется заблокирован до подключения VPN или отключения блокировки в системных настройках.")
        .setNegativeButton("Остаться", null)
        .setPositiveButton("Отключить", (d,w) -> command("stop")).show();
    } else command("stop");
  }
  private void notificationAction(Intent intent) {
    if (intent == null) return;
    if (org.strongswan.android.ui.VpnProfileControlActivity.DISCONNECT.equals(intent.getAction())) {
      intent.setAction(null); requestStop();
    }
  }
  private void widgetAction(Intent intent) {
    if (intent == null) return;
    String action = intent.getStringExtra("widget-action");
    if (action == null) return;
    intent.removeExtra("widget-action");
    if ("connect".equals(action) && !Engine.running && !enrollingToken && enrolled()) {
      prepare("connect");
    }
  }
  private LinearLayout content(String name) {
    LinearLayout root = frame(name);
    ScrollView scroll = new ScrollView(this);
    scroll.setFillViewport(true);
    LinearLayout c = column();
    c.setPadding(0, dp(20), 0, dp(12));
    scroll.addView(c);
    root.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));
    return c;
  }
  private void settings() {
    page = "settings";
    LinearLayout c = content("Настройки");
    title(c, "ВАШЕ УСТРОЙСТВО", 12).setTextColor(MUTED);
    String name = "Устройство ещё не зарегистрировано";
    try {
      name = Credentials.profile(this).optString("device_name", "Устройство");
    } catch (Exception ignored) {
    }
    deviceName = title(c, name, 22);
    button(c, "Изменить имя устройства", this::rename).setEnabled(enrolled());
    title(c, "Токен клиента", 18);
    editingToken = !enrolled();
    LinearLayout tokenRow = new LinearLayout(this);
    tokenRow.setGravity(Gravity.CENTER_VERTICAL);
    token = new EditText(this);
    token.setSingleLine(true);
    token.setTextSize(14);
    token.setTextColor(INK);
    token.setHintTextColor(MUTED);
    token.setHint(editingToken ? "Введите токен" : "Токен подтверждён");
    token.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS
        | InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD);
    token.setFilters(new android.text.InputFilter[] {new android.text.InputFilter.LengthFilter(256)});
    token.setSaveEnabled(false);
    token.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
    token.setEnabled(editingToken);
    token.setPadding(dp(12), dp(8), dp(12), dp(8));
    token.setBackground(shape(CARD, 8));
    tokenRow.addView(token, new LinearLayout.LayoutParams(0, dp(54), 1));
    tokenAction = button(tokenRow, editingToken ? "Подтвердить" : "Изменить", () -> {
      if (enrollingToken)
        return;
      if (Engine.running || DiagnosticReports.sending) {
        toast("Сначала отключите VPN и дождитесь отправки отчёта"); return;
      }
      if (editingToken) {
        enroll();
        return;
      }
      try {
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        token.setText(Credentials.token(this));
        editingToken = true;
        token.setEnabled(true);
        tokenAction.setText("Подтвердить");
        token.requestFocus();
        token.setSelection(token.length());
      } catch (Exception e) {
        editingToken = true;
        token.setText("");
        token.setHint("Введите токен");
        token.setEnabled(true);
        tokenAction.setText("Подтвердить");
        token.requestFocus();
        toast("Сохранённый токен недоступен. Вставьте его заново.");
      }
    });
    tokenAction.setTextSize(13);
    tokenAction.setSingleLine(true);
    tokenAction.setPadding(dp(10), 0, dp(10), 0);
    LinearLayout.LayoutParams actionParams = new LinearLayout.LayoutParams(-2, dp(54));
    actionParams.leftMargin = dp(8);
    tokenAction.setLayoutParams(actionParams);
    c.addView(tokenRow, new LinearLayout.LayoutParams(-1, dp(54)));
    title(c, "Маршрут", 18);
    title(c, "Автоматический режим один раз измеряет все маршруты. Каждое включение начинает с первого места; при сбое пробуется следующий. Маршруты не исключаются.", 13).setTextColor(MUTED);
    if (route.getParent() != null)
      ((android.view.ViewGroup) route.getParent()).removeView(route);
    c.addView(route, new LinearLayout.LayoutParams(-1, dp(54)));
    button(c, "Повторить замер маршрутов", () -> confirmTests(false));
    button(c, "Результаты проверки маршрутов", () -> textDialog("Порядок маршрутов", results()));
    title(c, "ИСКЛЮЧЕНИЯ ИЗ VPN", 12).setTextColor(MUTED);
    button(c, "Приложения и IP в обход VPN", () -> exclusions("settings"));
    exclusionsSummaryView = title(c, ExclusionPolicy.shortSummary(ExclusionPolicy.load(this)), 13);
    exclusionsSummaryView.setTextColor(MUTED);
    button(c, "Настройки прокси.", this::proxiesSettings);
    proxiesSummaryView = title(c, ProxyVault.shortSummary(ProxyVault.cached(this)), 13);
    proxiesSummaryView.setTextColor(MUTED);
    button(c, "Добавить виджет на рабочий стол", () -> {
      if (VpnWidget.requestPin(this)) {
        toast("Подтвердите добавление виджета на рабочем столе");
      } else {
        new AlertDialog.Builder(this)
            .setTitle("Виджет EvgeniumVPN")
            .setMessage("Удерживайте пустое место на главном экране → «Виджеты» → «EvgeniumVPN». "
                + "Виджет растягивается от 1×1 до любого размера и включает VPN в одно нажатие.")
            .setPositiveButton("Понятно", null)
            .show();
      }
    });
    title(c, "ПОМОЧЬ УЛУЧШИТЬ VPN", 12).setTextColor(MUTED);
    button(c, "Открыть живую заявку", () -> {
      if (!enrolled()) { toast("Сначала подтвердите токен VPN"); return; }
      if (liveSupport != null) liveSupport.dismiss();
      liveSupport = new LiveSupport(this);
      liveSupport.open();
    });
    runDiagnostic = button(c, "Полная диагностика", () -> {
      if (Engine.working() || DiagnosticReports.sending)
        return;
      if (DiagnosticReports.pendingUpload(this))
        DiagnosticReports.send(this);
      else
        confirmTests(true);
    });
    diagnosticStatus = title(c, DiagnosticReports.summary(this), 13);
    diagnosticStatus.setTextColor(MUTED);
    protectionStatus = title(c, Protection.summary(this), 13);
    protectionStatus.setTextColor(ACCENT);
    button(c, "Разрешить работу в фоне", () -> {
      android.os.PowerManager pm = getSystemService(android.os.PowerManager.class);
      if (pm.isIgnoringBatteryOptimizations(getPackageName())) { toast("Ограничение батареи уже снято"); return; }
      try { startActivity(new Intent(android.provider.Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS,
          android.net.Uri.parse("package:"+getPackageName()))); }
      catch(Exception e) { startActivity(new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
          android.net.Uri.parse("package:"+getPackageName()))); }
    });
    button(c, "Системная защита VPN",
        () -> startActivity(new Intent("android.settings.VPN_SETTINGS")));
    title(c,
        "Для защиты при остановке приложения Android включите постоянный VPN и блокировку "
            + "соединений без VPN в системных настройках.",
        13)
        .setTextColor(MUTED);
    updateAction = button(c, AppUpdates.status, this::showUpdateChannelDialog);
    if ((getApplicationInfo().flags & android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0)
      button(c, "Перенести токен в релизную версию", this::exportReleaseToken);
    title(c, "EvgeniumVPN " + version() + " · strongSwan · GPLv2+", 12).setTextColor(MUTED);
  }
  private void showUpdateChannelDialog() {
    if (AppUpdates.busy.get()) return;
    String[] labels = {
        UpdatePolicy.channelLabel(UpdatePolicy.CHANNEL_STABLE) + " (stable)",
        UpdatePolicy.channelLabel(UpdatePolicy.CHANNEL_EXPERIMENTAL) + " (experimental)"
    };
    new AlertDialog.Builder(this)
        .setTitle("Канал обновлений")
        .setItems(labels, (d, which) -> AppUpdates.check(this,
            which == 1 ? UpdatePolicy.CHANNEL_EXPERIMENTAL : UpdatePolicy.CHANNEL_STABLE))
        .setNegativeButton("Отмена", null)
        .show();
  }
  private void exportReleaseToken() {
    try {
      android.content.pm.PackageInfo target = getPackageManager().getPackageInfo(UpdatePolicy.PACKAGE, AppUpdates.flags());
      if (!UpdatePolicy.SIGNER.equals(AppUpdates.signer(target))) throw new SecurityException();
      new AlertDialog.Builder(this).setTitle("Перенести доступ?")
        .setMessage("Токен будет передан установленной релизной версии EvgeniumVPN на этом телефоне. Затем подтвердите его там.")
        .setNegativeButton("Отмена", null).setPositiveButton("Перенести", (d,w) -> {
          try {
            startActivity(new Intent().setClassName(UpdatePolicy.PACKAGE, HomeActivity.class.getName())
              .putExtra("import-token", Credentials.token(this)));
          } catch(Exception e) { toast("Не удалось перенести токен"); }
        }).show();
    } catch(Exception e) { toast("Сначала установите подписанную релизную версию"); }
  }
  private void importReleaseToken(Intent intent) {
    if (!UpdatePolicy.PACKAGE.equals(getPackageName()) || intent == null) return;
    String value = intent.getStringExtra("import-token");
    intent.removeExtra("import-token");
    if (value == null || !value.matches("EVN1-[A-Za-z0-9_-]{43}")) return;
    if (enrolled() || Engine.running) { toast("Доступ уже настроен"); return; }
    new AlertDialog.Builder(this).setTitle("Перенести доступ из лабораторной версии?")
      .setMessage("Этот телефон зарегистрируется как новое устройство вашего пользователя.")
      .setNegativeButton("Отмена", null).setPositiveButton("Подтвердить", (d,w) -> {
        settings(); token.setText(value); enroll();
      }).show();
  }
  private void confirmTests(boolean diagnostic) {
    if (enrollingToken || Engine.working() || DiagnosticReports.sending) { toast("Дождитесь завершения текущей операции"); return; }
    if (!enrolled()) {
      toast("Сначала подтвердите токен в настройках");
      return;
    }
    new AlertDialog.Builder(this)
        .setTitle(diagnostic ? "Проверить и отправить отчёт?" : "Перепроверить маршруты?")
        .setMessage("Проверка займёт примерно 2–7 минут и обновит порядок маршрутов. Во время переключений "
            + "возможны паузы связи. Расход — около 80 МБ, при повторах больше."
            + (diagnostic ? "\n\nПосле проверки автоматически отправим модель и версию Android, "
                        + "результаты скорости, DNS и пакетных проб, задержки, события VPN и "
                          + "технические счётчики. Сервер свяжет "
                        + "отчёт "
                        + "с сертификатом устройства. Токены, ключи, содержимое трафика и история "
                        + "посещений не передаются."
                          : ""))
        .setNegativeButton("Отмена", null)
        .setPositiveButton(diagnostic ? "Проверить и отправить" : "Начать",
            (d, w) -> prepare(diagnostic ? "diagnose-send" : "rank"))
        .show();
  }

  private void enroll() {
    if (DiagnosticReports.sending) { toast("Дождитесь отправки отчёта"); return; }
    if (Engine.running) {
      toast("Сначала отключите VPN");
      return;
    }
    if (enrollingToken)
      return;
    final EditText field = token;
    final String value;
    try { value = UserInput.token(field.getText().toString()); }
    catch (IllegalArgumentException e) { field.requestFocus(); field.setError(e.getMessage()); return; }
    final boolean hadAccess = enrolled();
    enrollingToken = true;
    tokenAction.setEnabled(false);
    tokenAction.setText("Проверяю…");
    field.setEnabled(false);
    new Thread(() -> {
      try {
        Credentials.enroll(getApplicationContext(), value);
        enrollmentMessage = "Токен подтверждён";
      } catch (Exception e) {
        android.util.Log.w("Evgenium", "enrollment_failed_" + e.getClass().getSimpleName());
        enrollmentMessage = describeEnrollError(e)
            + (hadAccess ? " Предыдущий доступ сохранён." : "");
      } finally {
        enrollingToken = false;
        enrollmentRevision++;
      }
    }).start();
  }
  private static String describeEnrollError(Exception e) {
    String msg = e.getMessage() == null ? "" : e.getMessage();
    if ("enrollment_rejected".equals(msg) || "bootstrap_rejected".equals(msg)
        || "HTTP_401".equals(msg) || "HTTP_403".equals(msg))
      return "Токен отклонён сервером. Проверьте правильность токена.";
    if (e instanceof java.net.SocketTimeoutException)
      return "Превышено время ожидания сервера при проверке токена. Проверьте подключение.";
    if (e instanceof java.net.UnknownHostException || e instanceof java.net.ConnectException
        || e instanceof javax.net.ssl.SSLException || e instanceof IOException)
      return "Не удалось связаться с сервером регистрации. Проверьте подключение к интернету.";
    return "Не удалось подтвердить токен. Проверьте токен и подключение.";
  }
  private void rename() {
    if (enrollingToken) { toast("Дождитесь подтверждения токена"); return; }
    EditText field = new EditText(this);
    field.setSingleLine(true);
    field.setText(deviceName.getText());
    field.setFilters(new android.text.InputFilter[] {new android.text.InputFilter.LengthFilter(128)});
    AlertDialog dialog = new AlertDialog.Builder(this)
        .setTitle("Имя устройства")
        .setView(field)
        .setNegativeButton("Отмена", null)
        .setPositiveButton("Сохранить", null).create();
    dialog.setOnShowListener(ignored -> dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
      final String name;
      try { name = UserInput.name(field.getText().toString()); }
      catch (IllegalArgumentException e) { field.requestFocus(); field.setError(e.getMessage()); return; }
      dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(false);
      new Thread(() -> {
        try {
          String value = Credentials.rename(getApplicationContext(), name);
          runOnUiThread(() -> {
            if (isDestroyed() || isFinishing()) return;
            if (deviceName != null) deviceName.setText(value);
            dialog.dismiss(); toast("Имя сохранено");
          });
        } catch (Exception e) {
          runOnUiThread(() -> {
            if (isDestroyed() || isFinishing()) return;
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(true);
            field.setError("Не удалось сохранить. Проверьте соединение и повторите.");
          });
        }
      }).start();
    }));
    dialog.show();
  }
  private String version() {
    try {
      return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
    } catch (Exception e) {
      return "alpha";
    }
  }
  private void toast(String s) {
    Toast.makeText(this, s, Toast.LENGTH_LONG).show();
  }
  private void textDialog(String name, String text) {
    ScrollView scroll = new ScrollView(this);
    TextView view = new TextView(this);
    view.setText(text);
    view.setTextIsSelectable(true);
    view.setPadding(dp(20), dp(12), dp(20), dp(12));
    scroll.addView(view);
    new AlertDialog.Builder(this)
        .setTitle(name)
        .setView(scroll)
        .setPositiveButton("Закрыть", null)
        .show();
  }
  private TextView title(LinearLayout root, String s, int size) {
    TextView t = new TextView(this);
    t.setText(s);
    t.setTextSize(size);
    t.setTextColor(INK);
    t.setPadding(0, dp(10), 0, dp(10));
    root.addView(t);
    return t;
  }
  private Button button(LinearLayout root, String s, Runnable action) {
    Button b = new Button(this);
    b.setText(s);
    b.setTextSize(15);
    b.setAllCaps(false);
    b.setTextColor(INK);
    b.setBackground(shape(CARD, 14));
    b.setMinHeight(dp(52));
    b.setPadding(dp(16), dp(12), dp(16), dp(12));
    b.setGravity(Gravity.CENTER_VERTICAL | Gravity.START);
    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
    lp.topMargin = dp(10);
    root.addView(b, lp);
    b.setOnClickListener(v -> action.run());
    return b;
  }
  private void prepare(String cmd) {
    if (permissionPending || enrollingToken) return;
    pending = cmd;
    Intent permission = VpnService.prepare(this);
    if (permission != null) {
      permissionPending = true;
      startActivityForResult(permission, 1);
    } else
      command(cmd);
  }
  private void command(String cmd) {
    getPreferences(0).edit().putInt("selected-route", route.getSelectedItemPosition() - 1).apply();
    startForegroundService(new Intent(this, Engine.class)
            .putExtra("command", cmd)
            .putExtra("route-list-schema",2).putExtra("route", route.getSelectedItemPosition() - 1));
  }
  @Override
  protected void onActivityResult(int request, int result, Intent data) {
    super.onActivityResult(request, result, data);
    if (request == 1) {
      permissionPending = false;
      if (result == RESULT_OK) command(pending);
      else toast("Разрешение VPN не выдано. Нажмите включение ещё раз и разрешите подключение.");
    }
  }
  @Override
  protected void onSaveInstanceState(Bundle state) {
    state.putString("page", page);
    state.putInt("enrollment-revision", observedEnrollment);
    state.putString("pending", pending);
    state.putBoolean("permission-pending", permissionPending);
    state.putString("exclusions-return", exclusionsReturnPage);
    state.putInt("exclusions-tab", exclusionsTab);
    state.putBoolean("show-base-exclusions", showBaseExclusions);
    state.putBoolean("show-system-apps", showSystemApps);
    state.putString("app-search-query", appSearchQuery);
    super.onSaveInstanceState(state);
  }
  @Override
  public void onBackPressed() { navigateBack(); }
  private void navigateBack() {
    if ("exclusions".equals(page)) {
      applyExclusionsNow(true);
      if ("settings".equals(exclusionsReturnPage)) settings();
      else home();
    } else if ("proxies".equals(page)) {
      applyExclusionsNow(true);
      settings();
    } else if (!"home".equals(page)) home();
    else finish(); // leaving the screen does not stop the VPN service
  }

  private String combinedExclusionsFingerprint(ExclusionPolicy.State policy) {
    ExclusionPolicy.State excl = policy == null ? ExclusionPolicy.State.defaults() : policy;
    ProxyPolicy.State proxies = ProxyVault.cached(this);
    String pxFp = proxies == null ? ProxyPolicy.State.defaults().fingerprint() : proxies.fingerprint();
    return excl.fingerprint() + "|p=" + pxFp;
  }

  private boolean exclusionsDirty(ExclusionPolicy.State policy) {
    return Engine.running
        && !Engine.appliedExclusions.isEmpty()
        && !Engine.appliedExclusions.equals(combinedExclusionsFingerprint(policy));
  }

  private void applyExclusionsNow(boolean silentIfClean) {
    ExclusionPolicy.State policy = ExclusionPolicy.load(this);
    if (!exclusionsDirty(policy)) {
      if (!silentIfClean) toast("Исключения уже применены");
      return;
    }
    if (Engine.working()) {
      toast("Новые исключения применятся после завершения текущей операции");
      return;
    }
    toast("Применяю обновлённые исключения…");
    command("apply-exclusions");
  }

  private void saveExclusions(ExclusionPolicy.State next, boolean rerenderFull) {
    try {
      ExclusionPolicy.save(this, next);
      if (rerenderFull) {
        exclusions(exclusionsReturnPage);
      } else {
        updateApplyExclusionsBanner(next);
        renderAppPicker(next);
      }
    } catch (Exception e) {
      toast("Не удалось сохранить исключения");
    }
  }

  private void updateApplyExclusionsBanner(ExclusionPolicy.State policy) {
    if (applyExclusionsButton != null) {
      boolean dirty = exclusionsDirty(policy);
      applyExclusionsButton.setVisibility(dirty ? View.VISIBLE : View.GONE);
      applyExclusionsButton.setEnabled(dirty && !Engine.working());
      applyExclusionsButton.setAlpha(applyExclusionsButton.isEnabled() ? 1f : .5f);
    }
  }

  private void exclusions(String returnTo) {
    exclusionsReturnPage = returnTo == null ? "home" : returnTo;
    page = "exclusions";
    ExclusionPolicy.State policy = ExclusionPolicy.load(this);
    LinearLayout c = content("Исключения");

    TextView intro = title(c,
        "Выбранные приложения и IP-адреса идут через стандартный интернет в обход VPN. "
            + "Оба списка работают одновременно; остальной трафик защищён VPN.",
        13);
    intro.setTextColor(MUTED);

    if (Protection.lockdown(this)) {
      LinearLayout warn = column();
      warn.setPadding(dp(14), dp(12), dp(14), dp(12));
      warn.setBackground(shape(DANGER_BG, 10));
      TextView wt = new TextView(this);
      wt.setText("Включена системная блокировка соединений без VPN: Android может блокировать "
          + "прямой доступ исключённых приложений и адресов.");
      wt.setTextSize(13);
      wt.setTextColor(DANGER_INK);
      warn.addView(wt);
      LinearLayout.LayoutParams wlp = new LinearLayout.LayoutParams(-1, -2);
      wlp.topMargin = dp(6);
      c.addView(warn, wlp);
    }

    applyExclusionsButton = new Button(this);
    applyExclusionsButton.setText("Применить изменения к VPN");
    applyExclusionsButton.setTextSize(15);
    applyExclusionsButton.setAllCaps(false);
    applyExclusionsButton.setTypeface(Typeface.create("sans-serif-medium", 0));
    applyExclusionsButton.setTextColor(ACCENT_INK);
    applyExclusionsButton.setBackground(shape(ACCENT, 12));
    applyExclusionsButton.setMinHeight(dp(50));
    applyExclusionsButton.setPadding(dp(16), dp(10), dp(16), dp(10));
    LinearLayout.LayoutParams applyLp = new LinearLayout.LayoutParams(-1, -2);
    applyLp.topMargin = dp(10);
    c.addView(applyExclusionsButton, applyLp);
    applyExclusionsButton.setOnClickListener(v -> {
      applyExclusionsNow(false);
      exclusions(exclusionsReturnPage);
    });
    updateApplyExclusionsBanner(policy);

    // 2-tab selector: Applications | IP & Subnets
    LinearLayout tabs = new LinearLayout(this);
    LinearLayout.LayoutParams tabsLp = new LinearLayout.LayoutParams(-1, -2);
    tabsLp.topMargin = dp(14);
    tabsLp.bottomMargin = dp(6);
    c.addView(tabs, tabsLp);

    Button appsTab = tabButton(
        "Приложения (" + policy.applications.size() + ")", exclusionsTab == 0, () -> {
          if (exclusionsTab != 0) {
            exclusionsTab = 0;
            exclusions(exclusionsReturnPage);
          }
        });
    LinearLayout.LayoutParams leftTab = new LinearLayout.LayoutParams(0, dp(46), 1);
    leftTab.rightMargin = dp(6);
    tabs.addView(appsTab, leftTab);

    Button netsTab = tabButton(
        "IP и подсети (" + policy.networks.size() + ")", exclusionsTab == 1, () -> {
          if (exclusionsTab != 1) {
            exclusionsTab = 1;
            exclusions(exclusionsReturnPage);
          }
        });
    LinearLayout.LayoutParams rightTab = new LinearLayout.LayoutParams(0, dp(46), 1);
    rightTab.leftMargin = dp(6);
    tabs.addView(netsTab, rightTab);

    if (exclusionsTab == 0) {
      renderApplicationsTab(c, policy);
    } else {
      renderNetworksTab(c, policy);
    }
  }

  private Button tabButton(String label, boolean active, Runnable onClick) {
    Button b = new Button(this);
    b.setText(label);
    b.setTextSize(13);
    b.setAllCaps(false);
    b.setSingleLine(true);
    b.setEllipsize(android.text.TextUtils.TruncateAt.END);
    b.setTypeface(Typeface.create("sans-serif-medium", 0));
    b.setTextColor(active ? ACCENT_INK : INK);
    b.setBackground(shape(active ? ACCENT : CARD, 10));
    b.setPadding(dp(8), 0, dp(8), 0);
    b.setOnClickListener(v -> onClick.run());
    return b;
  }

  private void renderApplicationsTab(LinearLayout c, ExclusionPolicy.State policy) {
    title(c, "ВАШИ ИСКЛЮЧЕНИЯ", 12).setTextColor(MUTED);
    if (policy.applications.isEmpty()) {
      TextView empty = title(c, "Ваших исключений пока нет", 14);
      empty.setTextColor(MUTED);
    } else {
      PackageManager pm = getPackageManager();
      ProxyPolicy.State proxyState = ProxyVault.load(this);
      for (String pkg : policy.applications) {
        String appLabel = pkg;
        Drawable icon = null;
        try {
          ApplicationInfo ai = pm.getApplicationInfo(pkg, 0);
          CharSequence cs = pm.getApplicationLabel(ai);
          if (cs != null && cs.length() > 0) appLabel = cs.toString();
          icon = pm.getApplicationIcon(ai);
        } catch (Exception ignored) {
        }
        String routeValue = policy.routeForApplication(pkg);
        addExcludedAppRow(c, appLabel, pkg, icon, routeValue, proxyState, () ->
            saveExclusions(ExclusionPolicy.load(this).removeApplication(pkg), true));
      }
    }

    addBaseExclusionsSection(c, policy, ExclusionPolicy.BASE_APPLICATIONS, Collections.emptyList());

    title(c, "ВЫБРАТЬ ПРИЛОЖЕНИЕ", 12).setTextColor(MUTED);
    EditText search = new EditText(this);
    search.setSingleLine(true);
    search.setTextSize(14);
    search.setTextColor(INK);
    search.setHintTextColor(MUTED);
    search.setHint("Поиск по названию или пакету");
    search.setText(appSearchQuery);
    search.setPadding(dp(12), dp(10), dp(12), dp(10));
    search.setBackground(shape(CARD, 8));
    c.addView(search, new LinearLayout.LayoutParams(-1, dp(48)));
    search.addTextChangedListener(new TextWatcher() {
      public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
      public void onTextChanged(CharSequence s, int start, int before, int count) {}
      public void afterTextChanged(Editable s) {
        appSearchQuery = s == null ? "" : s.toString();
        renderAppPicker(ExclusionPolicy.load(HomeActivity.this));
      }
    });

    LinearLayout toolsRow = new LinearLayout(this);
    toolsRow.setGravity(Gravity.CENTER_VERTICAL);
    LinearLayout.LayoutParams toolsLp = new LinearLayout.LayoutParams(-1, -2);
    toolsLp.topMargin = dp(8);
    c.addView(toolsRow, toolsLp);

    Switch sysSwitch = new Switch(this);
    sysSwitch.setText("Системные приложения");
    sysSwitch.setTextColor(MUTED);
    sysSwitch.setTextSize(13);
    sysSwitch.setChecked(showSystemApps);
    sysSwitch.setOnCheckedChangeListener((btn, checked) -> {
      showSystemApps = checked;
      renderAppPicker(ExclusionPolicy.load(this));
    });
    toolsRow.addView(sysSwitch, new LinearLayout.LayoutParams(0, -2, 1));

    Button manualPkg = new Button(this);
    manualPkg.setText("+ Пакет");
    manualPkg.setAllCaps(false);
    manualPkg.setTextSize(13);
    manualPkg.setTextColor(INK);
    manualPkg.setBackground(shape(CARD, 8));
    manualPkg.setPadding(dp(12), dp(6), dp(12), dp(6));
    manualPkg.setOnClickListener(v -> promptAddPackage());
    toolsRow.addView(manualPkg, new LinearLayout.LayoutParams(-2, dp(40)));

    appPickerContainer = column();
    LinearLayout.LayoutParams pickerLp = new LinearLayout.LayoutParams(-1, -2);
    pickerLp.topMargin = dp(8);
    c.addView(appPickerContainer, pickerLp);

    renderAppPicker(policy);
    loadInstalledAppsIfNeeded();
  }

  private void renderNetworksTab(LinearLayout c, ExclusionPolicy.State policy) {
    TextView hint = title(c,
        "Добавьте IPv4-адрес или подсеть (например 77.88.8.8 или 192.168.1.0/24). "
            + "Подключения к ним пойдут напрямую, даже у приложений внутри VPN.",
        13);
    hint.setTextColor(MUTED);

    LinearLayout inputRow = new LinearLayout(this);
    inputRow.setGravity(Gravity.CENTER_VERTICAL);
    EditText ipField = new EditText(this);
    ipField.setSingleLine(true);
    ipField.setTextSize(14);
    ipField.setTextColor(INK);
    ipField.setHintTextColor(MUTED);
    ipField.setHint("77.88.8.8 или 192.168.1.0/24");
    ipField.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
    ipField.setPadding(dp(12), dp(8), dp(12), dp(8));
    ipField.setBackground(shape(CARD, 8));
    inputRow.addView(ipField, new LinearLayout.LayoutParams(0, dp(52), 1));

    Button addBtn = new Button(this);
    addBtn.setText("Добавить");
    addBtn.setAllCaps(false);
    addBtn.setTextSize(14);
    addBtn.setTypeface(Typeface.create("sans-serif-medium", 0));
    addBtn.setTextColor(ACCENT_INK);
    addBtn.setBackground(shape(ACCENT, 10));
    addBtn.setPadding(dp(14), 0, dp(14), 0);
    LinearLayout.LayoutParams addLp = new LinearLayout.LayoutParams(-2, dp(52));
    addLp.leftMargin = dp(8);
    inputRow.addView(addBtn, addLp);
    addBtn.setOnClickListener(v -> {
      try {
        ExclusionPolicy.State next = ExclusionPolicy.load(this).addNetwork(ipField.getText().toString());
        saveExclusions(next, true);
      } catch (IllegalArgumentException e) {
        ipField.requestFocus();
        ipField.setError(e.getMessage());
      }
    });
    c.addView(inputRow, new LinearLayout.LayoutParams(-1, dp(52)));

    title(c, "ВАШИ ИСКЛЮЧЕНИЯ", 12).setTextColor(MUTED);
    if (policy.networks.isEmpty()) {
      TextView empty = title(c, "Ваших исключений пока нет", 14);
      empty.setTextColor(MUTED);
    } else {
      for (String cidr : policy.networks) {
        LinearLayout row = new LinearLayout(this);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setPadding(dp(14), dp(10), dp(12), dp(10));
        row.setBackground(shape(CARD, 10));
        TextView label = new TextView(this);
        label.setText(cidr);
        label.setTextSize(15);
        label.setTypeface(Typeface.MONOSPACE);
        label.setTextColor(INK);
        row.addView(label, new LinearLayout.LayoutParams(0, -2, 1));
        Button del = smallDangerButton("Удалить", () ->
            saveExclusions(ExclusionPolicy.load(this).removeNetwork(cidr), true));
        row.addView(del, new LinearLayout.LayoutParams(-2, dp(38)));
        LinearLayout.LayoutParams rlp = new LinearLayout.LayoutParams(-1, -2);
        rlp.topMargin = dp(8);
        c.addView(row, rlp);
      }
    }

    List<String> currentLan = NetworkAccess.localSubnets(this, NetworkAccess.select(this));
    addBaseExclusionsSection(c, policy, ExclusionPolicy.BASE_NETWORKS, currentLan);
  }

  private void addBaseExclusionsSection(
      LinearLayout parent,
      ExclusionPolicy.State policy,
      List<ExclusionPolicy.BaseRule> rules,
      List<String> currentLan) {
    LinearLayout toggleCard = new LinearLayout(this);
    toggleCard.setGravity(Gravity.CENTER_VERTICAL);
    toggleCard.setPadding(dp(14), dp(10), dp(14), dp(10));
    toggleCard.setBackground(shape(CARD, 10));
    LinearLayout.LayoutParams tlp = new LinearLayout.LayoutParams(-1, -2);
    tlp.topMargin = dp(16);
    parent.addView(toggleCard, tlp);

    Switch showSwitch = new Switch(this);
    showSwitch.setText("Отобразить базовые исключения");
    showSwitch.setTextSize(14);
    showSwitch.setTextColor(INK);
    showSwitch.setChecked(showBaseExclusions);
    toggleCard.addView(showSwitch, new LinearLayout.LayoutParams(-1, -2));

    LinearLayout baseBox = column();
    baseBox.setVisibility(showBaseExclusions ? View.VISIBLE : View.GONE);
    parent.addView(baseBox, new LinearLayout.LayoutParams(-1, -2));

    showSwitch.setOnCheckedChangeListener((btn, checked) -> {
      showBaseExclusions = checked;
      baseBox.setVisibility(checked ? View.VISIBLE : View.GONE);
    });

    for (ExclusionPolicy.BaseRule rule : rules) {
      LinearLayout row = new LinearLayout(this);
      row.setGravity(Gravity.CENTER_VERTICAL);
      row.setPadding(dp(14), dp(10), dp(12), dp(10));
      row.setBackground(shape(CARD, 10));

      LinearLayout textCol = column();
      TextView lbl = new TextView(this);
      lbl.setText(rule.label);
      lbl.setTextSize(14);
      lbl.setTextColor(INK);
      textCol.addView(lbl);

      String detailText = rule.detail;
      if (ExclusionPolicy.BASE_NET_LAN.equals(rule.key) && currentLan != null && !currentLan.isEmpty()) {
        detailText = "Текущая локальная сеть: " + String.join(", ", currentLan);
      }
      TextView sub = new TextView(this);
      sub.setText(detailText);
      sub.setTextSize(12);
      sub.setTextColor(MUTED);
      textCol.addView(sub);

      row.addView(textCol, new LinearLayout.LayoutParams(0, -2, 1));

      Switch ruleSwitch = new Switch(this);
      ruleSwitch.setChecked(policy.isBaseEnabled(rule.key));
      ruleSwitch.setOnCheckedChangeListener((btn, enabled) -> {
        ExclusionPolicy.State next = ExclusionPolicy.load(this).setBaseEnabled(rule.key, enabled);
        saveExclusions(next, false);
      });
      LinearLayout.LayoutParams slp = new LinearLayout.LayoutParams(-2, -2);
      slp.leftMargin = dp(8);
      row.addView(ruleSwitch, slp);

      LinearLayout.LayoutParams rlp = new LinearLayout.LayoutParams(-1, -2);
      rlp.topMargin = dp(8);
      baseBox.addView(row, rlp);
    }

    TextView note = title(baseBox,
        "Вы можете выключить любое базовое правило. Скрытие списка не меняет его состояние.",
        12);
    note.setTextColor(MUTED);
  }

  private void proxiesSettings() {
    page = "proxies";
    LinearLayout c = content("Настройки прокси.");

    TextView intro = title(c,
        "Добавляйте именованные прокси (SOCKS5 или HTTP/HTTPS) и назначайте их отдельным "
            + "приложениям через кнопку EXTRA в исключениях.",
        13);
    intro.setTextColor(MUTED);

    applyExclusionsButton = new Button(this);
    applyExclusionsButton.setText("Применить изменения к VPN");
    applyExclusionsButton.setTextSize(15);
    applyExclusionsButton.setAllCaps(false);
    applyExclusionsButton.setTypeface(Typeface.create("sans-serif-medium", 0));
    applyExclusionsButton.setTextColor(ACCENT_INK);
    applyExclusionsButton.setBackground(shape(ACCENT, 12));
    applyExclusionsButton.setMinHeight(dp(50));
    applyExclusionsButton.setPadding(dp(16), dp(10), dp(16), dp(10));
    LinearLayout.LayoutParams applyLp = new LinearLayout.LayoutParams(-1, -2);
    applyLp.topMargin = dp(8);
    c.addView(applyExclusionsButton, applyLp);
    applyExclusionsButton.setOnClickListener(v -> {
      applyExclusionsNow(false);
      proxiesSettings();
    });
    updateApplyExclusionsBanner(ExclusionPolicy.load(this));

    Button addProxyBtn = new Button(this);
    addProxyBtn.setText("+ Добавить прокси");
    addProxyBtn.setTextSize(15);
    addProxyBtn.setAllCaps(false);
    addProxyBtn.setTypeface(Typeface.create("sans-serif-medium", 0));
    addProxyBtn.setTextColor(ACCENT_INK);
    addProxyBtn.setBackground(shape(ACCENT, 12));
    addProxyBtn.setMinHeight(dp(50));
    addProxyBtn.setPadding(dp(16), dp(10), dp(16), dp(10));
    LinearLayout.LayoutParams addProxyLp = new LinearLayout.LayoutParams(-1, -2);
    addProxyLp.topMargin = dp(10);
    c.addView(addProxyBtn, addProxyLp);
    addProxyBtn.setOnClickListener(v -> showProxyDialog(null));

    title(c, "СОХРАНЁННЫЕ ПРОКСИ", 12).setTextColor(MUTED);
    ProxyPolicy.State proxyState = ProxyVault.load(this);
    if (proxyState.proxies.isEmpty()) {
      TextView empty = title(c, "Сохранённых прокси пока нет", 14);
      empty.setTextColor(MUTED);
      return;
    }

    for (ProxyPolicy.ProxyEntry entry : proxyState.proxies) {
      LinearLayout card = column();
      card.setPadding(dp(14), dp(12), dp(14), dp(12));
      card.setBackground(shape(CARD, 10));

      TextView nameView = new TextView(this);
      nameView.setText(entry.name);
      nameView.setTextSize(15);
      nameView.setTypeface(Typeface.create("sans-serif-medium", 0));
      nameView.setTextColor(INK);
      nameView.setSingleLine(true);
      nameView.setEllipsize(android.text.TextUtils.TruncateAt.END);
      card.addView(nameView);

      String subtitle = entry.protocolLabel() + " · " + entry.host + ":" + entry.port
          + (entry.hasCredentials() ? " (с авторизацией)" : "");
      TextView subView = new TextView(this);
      subView.setText(subtitle);
      subView.setTextSize(12);
      subView.setTextColor(MUTED);
      LinearLayout.LayoutParams slp = new LinearLayout.LayoutParams(-1, -2);
      slp.topMargin = dp(4);
      card.addView(subView, slp);

      LinearLayout actions = new LinearLayout(this);
      actions.setGravity(Gravity.CENTER_VERTICAL);
      LinearLayout.LayoutParams alp = new LinearLayout.LayoutParams(-1, -2);
      alp.topMargin = dp(10);
      Button editBtn = smallNeutralButton("Изменить", () -> showProxyDialog(entry));
      actions.addView(editBtn, new LinearLayout.LayoutParams(-2, dp(36)));
      Button delBtn = smallDangerButton("Удалить", () -> confirmDeleteProxy(entry));
      LinearLayout.LayoutParams dlp = new LinearLayout.LayoutParams(-2, dp(36));
      dlp.leftMargin = dp(8);
      actions.addView(delBtn, dlp);
      card.addView(actions, alp);

      LinearLayout.LayoutParams clp = new LinearLayout.LayoutParams(-1, -2);
      clp.topMargin = dp(8);
      c.addView(card, clp);
    }
  }

  private void styleDialogField(EditText field, String hint) {
    field.setSingleLine(true);
    field.setTextSize(14);
    field.setTextColor(INK);
    field.setHintTextColor(MUTED);
    field.setHint(hint);
    field.setPadding(dp(12), dp(8), dp(12), dp(8));
    field.setBackground(shape(CARD, 8));
  }

  private void addDialogLabel(LinearLayout parent, String text) {
    TextView lbl = new TextView(this);
    lbl.setText(text);
    lbl.setTextSize(12);
    lbl.setTextColor(MUTED);
    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
    lp.topMargin = dp(10);
    lp.bottomMargin = dp(4);
    parent.addView(lbl, lp);
  }

  private void showProxyDialog(ProxyPolicy.ProxyEntry existing) {
    if (isDestroyed() || isFinishing()) return;
    if (proxyDialog != null && proxyDialog.isShowing()) {
      proxyDialog.dismiss();
      proxyDialog = null;
    }

    ScrollView scroll = new ScrollView(this);
    LinearLayout content = column();
    content.setPadding(dp(18), dp(8), dp(18), dp(10));
    scroll.addView(content);

    addDialogLabel(content, "Название");
    EditText nameField = new EditText(this);
    styleDialogField(nameField, "Мой прокси");
    nameField.setFilters(new android.text.InputFilter[] {
        new android.text.InputFilter.LengthFilter(ProxyPolicy.MAX_NAME_CP)});
    content.addView(nameField, new LinearLayout.LayoutParams(-1, -2));

    addDialogLabel(content, "Протокол");
    final String[] selectedProtocol = {
        existing != null ? existing.protocol : ProxyPolicy.PROTOCOL_SOCKS5};
    final boolean[] useTls = {existing != null && existing.useTls};

    LinearLayout protoRow = new LinearLayout(this);
    Button socksBtn = new Button(this);
    socksBtn.setText("SOCKS5");
    socksBtn.setAllCaps(false);
    socksBtn.setTextSize(13);
    socksBtn.setTypeface(Typeface.create("sans-serif-medium", 0));
    socksBtn.setMinHeight(0);
    socksBtn.setMinWidth(0);
    LinearLayout.LayoutParams sblp = new LinearLayout.LayoutParams(0, dp(42), 1);
    sblp.rightMargin = dp(6);
    protoRow.addView(socksBtn, sblp);

    Button httpBtn = new Button(this);
    httpBtn.setText("HTTP/HTTPS");
    httpBtn.setAllCaps(false);
    httpBtn.setTextSize(13);
    httpBtn.setTypeface(Typeface.create("sans-serif-medium", 0));
    httpBtn.setMinHeight(0);
    httpBtn.setMinWidth(0);
    LinearLayout.LayoutParams hblp = new LinearLayout.LayoutParams(0, dp(42), 1);
    hblp.leftMargin = dp(6);
    protoRow.addView(httpBtn, hblp);
    content.addView(protoRow, new LinearLayout.LayoutParams(-1, -2));

    Switch tlsSwitch = new Switch(this);
    tlsSwitch.setText("Шифровать соединение с прокси (TLS)");
    tlsSwitch.setTextSize(13);
    tlsSwitch.setTextColor(INK);
    tlsSwitch.setChecked(useTls[0]);
    LinearLayout.LayoutParams tlsLp = new LinearLayout.LayoutParams(-1, -2);
    tlsLp.topMargin = dp(8);
    content.addView(tlsSwitch, tlsLp);

    Runnable syncProtocolUi = () -> {
      boolean isSocks = ProxyPolicy.PROTOCOL_SOCKS5.equals(selectedProtocol[0]);
      socksBtn.setTextColor(isSocks ? ACCENT_INK : INK);
      socksBtn.setBackground(shape(isSocks ? ACCENT : CARD, 8));
      httpBtn.setTextColor(!isSocks ? ACCENT_INK : INK);
      httpBtn.setBackground(shape(!isSocks ? ACCENT : CARD, 8));
      tlsSwitch.setVisibility(isSocks ? View.GONE : View.VISIBLE);
    };
    socksBtn.setOnClickListener(v -> {
      selectedProtocol[0] = ProxyPolicy.PROTOCOL_SOCKS5;
      useTls[0] = false;
      tlsSwitch.setChecked(false);
      syncProtocolUi.run();
    });
    httpBtn.setOnClickListener(v -> {
      selectedProtocol[0] = ProxyPolicy.PROTOCOL_HTTP_HTTPS;
      syncProtocolUi.run();
    });
    tlsSwitch.setOnCheckedChangeListener((btn, checked) -> useTls[0] = checked);
    syncProtocolUi.run();

    addDialogLabel(content, "Адрес (IP или домен)");
    EditText hostField = new EditText(this);
    styleDialogField(hostField, "191.102.136.112");
    hostField.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
    hostField.setFilters(new android.text.InputFilter[] {
        new android.text.InputFilter.LengthFilter(ProxyPolicy.MAX_HOST_LEN)});
    content.addView(hostField, new LinearLayout.LayoutParams(-1, -2));

    addDialogLabel(content, "Порт");
    EditText portField = new EditText(this);
    styleDialogField(portField, "8000");
    portField.setInputType(InputType.TYPE_CLASS_NUMBER);
    portField.setFilters(new android.text.InputFilter[] {new android.text.InputFilter.LengthFilter(5)});
    content.addView(portField, new LinearLayout.LayoutParams(-1, -2));

    addDialogLabel(content, "Логин (опционально)");
    EditText userField = new EditText(this);
    styleDialogField(userField, "Логин");
    userField.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
    userField.setSaveEnabled(false);
    userField.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
    content.addView(userField, new LinearLayout.LayoutParams(-1, -2));

    addDialogLabel(content, "Пароль (опционально)");
    LinearLayout passRow = new LinearLayout(this);
    passRow.setGravity(Gravity.CENTER_VERTICAL);
    EditText passField = new EditText(this);
    styleDialogField(passField, "Пароль");
    final boolean[] showPassword = {false};
    passField.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
    passField.setTypeface(Typeface.create("sans-serif", 0));
    passField.setSaveEnabled(false);
    passField.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
    passRow.addView(passField, new LinearLayout.LayoutParams(0, -2, 1));

    Button togglePassBtn = new Button(this);
    togglePassBtn.setText("Показать");
    togglePassBtn.setAllCaps(false);
    togglePassBtn.setTextSize(12);
    togglePassBtn.setTextColor(INK);
    togglePassBtn.setBackground(shape(0xff29202b, 8));
    togglePassBtn.setMinWidth(0);
    togglePassBtn.setMinHeight(0);
    togglePassBtn.setSingleLine(true);
    togglePassBtn.setPadding(dp(10), 0, dp(10), 0);
    togglePassBtn.setOnClickListener(v -> {
      showPassword[0] = !showPassword[0];
      passField.setInputType(InputType.TYPE_CLASS_TEXT
          | (showPassword[0]
              ? InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD
              : InputType.TYPE_TEXT_VARIATION_PASSWORD));
      passField.setTypeface(Typeface.create("sans-serif", 0));
      passField.setSelection(passField.length());
      togglePassBtn.setText(showPassword[0] ? "Скрыть" : "Показать");
    });
    LinearLayout.LayoutParams tplp = new LinearLayout.LayoutParams(-2, dp(42));
    tplp.leftMargin = dp(8);
    passRow.addView(togglePassBtn, tplp);
    content.addView(passRow, new LinearLayout.LayoutParams(-1, -2));

    if (existing != null) {
      nameField.setText(existing.name);
      hostField.setText(existing.host);
      portField.setText(String.valueOf(existing.port));
      userField.setText(existing.username);
      passField.setText(existing.password);
    }

    AlertDialog dialog = new AlertDialog.Builder(this)
        .setTitle(existing == null ? "Добавить прокси" : "Изменить прокси")
        .setView(scroll)
        .setNegativeButton("Отмена", null)
        .setPositiveButton("Сохранить", null)
        .create();
    dialog.setOnShowListener(ignored -> dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
      nameField.setError(null);
      hostField.setError(null);
      portField.setError(null);
      userField.setError(null);
      passField.setError(null);

      final String validName;
      try {
        validName = ProxyPolicy.normalizeName(nameField.getText().toString());
      } catch (IllegalArgumentException e) {
        nameField.requestFocus();
        nameField.setError(e.getMessage());
        return;
      }

      final String validProtocol = ProxyPolicy.normalizeProtocol(selectedProtocol[0]);
      final boolean validTls = ProxyPolicy.PROTOCOL_HTTP_HTTPS.equals(validProtocol) && useTls[0];

      final String validHost;
      try {
        validHost = ProxyPolicy.normalizeHost(hostField.getText().toString());
      } catch (IllegalArgumentException e) {
        hostField.requestFocus();
        hostField.setError(e.getMessage());
        return;
      }

      final int validPort;
      try {
        String rawPort = portField.getText().toString().trim();
        if (rawPort.isEmpty()) {
          throw new IllegalArgumentException("Укажите порт от 1 до 65535.");
        }
        validPort = ProxyPolicy.normalizePort(Integer.parseInt(rawPort));
      } catch (IllegalArgumentException e) {
        portField.requestFocus();
        portField.setError("Порт должен быть от 1 до 65535.");
        return;
      }

      final String validUser;
      try {
        validUser = ProxyPolicy.normalizeUsername(userField.getText().toString());
      } catch (IllegalArgumentException e) {
        userField.requestFocus();
        userField.setError(e.getMessage());
        return;
      }

      final String validPass;
      try {
        validPass = ProxyPolicy.normalizePassword(passField.getText().toString());
      } catch (IllegalArgumentException e) {
        passField.requestFocus();
        passField.setError(e.getMessage());
        return;
      }

      ProxyPolicy.ProxyEntry entry = existing == null
          ? ProxyPolicy.ProxyEntry.create(
              validName, validProtocol, validTls, validHost, validPort, validUser, validPass)
          : new ProxyPolicy.ProxyEntry(
              existing.id, validName, validProtocol, validTls, validHost, validPort, validUser, validPass);

      final ProxyPolicy.State nextState;
      try {
        nextState = ProxyVault.load(this).upsert(entry);
      } catch (IllegalArgumentException e) {
        nameField.requestFocus();
        nameField.setError(e.getMessage());
        return;
      }

      try {
        ProxyVault.save(this, nextState);
      } catch (Exception e) {
        toast("Не удалось сохранить прокси");
        return;
      }

      dialog.dismiss();
      if (proxyDialog == dialog) proxyDialog = null;
      proxiesSettings();
      toast("Прокси сохранён");
    }));
    proxyDialog = dialog;
    dialog.show();
  }

  private void confirmDeleteProxy(ProxyPolicy.ProxyEntry entry) {
    if (isDestroyed() || isFinishing()) return;
    if (proxyDialog != null && proxyDialog.isShowing()) {
      proxyDialog.dismiss();
      proxyDialog = null;
    }
    ExclusionPolicy.State excl = ExclusionPolicy.load(this);
    int usedCount = 0;
    for (String assignedProxyId : excl.proxyAssignedApps().values()) {
      if (entry.id.equals(assignedProxyId)) {
        usedCount++;
      }
    }
    final int refs = usedCount;
    String msg = refs > 0
        ? "Прокси используется в приложениях (" + refs
            + "). После удаления они перейдут на «Через основной ВПН.»"
        : "Удалить прокси «" + entry.name + "»?";

    AlertDialog dialog = new AlertDialog.Builder(this)
        .setTitle("Удалить прокси?")
        .setMessage(msg)
        .setNegativeButton("Отмена", null)
        .setPositiveButton("Удалить", (d, w) -> {
          try {
            ProxyPolicy.State nextProxies = ProxyVault.load(this).removeById(entry.id);
            ProxyVault.save(this, nextProxies);
            if (refs > 0) {
              ExclusionPolicy.State nextExcl = ExclusionPolicy.load(this).clearProxyReferences(entry.id);
              ExclusionPolicy.save(this, nextExcl);
            }
            if (Engine.running) {
              applyExclusionsNow(true);
            }
            proxiesSettings();
            toast("Прокси удалён");
          } catch (Exception e) {
            toast("Не удалось удалить прокси");
          }
        })
        .create();
    proxyDialog = dialog;
    dialog.show();
  }

  private void showAppRouteDialog(String pkg, String appLabel) {
    if (isDestroyed() || isFinishing()) return;
    if (routeDialog != null && routeDialog.isShowing()) {
      routeDialog.dismiss();
      routeDialog = null;
    }

    ExclusionPolicy.State policy = ExclusionPolicy.load(this);
    ProxyPolicy.State proxyState = ProxyVault.load(this);
    String rawRoute = policy.routeForApplication(pkg);
    String effectiveRoute = rawRoute;
    if (rawRoute != null && rawRoute.startsWith(ExclusionPolicy.ROUTE_PROXY_PREFIX)) {
      String pid = rawRoute.substring(ExclusionPolicy.ROUTE_PROXY_PREFIX.length());
      if (proxyState.findById(pid) == null) {
        effectiveRoute = ExclusionPolicy.ROUTE_MAIN_VPN;
      }
    }

    ScrollView scroll = new ScrollView(this);
    LinearLayout content = column();
    content.setPadding(dp(16), dp(8), dp(16), dp(10));
    scroll.addView(content);

    final AlertDialog[] holder = new AlertDialog[1];
    final String activeRoute = effectiveRoute;

    addRouteChoiceRow(
        content,
        "Через основной ВПН.",
        "Весь трафик приложения идёт через основной VPN",
        ExclusionPolicy.ROUTE_MAIN_VPN.equals(activeRoute),
        () -> {
          ExclusionPolicy.State next =
              ExclusionPolicy.load(this).setApplicationRoute(pkg, ExclusionPolicy.ROUTE_MAIN_VPN);
          if (holder[0] != null) holder[0].dismiss();
          routeDialog = null;
          saveExclusions(next, true);
        });

    addRouteChoiceRow(
        content,
        "Напрямую (в обход VPN)",
        "Прямой доступ через Wi-Fi или мобильную сеть",
        ExclusionPolicy.ROUTE_DIRECT.equals(activeRoute),
        () -> {
          ExclusionPolicy.State next =
              ExclusionPolicy.load(this).setApplicationRoute(pkg, ExclusionPolicy.ROUTE_DIRECT);
          if (holder[0] != null) holder[0].dismiss();
          routeDialog = null;
          saveExclusions(next, true);
        });

    for (ProxyPolicy.ProxyEntry proxy : proxyState.proxies) {
      final String targetRoute = ExclusionPolicy.ROUTE_PROXY_PREFIX + proxy.id;
      addRouteChoiceRow(
          content,
          proxy.name,
          proxy.protocolLabel() + " · " + proxy.host + ":" + proxy.port,
          targetRoute.equals(activeRoute),
          () -> {
            ExclusionPolicy.State next =
                ExclusionPolicy.load(this).setApplicationRoute(pkg, targetRoute);
            if (holder[0] != null) holder[0].dismiss();
            routeDialog = null;
            saveExclusions(next, true);
          });
    }

    TextView hintView = new TextView(this);
    hintView.setText("Что бы добавить новый прокси зайдите в настройки");
    hintView.setTextSize(12);
    hintView.setTextColor(MUTED);
    LinearLayout.LayoutParams hlp = new LinearLayout.LayoutParams(-1, -2);
    hlp.topMargin = dp(12);
    content.addView(hintView, hlp);

    Button goProxies = new Button(this);
    goProxies.setText("Настройки прокси ›");
    goProxies.setAllCaps(false);
    goProxies.setTextSize(13);
    goProxies.setTextColor(ACCENT);
    goProxies.setBackground(shape(CARD, 8));
    goProxies.setMinHeight(0);
    goProxies.setMinWidth(0);
    goProxies.setPadding(dp(12), dp(8), dp(12), dp(8));
    goProxies.setGravity(Gravity.CENTER_VERTICAL | Gravity.START);
    LinearLayout.LayoutParams gplp = new LinearLayout.LayoutParams(-1, -2);
    gplp.topMargin = dp(8);
    content.addView(goProxies, gplp);
    goProxies.setOnClickListener(v -> {
      if (holder[0] != null) holder[0].dismiss();
      routeDialog = null;
      proxiesSettings();
    });

    AlertDialog dialog = new AlertDialog.Builder(this)
        .setTitle("Маршрут: " + appLabel)
        .setView(scroll)
        .setNegativeButton("Закрыть", null)
        .create();
    holder[0] = dialog;
    routeDialog = dialog;
    dialog.show();
  }

  private void addRouteChoiceRow(
      LinearLayout parent, String label, String detail, boolean selected, Runnable onSelect) {
    LinearLayout row = column();
    row.setPadding(dp(12), dp(10), dp(12), dp(10));
    GradientDrawable bg = shape(selected ? 0xff2f1f29 : CARD, 10);
    if (selected) {
      bg.setStroke(dp(1), ACCENT);
    }
    row.setBackground(bg);

    TextView titleView = new TextView(this);
    titleView.setText((selected ? "● " : "○ ") + label);
    titleView.setTextSize(14);
    titleView.setTypeface(Typeface.create("sans-serif-medium", selected ? Typeface.BOLD : 0));
    titleView.setTextColor(selected ? ACCENT : INK);
    row.addView(titleView);

    if (detail != null && !detail.isEmpty()) {
      TextView subView = new TextView(this);
      subView.setText(detail);
      subView.setTextSize(11);
      subView.setTextColor(MUTED);
      LinearLayout.LayoutParams slp = new LinearLayout.LayoutParams(-1, -2);
      slp.topMargin = dp(2);
      row.addView(subView, slp);
    }

    row.setOnClickListener(v -> onSelect.run());
    LinearLayout.LayoutParams rlp = new LinearLayout.LayoutParams(-1, -2);
    rlp.topMargin = dp(6);
    parent.addView(row, rlp);
  }

  private void addExcludedAppRow(
      LinearLayout parent,
      String label,
      String pkg,
      Drawable icon,
      String routeValue,
      ProxyPolicy.State proxyState,
      Runnable onRemove) {
    LinearLayout row = new LinearLayout(this);
    row.setGravity(Gravity.CENTER_VERTICAL);
    row.setPadding(dp(12), dp(10), dp(12), dp(10));
    row.setBackground(shape(CARD, 10));
    if (icon != null) {
      ImageView iv = new ImageView(this);
      iv.setImageDrawable(icon);
      LinearLayout.LayoutParams ilp = new LinearLayout.LayoutParams(dp(34), dp(34));
      ilp.rightMargin = dp(10);
      row.addView(iv, ilp);
    }
    LinearLayout textCol = column();
    TextView nameView = new TextView(this);
    nameView.setText(label);
    nameView.setTextSize(14);
    nameView.setTextColor(INK);
    nameView.setSingleLine(true);
    nameView.setEllipsize(android.text.TextUtils.TruncateAt.END);
    textCol.addView(nameView);
    TextView pkgView = new TextView(this);
    pkgView.setText(pkg);
    pkgView.setTextSize(11);
    pkgView.setTextColor(MUTED);
    pkgView.setSingleLine(true);
    pkgView.setEllipsize(android.text.TextUtils.TruncateAt.MIDDLE);
    textCol.addView(pkgView);

    String routeText;
    boolean isProxyAssigned = false;
    if (ExclusionPolicy.ROUTE_MAIN_VPN.equals(routeValue)) {
      routeText = "Маршрут: Через основной ВПН.";
    } else if (routeValue != null && routeValue.startsWith(ExclusionPolicy.ROUTE_PROXY_PREFIX)) {
      String pid = routeValue.substring(ExclusionPolicy.ROUTE_PROXY_PREFIX.length());
      ProxyPolicy.ProxyEntry proxy = proxyState == null ? null : proxyState.findById(pid);
      if (proxy != null) {
        routeText = "Маршрут: Прокси «" + proxy.name + "»";
        isProxyAssigned = true;
      } else {
        routeText = "Маршрут: Через основной ВПН.";
      }
    } else {
      routeText = "Маршрут: Напрямую (в обход VPN)";
    }
    TextView routeView = new TextView(this);
    routeView.setText(routeText);
    routeView.setTextSize(11);
    routeView.setTextColor(isProxyAssigned ? ACCENT : MUTED);
    routeView.setSingleLine(true);
    routeView.setEllipsize(android.text.TextUtils.TruncateAt.END);
    textCol.addView(routeView);

    row.addView(textCol, new LinearLayout.LayoutParams(0, -2, 1));
    Button extraBtn = smallNeutralButton("EXTRA", () -> showAppRouteDialog(pkg, label));
    LinearLayout.LayoutParams elp = new LinearLayout.LayoutParams(-2, dp(36));
    elp.leftMargin = dp(6);
    row.addView(extraBtn, elp);
    Button del = smallDangerButton("Удалить", onRemove);
    LinearLayout.LayoutParams dlp = new LinearLayout.LayoutParams(-2, dp(36));
    dlp.leftMargin = dp(6);
    row.addView(del, dlp);
    LinearLayout.LayoutParams rlp = new LinearLayout.LayoutParams(-1, -2);
    rlp.topMargin = dp(8);
    parent.addView(row, rlp);
  }

  private Button smallNeutralButton(String text, Runnable onClick) {
    Button b = new Button(this);
    b.setText(text);
    b.setAllCaps(false);
    b.setTextSize(12);
    b.setTextColor(INK);
    b.setBackground(shape(0xff29202b, 8));
    b.setMinWidth(0);
    b.setMinHeight(0);
    b.setSingleLine(true);
    b.setPadding(dp(10), 0, dp(10), 0);
    b.setOnClickListener(v -> onClick.run());
    return b;
  }

  private Button smallDangerButton(String text, Runnable onClick) {
    Button b = new Button(this);
    b.setText(text);
    b.setAllCaps(false);
    b.setTextSize(12);
    b.setTextColor(DANGER_INK);
    b.setBackground(shape(DANGER_BG, 8));
    b.setMinWidth(0);
    b.setMinHeight(0);
    b.setSingleLine(true);
    b.setPadding(dp(10), 0, dp(10), 0);
    b.setOnClickListener(v -> onClick.run());
    return b;
  }

  private void promptAddPackage() {
    EditText field = new EditText(this);
    field.setSingleLine(true);
    field.setHint("ru.sberbankmobile");
    field.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
    AlertDialog dialog = new AlertDialog.Builder(this)
        .setTitle("Добавить пакет вручную")
        .setMessage("Введите точное имя пакета Android для обхода VPN.")
        .setView(field)
        .setNegativeButton("Отмена", null)
        .setPositiveButton("Добавить", null)
        .create();
    dialog.setOnShowListener(ignored -> dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
      try {
        ExclusionPolicy.State next = ExclusionPolicy.load(this)
            .addApplication(field.getText().toString(), getPackageName());
        dialog.dismiss();
        saveExclusions(next, true);
      } catch (IllegalArgumentException e) {
        field.requestFocus();
        field.setError(e.getMessage());
      }
    }));
    dialog.show();
  }

  private Drawable loadAppIcon(String pkg) {
    if (appIconCache.containsKey(pkg)) return appIconCache.get(pkg);
    Drawable icon = null;
    try {
      icon = getPackageManager().getApplicationIcon(pkg);
    } catch (Exception ignored) {
    }
    if (appIconCache.size() < 160) appIconCache.put(pkg, icon);
    return icon;
  }

  private void loadInstalledAppsIfNeeded() {
    if (installedAppsCache != null || loadingApps) return;
    loadingApps = true;
    final String selfPkg = getPackageName();
    new Thread(() -> {
      Map<String, AppEntry> byPackage = new LinkedHashMap<>();
      try {
        PackageManager pm = getPackageManager();
        Set<String> launchable = new HashSet<>();
        Intent launcherIntent = new Intent(Intent.ACTION_MAIN, null);
        launcherIntent.addCategory(Intent.CATEGORY_LAUNCHER);
        List<ResolveInfo> resolved = pm.queryIntentActivities(launcherIntent, 0);
        for (ResolveInfo ri : resolved) {
          if (ri == null || ri.activityInfo == null || ri.activityInfo.packageName == null) continue;
          String pkg = ri.activityInfo.packageName;
          if (selfPkg.equals(pkg)
              || UpdatePolicy.PACKAGE.equals(pkg)
              || (UpdatePolicy.PACKAGE + ".lab").equals(pkg)) continue;
          launchable.add(pkg);
          if (!byPackage.containsKey(pkg)) {
            String label = pkg;
            try {
              CharSequence cs = ri.loadLabel(pm);
              if (cs != null && cs.length() > 0) label = cs.toString();
            } catch (Exception ignored) {
            }
            ApplicationInfo ai = ri.activityInfo.applicationInfo;
            boolean isSystem = ai != null
                && (ai.flags & ApplicationInfo.FLAG_SYSTEM) != 0
                && (ai.flags & ApplicationInfo.FLAG_UPDATED_SYSTEM_APP) == 0;
            byPackage.put(pkg, new AppEntry(pkg, label, null, true, isSystem));
          }
        }
        // Use flags=0 (no GET_META_DATA) to avoid Binder TransactionTooLargeException on phones with 400+ packages.
        List<ApplicationInfo> apps;
        try {
          apps = pm.getInstalledApplications(0);
        } catch (Exception e) {
          apps = Collections.emptyList();
        }
        for (ApplicationInfo ai : apps) {
          if (ai == null || ai.packageName == null) continue;
          String pkg = ai.packageName;
          if (selfPkg.equals(pkg)
              || UpdatePolicy.PACKAGE.equals(pkg)
              || (UpdatePolicy.PACKAGE + ".lab").equals(pkg)) continue;
          if (byPackage.containsKey(pkg)) continue;
          boolean isLaunchable = launchable.contains(pkg);
          boolean isSystem = (ai.flags & ApplicationInfo.FLAG_SYSTEM) != 0
              && (ai.flags & ApplicationInfo.FLAG_UPDATED_SYSTEM_APP) == 0;
          String label = pkg;
          try {
            CharSequence cs = pm.getApplicationLabel(ai);
            if (cs != null && cs.length() > 0) label = cs.toString();
          } catch (Exception ignored) {
          }
          byPackage.put(pkg, new AppEntry(pkg, label, null, isLaunchable, isSystem));
        }
      } catch (Exception ignored) {
      }
      List<AppEntry> entries = new ArrayList<>(byPackage.values());
      entries.sort((a, b) -> {
        int c = a.label.compareToIgnoreCase(b.label);
        return c != 0 ? c : a.packageName.compareTo(b.packageName);
      });
      installedAppsCache = entries;
      loadingApps = false;
      runOnUiThread(() -> {
        if (!isDestroyed() && !isFinishing() && "exclusions".equals(page) && exclusionsTab == 0) {
          renderAppPicker(ExclusionPolicy.load(HomeActivity.this));
        }
      });
    }, "evgenium-apps").start();
  }

  private void renderAppPicker(ExclusionPolicy.State policy) {
    if (appPickerContainer == null) return;
    appPickerContainer.removeAllViews();
    List<AppEntry> all = installedAppsCache;
    if (all == null) {
      TextView loading = title(appPickerContainer, "Загружаю список приложений…", 13);
      loading.setTextColor(MUTED);
      return;
    }
    String needle = appSearchQuery == null ? "" : appSearchQuery.trim().toLowerCase(Locale.ROOT);
    Set<String> excluded = new HashSet<>(policy.applications);
    int limit = needle.isEmpty() ? 60 : 80;
    int shown = 0;
    int totalMatched = 0;
    for (AppEntry app : all) {
      if (!showSystemApps && !app.launchable) continue;
      if (!needle.isEmpty()
          && !app.label.toLowerCase(Locale.ROOT).contains(needle)
          && !app.packageName.toLowerCase(Locale.ROOT).contains(needle)) continue;
      totalMatched++;
      if (shown >= limit) continue;
      shown++;
      boolean isExcluded = excluded.contains(app.packageName);

      LinearLayout row = new LinearLayout(this);
      row.setGravity(Gravity.CENTER_VERTICAL);
      row.setPadding(dp(12), dp(9), dp(12), dp(9));
      row.setBackground(shape(CARD, 10));
      Drawable rowIcon = app.icon != null ? app.icon : loadAppIcon(app.packageName);
      if (rowIcon != null) {
        ImageView iv = new ImageView(this);
        iv.setImageDrawable(rowIcon);
        LinearLayout.LayoutParams ilp = new LinearLayout.LayoutParams(dp(34), dp(34));
        ilp.rightMargin = dp(10);
        row.addView(iv, ilp);
      }
      LinearLayout textCol = column();
      TextView nameView = new TextView(this);
      nameView.setText(app.label);
      nameView.setTextSize(14);
      nameView.setTextColor(INK);
      nameView.setSingleLine(true);
      nameView.setEllipsize(android.text.TextUtils.TruncateAt.END);
      textCol.addView(nameView);
      TextView pkgView = new TextView(this);
      pkgView.setText(app.packageName);
      pkgView.setTextSize(11);
      pkgView.setTextColor(MUTED);
      pkgView.setSingleLine(true);
      pkgView.setEllipsize(android.text.TextUtils.TruncateAt.MIDDLE);
      textCol.addView(pkgView);
      row.addView(textCol, new LinearLayout.LayoutParams(0, -2, 1));

      Button actionBtn = new Button(this);
      actionBtn.setAllCaps(false);
      actionBtn.setTextSize(12);
      actionBtn.setPadding(dp(12), 0, dp(12), 0);
      if (isExcluded) {
        actionBtn.setText("В обходе ✓");
        actionBtn.setTextColor(ACCENT_INK);
        actionBtn.setBackground(shape(ACCENT, 8));
      } else {
        actionBtn.setText("В обход");
        actionBtn.setTextColor(INK);
        actionBtn.setBackground(shape(0xff29202b, 8));
      }
      actionBtn.setOnClickListener(v -> {
        ExclusionPolicy.State cur = ExclusionPolicy.load(this);
        ExclusionPolicy.State next = cur.applications.contains(app.packageName)
            ? cur.removeApplication(app.packageName)
            : cur.addApplication(app.packageName, getPackageName());
        saveExclusions(next, true);
      });
      LinearLayout.LayoutParams blp = new LinearLayout.LayoutParams(-2, dp(38));
      blp.leftMargin = dp(8);
      row.addView(actionBtn, blp);

      LinearLayout.LayoutParams rlp = new LinearLayout.LayoutParams(-1, -2);
      rlp.topMargin = dp(6);
      appPickerContainer.addView(row, rlp);
    }
    if (totalMatched == 0) {
      TextView none = title(appPickerContainer, "Приложения не найдены", 13);
      none.setTextColor(MUTED);
    } else if (totalMatched > shown) {
      TextView more = title(appPickerContainer,
          "Показано " + shown + " из " + totalMatched + " — уточните поиск, чтобы увидеть остальные.",
          12);
      more.setTextColor(MUTED);
    }
  }
  @Override
  protected void onResume() {
    super.onResume();
    updateBillingViews();
    refreshBillingAsync(false);
    ui.removeCallbacks(refresh);
    ui.post(refresh);
  }
  private LiveSupport liveSupport;
  @Override
  protected void onPause() {
    if (liveSupport != null) { liveSupport.dismiss(); liveSupport = null; }
    if (billingDialog != null) { billingDialog.dismiss(); billingDialog = null; }
    if (proxyDialog != null) { proxyDialog.dismiss(); proxyDialog = null; }
    if (routeDialog != null) { routeDialog.dismiss(); routeDialog = null; }
    ui.removeCallbacks(refresh);
    super.onPause();
  }
  @Override
  protected void onDestroy() {
    if (liveSupport != null) { liveSupport.dismiss(); liveSupport = null; }
    if (billingDialog != null) { billingDialog.dismiss(); billingDialog = null; }
    if (proxyDialog != null) { proxyDialog.dismiss(); proxyDialog = null; }
    if (routeDialog != null) { routeDialog.dismiss(); routeDialog = null; }
    billingExecutor.shutdownNow();
    ui.removeCallbacksAndMessages(null);
    super.onDestroy();
  }
  @Override
  protected void onNewIntent(Intent i) {
    super.onNewIntent(i);
    importReleaseToken(i);
    notificationAction(i);
    widgetAction(i);
    setIntent(i);
    handleDebug(i);
  }
  private String results() {
    StringBuilder out = new StringBuilder();
    for (String kind : new String[] {"wifi", "cellular"})
      try (InputStream in = openFileInput("ranking-" + kind + ".json")) {
        org.json.JSONObject r = new org.json.JSONObject(
            new String(Credentials.read(in, 65536), StandardCharsets.UTF_8));
        out.append(kind.equals("wifi") ? "Wi-Fi" : "Мобильная сеть")
            .append(" · ")
            .append(java.text.DateFormat.getDateTimeInstance().format(
                new java.util.Date(r.getLong("created"))))
            .append("\n");
        if (r.optInt("schema") != 2 || r.optBoolean("provisional", false)) {
          out.append("При первом автоматическом подключении будет составлен новый список.\n\n");
          continue;
        }
        org.json.JSONArray paths = r.getJSONArray("paths");
        for (int j = 0; j < paths.length(); j++) {
          org.json.JSONObject p = paths.getJSONObject(j);
          String id = p.getString("id"), label = id;
          for (int k = 0; k < Engine.IDS.length; k++)
            if (Engine.IDS[k].equals(id))
              label = Engine.LABELS[k];
          out.append(label).append("\n");
          org.json.JSONObject m = p.optJSONObject("metrics");
          if (m != null)
            out.append(String.format(java.util.Locale.ROOT,
                "↓ %.1f · ↑ %.1f Мбит/с · %d мс\nОценка %.2f\n", m.optDouble("down"),
                m.optDouble("up"), m.optLong("latency"), p.optDouble("score")));
          else if (p.has("warning"))
            out.append("Подключение работает; скорость не измерена.\n");
          else
            out.append(UserMessages.connection(p.optString("error"))).append("\n");
          out.append("\n");
        }
      } catch (Exception ignored) {
      }
    return out.length() > 0 ? out.toString() : "Проверок ещё не было.";
  }
  /**
   * Lab automation accepts no secrets in Intents. ADB places a one-use token in app-private
   * storage.
   */
  private void handleDebug(Intent i) {
    if ((getApplicationInfo().flags & android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) == 0)
      return;
    if (i.hasExtra("lab-traffic-power"))
      getSharedPreferences("evgenium", 0)
          .edit()
          .putBoolean("lab-traffic-power", i.getBooleanExtra("lab-traffic-power", true))
          .commit();
    if (i.hasExtra("lab-wake"))
      getSharedPreferences("evgenium", 0)
          .edit()
          .putBoolean("lab-wake", i.getBooleanExtra("lab-wake", false))
          .commit();
    if (i.hasExtra("lab-dials")) {
      int dials = i.getIntExtra("lab-dials", 1);
      if (dials == 1 || dials == 3)
        getSharedPreferences("evgenium", 0).edit().putInt("lab-dials", dials).commit();
    }
    if (i.hasExtra("lab-batch")) {
      int batch = i.getIntExtra("lab-batch", 1);
      if (batch == 1 || batch == 10 || batch == 32)
        getSharedPreferences("evgenium", 0).edit().putInt("lab-batch", batch).commit();
    }
    if (i.hasExtra("lab-age")) {
      int age = i.getIntExtra("lab-age", 500);
      if (age == 500 || age == 1500 || age == 3000)
        getSharedPreferences("evgenium", 0).edit().putInt("lab-age", age).commit();
    }
    if (i.hasExtra("lab-send-buffer")) {
      int buffer = i.getIntExtra("lab-send-buffer", 0);
      if (buffer == 0 || buffer == 1048576 || buffer == 4194304)
        getSharedPreferences("evgenium", 0).edit().putInt("lab-send-buffer", buffer).commit();
    }
    if (i.hasExtra("lab-udp-port")) {
      int port = i.getIntExtra("lab-udp-port", 443);
      if (port == 443 || port == 24570)
        getSharedPreferences("evgenium", 0).edit().putInt("lab-udp-port", port).commit();
    }
    if (i.hasExtra("lab-forward"))
      getSharedPreferences("evgenium", 0)
          .edit()
          .putBoolean("lab-forward", i.getBooleanExtra("lab-forward", false))
          .commit();
    if (i.hasExtra("lab-private-speed"))
      getSharedPreferences("evgenium", 0)
          .edit()
          .putBoolean("lab-private-speed", i.getBooleanExtra("lab-private-speed", false))
          .commit();
    String cmd = i.getStringExtra("lab");
    i.removeExtra("lab"); // Do not repeat an ADB command when Android recreates the screen.
    if (cmd == null)
      return;
    if ("mobile-check".equals(cmd)) {
      CarrierLab.mobileCheck(this);
      return;
    }
    if ("packet-lab".equals(cmd)) {
      CarrierLab.start(this);
      return;
    }
    if ("fault".equals(cmd) || "heartbeat-fault".equals(cmd)) {
      if ("heartbeat-fault".equals(cmd))
        TunnelCarrier.debugHeartbeatFault(this);
      else
        TunnelCarrier.debugFault(this);
      new Thread(() -> {
        try {
          org.json.JSONArray probes = new org.json.JSONArray();
          long end = SystemClock.elapsedRealtime() + 120000;
          while (SystemClock.elapsedRealtime() < end) {
            org.json.JSONObject p =
                new org.json.JSONObject().put("time", System.currentTimeMillis());
            try {
              String ip = ExitProbe.get(this);
              p.put("result", Credentials.EE.equals(ip) ? "estonia" : "UNEXPECTED_EXIT");
            } catch (Exception e) {
              p.put("result", "blocked").put("error", e.getClass().getSimpleName());
            }
            probes.put(p);
            Thread.sleep(1500);
          }
          try (FileOutputStream out = openFileOutput("fault-probes.json", MODE_PRIVATE)) {
            out.write(probes.toString(2).getBytes(StandardCharsets.UTF_8));
          }
          android.util.Log.i("Evgenium", "fault_probe_finished");
        } catch (Exception e) {
          android.util.Log.w("Evgenium", "fault_probe_failed");
        }
      }).start();
      return;
    }
    if ("renew-check".equals(cmd)) {
      new Thread(() -> {
        try { Credentials.enroll(this, Credentials.token(this)); android.util.Log.i("Evgenium", "renewal_check_ok"); }
        catch(Exception e) { android.util.Log.e("Evgenium", "renewal_check_failed_"+e.getClass().getSimpleName()); }
      }).start(); return;
    }
    if ("enroll".equals(cmd)) {
      new Thread(() -> {
        File f = new File(getFilesDir(), "lab-token");
        try (InputStream in = new FileInputStream(f)) {
          String t = new String(Credentials.read(in, 128), StandardCharsets.UTF_8).trim();
          Credentials.enroll(this, t);
          Engine.status = "Доступ выдан";
        } catch (Exception e) {
          Engine.status = "enroll_" + e.getClass().getSimpleName() + ":" + e.getMessage();
        } finally {
          f.delete();
          android.util.Log.i("Evgenium", Engine.status);
        }
      }).start();
      return;
    }
    if ("baseline".equals(cmd)) {
      new Thread(() -> {
        try {
          android.net.ConnectivityManager cm =
              getSystemService(android.net.ConnectivityManager.class);
          for (android.net.Network n : cm.getAllNetworks()) {
            android.net.NetworkCapabilities caps = cm.getNetworkCapabilities(n);
            if (caps != null && caps.hasTransport(android.net.NetworkCapabilities.TRANSPORT_VPN))
              throw new IOException("Disconnect VPN before baseline");
          }
          org.json.JSONArray out = new org.json.JSONArray();
          String[] hosts = {Credentials.RU, Credentials.EE, Credentials.EE, "1.1.1.1", "yandex.ru"};
          int[] ports = {8443, 24571, 24578, 443, 443};
          for (int k = 0; k < hosts.length; k++) {
            org.json.JSONObject r =
                new org.json.JSONObject().put("host", hosts[k]).put("port", ports[k]);
            long t = android.os.SystemClock.elapsedRealtime();
            try (java.net.Socket socket = new java.net.Socket()) {
              socket.connect(new java.net.InetSocketAddress(hosts[k], ports[k]), 5000);
              r.put("ok", true);
            } catch (Exception e) {
              r.put("error", e.getClass().getSimpleName());
            }
            r.put("ms", android.os.SystemClock.elapsedRealtime() - t);
            out.put(r);
          }
          try (FileOutputStream f = openFileOutput("baseline.json", MODE_PRIVATE)) {
            f.write(out.toString(2).getBytes(StandardCharsets.UTF_8));
          }
          Engine.status = "Базовая проверка сохранена";
        } catch (Exception e) {
          Engine.status = "baseline_" + e.getMessage();
        }
        android.util.Log.i("Evgenium", Engine.status);
      }).start();
      return;
    }
    if (i.hasExtra("route"))
      route.setSelection(Math.max(0, Math.min(Engine.IDS.length, i.getIntExtra("route", -1) + 1)));
    if ("connect".equals(cmd) || "rank".equals(cmd))
      prepare(cmd);
    else if ("stop".equals(cmd) || "measure".equals(cmd))
      command(cmd);
  }
}
