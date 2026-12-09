using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Interop;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Shell;
using System.Windows.Threading;
using Forms = System.Windows.Forms;

// The engine and PowerShell operation contract are unchanged. All application
// visuals now live in a retained WPF tree: no GDI child windows, pixel anchors,
// native combo boxes or WinForms scrollbars participate in page layout.
public sealed class EvgeniumDesktop : Window, IDisposable {
 public event Action<string,string> Operation;
 public bool Busy, TokenEditing, Refreshing, AllowExit;
 public bool IsDisposed {get;private set;}
 public bool Visible {get{return IsVisible;}}
 public string LastReport="", LastRecovery="";
 private string lastError="",category="";
 private readonly JavaScriptSerializer json=new JavaScriptSerializer();
 private readonly Border visual;
 private readonly StackPanel cards,navigation;
 private readonly TextBlock pageTitle,breadcrumb,sideStatus;
 private readonly CheckBox startup;
 private readonly Forms.NotifyIcon tray=new Forms.NotifyIcon();
 private readonly List<Button> navButtons=new List<Button>();
 private Dictionary<string,object> snapshot=new Dictionary<string,object>(),policy=new Dictionary<string,object>();
 private object[] apps=new object[0];
 private int page;
 private bool editingName,showBaseValue;
 private TextBox tokenInput,nameInput,exceptionInput;
 private TextBlock statusText,deviceName,tokenHint,connectionTitle,resultText,reportStatus;
 public readonly EvgeniumPort PublicPort=new EvgeniumPort();
 private TextBox portAddress;
 private Button openPort,closePort,copyPort;
 private ProgressBar reportBar,updateBar;
 private TextBlock updateStatus;
 private readonly DispatcherTimer reportTimer=new DispatcherTimer();
 private readonly System.Diagnostics.Stopwatch reportClock=new System.Diagnostics.Stopwatch();
 private string reportLabel="";
 private int reportStep,reportSteps,reportSeconds;
 private Button tokenSave,deviceSave,toggle;
 private ComboBox route,running,protocol,direction;
 private StackPanel deviceCard,exceptions,baseRules;
 private CheckBox showBase;
 private CheckBox blueStacksRussia;
 private TextBlock russiaStatus;
 private Border billingAlertBorder,billingCardBorder;
 private TextBlock billingAlertTitle,billingAlertDetail,billingTariff,billingRemaining,billingDates,billingMonth;
 private UniformGrid billingWeekdays,billingCalendar;
 private WrapPanel billingLegend;
 private Button billingRefresh;
 private static readonly Brush Bg=BrushOf("#141217"),Surface=BrushOf("#211c24"),Accent=BrushOf("#ff586d"),Muted=BrushOf("#baa8af"),Main=BrushOf("#fff1e9"),BorderBrushColor=BrushOf("#48303c");
 public EvgeniumDesktop(){
  Title="EvgeniumVPN";Width=1040;Height=740;MinWidth=860;MinHeight=580;Background=Bg;Foreground=Main;FontFamily=new FontFamily("Segoe UI");FontSize=13;WindowStartupLocation=WindowStartupLocation.CenterScreen;
  reportTimer.Interval=TimeSpan.FromSeconds(1);reportTimer.Tick+=(sender,args)=>PaintReportProgress();
  WindowStyle=WindowStyle.None;ResizeMode=ResizeMode.CanResize;UseLayoutRounding=true;SnapsToDevicePixels=true;
  WindowChrome.SetWindowChrome(this,new WindowChrome{CaptionHeight=38,ResizeBorderThickness=new Thickness(6),GlassFrameThickness=new Thickness(0),CornerRadius=new CornerRadius(8),UseAeroCaptionButtons=false});
  using(var stream=Resource("Desktop.xaml"))visual=(Border)XamlReader.Load(stream);Content=visual;
  cards=Find<StackPanel>("cards");navigation=Find<StackPanel>("navigation");pageTitle=Find<TextBlock>("pageTitle");breadcrumb=Find<TextBlock>("breadcrumb");sideStatus=Find<TextBlock>("sideStatus");startup=Find<CheckBox>("startupOption");
  using(var stream=Resource("app-256.png")){var image=new BitmapImage();image.BeginInit();image.CacheOption=BitmapCacheOption.OnLoad;image.StreamSource=stream;image.EndInit();image.Freeze();Icon=image;Find<Image>("brandMark").Source=image;}
  var infoAttr=Attribute.GetCustomAttribute(Assembly.GetExecutingAssembly(),typeof(AssemblyInformationalVersionAttribute)) as AssemblyInformationalVersionAttribute;
  string displayVersion=infoAttr!=null&&!string.IsNullOrEmpty(infoAttr.InformationalVersion)?infoAttr.InformationalVersion:Assembly.GetExecutingAssembly().GetName().Version.ToString(3);
  Find<TextBlock>("versionLabel").Text="Windows "+displayVersion;
  Find<Button>("closeWindow").Click+=(s,e)=>Close();Find<Button>("minimizeWindow").Click+=(s,e)=>WindowState=WindowState.Minimized;
  startup.Checked+=(s,e)=>OptionChanged();startup.Unchecked+=(s,e)=>OptionChanged();
  string[] labels={"VPN","Приложения","Сайты и IP","Порты","DNS","Открыть порт"},badges={"VPN","APP","NET","PRT","DNS","WAN"};
  for(int i=0;i<labels.Length;i++){
   int index=i;var row=new Grid();row.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(28)});row.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(1,GridUnitType.Star)});
   var badge=new Border{Background=BrushOf("#302330"),CornerRadius=new CornerRadius(3),Height=28,Child=new TextBlock{Text=badges[i],FontSize=10,FontWeight=FontWeights.Bold,HorizontalAlignment=HorizontalAlignment.Center}};row.Children.Add(badge);
   var label=Text(labels[i],14);label.Margin=new Thickness(11,0,0,0);Grid.SetColumn(label,1);row.Children.Add(label);
   var button=new Button{Content=row,Height=48,Margin=new Thickness(0,0,0,4),Padding=new Thickness(12,0,12,0),BorderThickness=new Thickness(0),HorizontalContentAlignment=HorizontalAlignment.Stretch,Tag=badge};button.Click+=(s,e)=>Navigate(index);System.Windows.Automation.AutomationProperties.SetName(button,labels[i]);navigation.Children.Add(button);navButtons.Add(button);
  }
  var menu=new Forms.ContextMenuStrip();menu.Items.Add("Открыть EvgeniumVPN",null,(s,e)=>OpenMain());menu.Items.Add("Подключить / отключить",null,(s,e)=>Send("toggle",null));menu.Items.Add(new Forms.ToolStripSeparator());menu.Items.Add("Закрыть приложение",null,(s,e)=>ExitApplication());
  using(var stream=Resource("Evgenium.ico"))tray.Icon=new System.Drawing.Icon(stream);tray.Text="EvgeniumVPN";tray.ContextMenuStrip=menu;tray.Visible=true;tray.DoubleClick+=(s,e)=>OpenMain();
  Closing+=(s,e)=>{if(!AllowExit){e.Cancel=true;Hide();}};Closed+=(s,e)=>{IsDisposed=true;PublicPort.Dispose();tray.Dispose();};
  SourceInitialized+=(s,e)=>InitializeChrome();Navigate(0);
 }
 private static Stream Resource(string name){return Assembly.GetExecutingAssembly().GetManifestResourceStream("Evgenium."+name);}
 private T Find<T>(string name) where T:FrameworkElement{return (T)visual.FindName(name);}
 public FrameworkElement FindVisual(string name){return (FrameworkElement)visual.FindName(name);}
 private static Brush BrushOf(string value){var b=(SolidColorBrush)new BrushConverter().ConvertFromString(value);b.Freeze();return b;}
 private static TextBlock Text(string text,double size){return new TextBlock{Text=text,FontSize=size,TextWrapping=TextWrapping.Wrap,Foreground=Main,VerticalAlignment=VerticalAlignment.Center};}
 private static void Accessible(DependencyObject c,string name){System.Windows.Automation.AutomationProperties.SetName(c,name);}
 private Button Button(string label,Action action,bool primary){var b=new Button{Content=label,Margin=new Thickness(0,0,12,0)};if(primary){b.Background=Accent;b.Foreground=BrushOf("#180d13");b.BorderThickness=new Thickness(0);b.FontWeight=FontWeights.SemiBold;}b.Click+=(s,e)=>action();Accessible(b,label);return b;}
 private StackPanel Card(string title){var content=new StackPanel();if(title!="")content.Children.Add(new TextBlock{Text=title,FontSize=15,FontWeight=FontWeights.SemiBold,Foreground=Main,Margin=new Thickness(0,0,0,14),TextWrapping=TextWrapping.Wrap});cards.Children.Add(new Border{Background=Surface,BorderBrush=BorderBrushColor,BorderThickness=new Thickness(1),CornerRadius=new CornerRadius(7),Padding=new Thickness(18),Margin=new Thickness(0,0,0,16),Child=content});return content;}
 private static Grid Pair(FrameworkElement field,FrameworkElement action){var row=new Grid();row.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(1,GridUnitType.Star)});row.ColumnDefinitions.Add(new ColumnDefinition{Width=GridLength.Auto});field.Margin=new Thickness(0,0,12,0);action.Margin=new Thickness(0);row.Children.Add(field);row.Children.Add(action);Grid.SetColumn(action,1);return row;}
 private static TextBox Input(string label){var t=new TextBox{MinWidth=0,Tag=label=="Токен клиента"?"Введите токен":label};Accessible(t,label);return t;}
 private WrapPanel Actions(params Button[] buttons){var row=new WrapPanel();foreach(var b in buttons){b.Margin=new Thickness(0,0,12,8);row.Children.Add(b);}return row;}
 private void OptionChanged(){if(!Refreshing)Send("option",new{name="startup",value=startup.IsChecked==true});}
 private void Send(string action,object payload){if(Busy&&action!="option")return;var handler=Operation;if(handler!=null)handler(action,payload==null?"{}":json.Serialize(payload));}
 public void Navigate(int index){
  page=index;bool previous=Refreshing;Refreshing=true;
  try{
   cards.Children.Clear();deviceCard=null;statusText=null;connectionTitle=null;tokenInput=null;nameInput=null;tokenHint=null;tokenSave=null;deviceSave=null;route=null;toggle=null;resultText=null;exceptions=null;baseRules=null;blueStacksRussia=null;russiaStatus=null;updateStatus=null;updateBar=null;billingAlertBorder=null;billingCardBorder=null;billingAlertTitle=null;billingAlertDetail=null;billingTariff=null;billingRemaining=null;billingDates=null;billingMonth=null;billingWeekdays=null;billingCalendar=null;billingLegend=null;billingRefresh=null;
   for(int i=0;i<navButtons.Count;i++){bool selected=i==page;navButtons[i].Background=selected?BrushOf("#3a202d"):Brushes.Transparent;((Border)navButtons[i].Tag).Background=selected?Accent:BrushOf("#302330");}
   pageTitle.Text=new[]{"Ваш VPN","Исключения приложений","Сайты и IP","Исключения портов","DNS","Открыть порт"}[page];breadcrumb.Text="EVGENIUMVPN  /  "+new[]{"ПОДКЛЮЧЕНИЕ","ПРИЛОЖЕНИЯ","САЙТЫ И IP","ПОРТЫ","DNS","ВХОДЯЩИЕ ПОДКЛЮЧЕНИЯ"}[page];
   statusText=Text("",13);statusText.Foreground=Muted;Card("").Children.Add(statusText);
   if(page==0)BuildVpn();else if(page==5)BuildPublicPort();else BuildExceptions();ApplySnapshot();Find<ScrollViewer>("pageScroll").ScrollToTop();
  }finally{Refreshing=previous;}
  if(Operation!=null)Send("refresh",null);
 }
 private StackPanel LegendItem(string bgHex,string borderHex,string label){
  var row=new StackPanel{Orientation=Orientation.Horizontal,Margin=new Thickness(0,0,14,4)};
  row.Children.Add(new Border{Width=12,Height=12,CornerRadius=new CornerRadius(2),Background=BrushOf(bgHex),BorderBrush=BrushOf(borderHex),BorderThickness=new Thickness(1),VerticalAlignment=VerticalAlignment.Center,Margin=new Thickness(0,0,6,0)});
  var txt=Text(label,11);txt.Foreground=Muted;row.Children.Add(txt);
  return row;
 }
 private void BuildVpn(){
  var alert=Card("");
  billingAlertBorder=(Border)VisualTreeHelper.GetParent(alert);
  billingAlertBorder.Name="billingAlertBorder";
  billingAlertBorder.Visibility=Visibility.Collapsed;
  billingAlertTitle=Text("",15);billingAlertTitle.FontWeight=FontWeights.SemiBold;alert.Children.Add(billingAlertTitle);
  billingAlertDetail=Text("",13);billingAlertDetail.Margin=new Thickness(0,6,0,0);alert.Children.Add(billingAlertDetail);
  deviceCard=Card("Ваше устройство");deviceName=Text("",16);deviceName.FontWeight=FontWeights.SemiBold;nameInput=Input("Имя устройства");nameInput.Text=TextOf(snapshot,"device_name");nameInput.MaxLength=64;
  var nameField=new Grid();nameField.Children.Add(deviceName);nameField.Children.Add(nameInput);deviceSave=Button(editingName?"Сохранить":"Изменить имя",()=>{if(editingName)Send("rename",new{name=nameInput.Text});else{editingName=true;nameInput.Text=deviceName.Text;ApplySnapshot();nameInput.Focus();}},false);deviceCard.Children.Add(Pair(nameField,deviceSave));
  var connect=Card("");connectionTitle=Text("VPN отключён",22);connectionTitle.FontWeight=FontWeights.SemiBold;connect.Children.Add(connectionTitle);var path=Text("Компьютер → HSVDS → Эстония",13);path.Foreground=Muted;path.Margin=new Thickness(0,10,0,20);connect.Children.Add(path);
  toggle=Button("Подключить",()=>Send("toggle",null),true);toggle.MinWidth=160;connect.Children.Add(Actions(toggle,Button("Восстановить",()=>Send("repair",null),false)));
  var help=Text("Весь трафик идёт через VPN, кроме включённых исключений. При обрыве защищённые подключения блокируются. «Восстановить» проверяет DNS и доступ из Windows и может выключить неработающий локальный прокси на время подключения.",13);help.Foreground=Muted;help.Margin=new Thickness(0,10,0,0);connect.Children.Add(help);
  var bill=Card("Тариф и календарь");
  billingCardBorder=(Border)VisualTreeHelper.GetParent(bill);
  billingCardBorder.Name="billingCardBorder";
  billingTariff=Text("",14);billingTariff.FontWeight=FontWeights.SemiBold;bill.Children.Add(billingTariff);
  billingRemaining=Text("",13);billingRemaining.Margin=new Thickness(0,4,0,0);bill.Children.Add(billingRemaining);
  billingDates=Text("",12);billingDates.Foreground=Muted;billingDates.Margin=new Thickness(0,4,0,10);bill.Children.Add(billingDates);
  billingMonth=Text("",13);billingMonth.FontWeight=FontWeights.SemiBold;billingMonth.Margin=new Thickness(0,0,0,6);bill.Children.Add(billingMonth);
  billingWeekdays=new UniformGrid{Columns=7,HorizontalAlignment=HorizontalAlignment.Left,Margin=new Thickness(0,0,0,2)};
  string[] wd=new[]{"Пн","Вт","Ср","Чт","Пт","Сб","Вс"};
  for(int i=0;i<wd.Length;i++){
   billingWeekdays.Children.Add(new Border{Width=34,Margin=new Thickness(2),Child=new TextBlock{Text=wd[i],FontSize=11,Foreground=Muted,HorizontalAlignment=HorizontalAlignment.Center,TextWrapping=TextWrapping.Wrap}});
  }
  bill.Children.Add(billingWeekdays);
  billingCalendar=new UniformGrid{Columns=7,HorizontalAlignment=HorizontalAlignment.Left,Margin=new Thickness(0,0,0,10)};
  bill.Children.Add(billingCalendar);
  billingLegend=new WrapPanel{Margin=new Thickness(0,0,0,10)};
  billingLegend.Children.Add(LegendItem("#1f3b2e","#3c8c67","Оплачен / безлимит"));
  billingLegend.Children.Add(LegendItem("#3d2d18","#d99b38","Месяц просрочки"));
  billingLegend.Children.Add(LegendItem("#1a161d","#342832","Неактивен"));
  bill.Children.Add(billingLegend);
  billingRefresh=Button("Обновить статус",()=>Send("billing-refresh",null),false);
  billingRefresh.Name="billingRefreshButton";
  bill.Children.Add(Actions(billingRefresh));
  var token=Card("Токен клиента");tokenInput=Input("Токен клиента");tokenInput.MaxLength=48;tokenHint=Text("Токен сохранён на этом устройстве",13);tokenHint.Foreground=Muted;
  var tokenField=new Grid();tokenField.Children.Add(tokenInput);tokenField.Children.Add(tokenHint);tokenSave=Button("Подтвердить",()=>{if(!TokenEditing&&BoolOf(snapshot,"has_token"))Send("token-edit",null);else Send("token-save",new{token=tokenInput.Text});},false);token.Children.Add(Pair(tokenField,tokenSave));
  var routes=Card("Маршрут");route=new ComboBox();Accessible(route,"Маршрут VPN");route.SelectionChanged+=(s,e)=>{if(!Refreshing&&route.SelectedItem is RouteItem)Send("route",new{value=((RouteItem)route.SelectedItem).ID});};routes.Children.Add(route);
  var support=Card("");
  var reportButton=Button("Сделать полный анализ и отправить разработчику.",()=>Send("diagnostic",null),false);
  reportButton.Name="supportReportButton";support.Children.Add(reportButton);
  reportStatus=Text("",13);reportStatus.Name="supportReportStatus";reportStatus.Margin=new Thickness(0,10,0,4);support.Children.Add(reportStatus);
  reportBar=new ProgressBar{Minimum=0,Maximum=100,Height=6,Foreground=Accent};Accessible(reportBar,"Ход полного анализа");support.Children.Add(reportBar);
  support.Children.Add(Button("Поиск и устранение Zapret",()=>Send("zapret",null),false));
  support.Children.Add(Button("Открыть живую заявку",()=>Send("live-support",null),false));
  PaintReportProgress();
  var updates=Card("");
  updates.Children.Add(Actions(Button("Проверить обновления",()=>{string channel=ChooseUpdateChannel();if(channel!=null)Send("update",new{channel=channel});},false)));
  updateStatus=Text("",13);updateStatus.Name="updateStatusText";updateStatus.Foreground=Muted;updateStatus.Margin=new Thickness(0,6,0,4);updateStatus.Visibility=Visibility.Collapsed;updates.Children.Add(updateStatus);
  updateBar=new ProgressBar{Minimum=0,Maximum=100,Height=6,Foreground=Accent,Visibility=Visibility.Collapsed};Accessible(updateBar,"Ход загрузки обновления");updates.Children.Add(updateBar);
  resultText=Text("",13);resultText.Foreground=Muted;Card("Результат").Children.Add(resultText);
 }
 private string ChooseUpdateChannel(){
  string selected=null;
  var dialog=new Window{
   Title="Канал обновлений",Owner=this,WindowStartupLocation=WindowStartupLocation.CenterOwner,
   ResizeMode=ResizeMode.NoResize,SizeToContent=SizeToContent.WidthAndHeight,
   WindowStyle=WindowStyle.ToolWindow,Background=Bg,Foreground=Main,
   FontFamily=FontFamily,FontSize=13
  };
  var root=new StackPanel{Margin=new Thickness(20),MaxWidth=460};
  var heading=Text("Выберите канал обновлений",16);heading.FontWeight=FontWeights.SemiBold;heading.Margin=new Thickness(0,0,0,8);
  var desc=Text("Стабильная версия — проверенные релизы. Экспериментальная версия — ранние тестовые сборки.",13);desc.Foreground=Muted;desc.Margin=new Thickness(0,0,0,16);
  var stableBtn=Button("Стабильная версия",()=>{selected="stable";dialog.DialogResult=true;},true);
  stableBtn.Name="stableChannelButton";stableBtn.Padding=new Thickness(16,10,16,10);stableBtn.MinHeight=40;
  var expBtn=Button("Экспериментальная версия",()=>{selected="experimental";dialog.DialogResult=true;},false);
  expBtn.Name="experimentalChannelButton";expBtn.Background=BrushOf("#29202b");expBtn.Foreground=Main;expBtn.BorderBrush=BorderBrushColor;expBtn.BorderThickness=new Thickness(1);expBtn.Padding=new Thickness(16,10,16,10);expBtn.MinHeight=40;
  var cancelBtn=Button("Отмена",()=>{dialog.DialogResult=false;},false);
  cancelBtn.Background=BrushOf("#29202b");cancelBtn.Foreground=Muted;cancelBtn.BorderBrush=BorderBrushColor;cancelBtn.BorderThickness=new Thickness(1);cancelBtn.Padding=new Thickness(14,10,14,10);cancelBtn.MinHeight=40;
  root.Children.Add(heading);root.Children.Add(desc);root.Children.Add(Actions(stableBtn,expBtn,cancelBtn));
  dialog.Content=root;
  dialog.ShowDialog();
  return selected;
 }
 private void BuildPublicPort(){
  var box=Card("Публичный адрес HSVDS");
  box.Children.Add(Text("Запустите игру или сервер на ПК. Любой, кому известен публичный адрес, сможет подключиться к выбранному порту, пока приложение работает.",13));
  var port=Input("Локальный порт");port.MaxLength=5;
  var protocols=new ComboBox();foreach(var label in new[]{"TCP + UDP","TCP","UDP"})protocols.Items.Add(label);protocols.SelectedIndex=0;
  box.Children.Add(Pair(port,protocols));
  openPort=Button("Открыть",()=>{
   int number;if(!Int32.TryParse(port.Text,out number)||number<1||number>65535){SetError("Введите локальный порт от 1 до 65535.");return;}
   Send("public-open",new{port=number,protocol=new[]{"both","tcp","udp"}[protocols.SelectedIndex]});
  },true);
  closePort=Button("Закрыть порт",()=>Send("public-close",null),false);
  box.Children.Add(Actions(openPort,closePort));
  portAddress=Input("Адрес для подключения");portAddress.IsReadOnly=true;
  copyPort=Button("Скопировать",()=>{try{Clipboard.SetText(portAddress.Text);}catch(System.Runtime.InteropServices.ExternalException){SetError("Буфер обмена занят. Выделите адрес и нажмите Ctrl+C.");}},false);
  box.Children.Add(Pair(portAddress,copyPort));
 }
 private void BuildExceptions(){
  if(page==1){
   var russia=Card("BlueStacks → Россия");
   blueStacksRussia=new CheckBox{Content=Text("Выходить через HSVDS с российским IP",14),Margin=new Thickness(0,0,0,12)};
   Accessible(blueStacksRussia,"BlueStacks через Россию");
   blueStacksRussia.Checked+=(s,e)=>{if(!Refreshing)Send("bluestacks-russia",new{enabled=true});};blueStacksRussia.Unchecked+=(s,e)=>{if(!Refreshing)Send("bluestacks-russia",new{enabled=false});};russia.Children.Add(blueStacksRussia);
   var explanation=Text("Весь BlueStacks, включая Mobile Legends, использует российский выход. Discord, браузер и остальные программы продолжают работать через Эстонию. После изменения перезапустите BlueStacks.",13);explanation.Foreground=Muted;russia.Children.Add(explanation);
   russiaStatus=Text("",13);russiaStatus.Margin=new Thickness(0,12,0,0);russia.Children.Add(russiaStatus);
   var check=Text("Проверьте IP в браузере внутри BlueStacks: должен быть 195.209.211.163. Режим Hyper-V может скрывать процесс эмулятора — не считайте его настроенным, пока IP не проверен.",12);check.Foreground=Muted;check.Margin=new Thickness(0,12,0,0);russia.Children.Add(check);
  }
  category=new[]{"","applications","networks","ports","dns"}[page];
  string[] descriptions={"","Выбранные приложения подключаются напрямую. Остальные используют VPN.","Добавьте домен, адрес или подсеть. Домены включают поддомены; знак = задаёт точное совпадение.","Исходящие — подключения к порту. Входящие — прямые ответы вашего сервера. Оба — оба направления.","Обычный DNS остаётся в VPN. Добавленные DNS-серверы получают запросы напрямую и могут видеть запрашиваемые имена."};
  var entry=Card("Новое исключение");var help=Text(descriptions[page],13);help.Foreground=Muted;help.Margin=new Thickness(0,0,0,16);entry.Children.Add(help);exceptionInput=Input("Новое исключение");
  entry.Children.Add(Pair(exceptionInput,Button("Добавить",()=>{string value=exceptionInput.Text.Trim();if(page==3)value=protocol.SelectedItem.ToString().ToLower()+":"+value+":"+new[]{"out","in","both"}[Math.Max(0,direction.SelectedIndex)];Send("add",new{category=category,value=value});},true)));
  if(page==3){var row=new Grid{Margin=new Thickness(0,12,0,0)};row.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(1,GridUnitType.Star)});row.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(2,GridUnitType.Star)});protocol=new ComboBox{Margin=new Thickness(0,0,12,0)};foreach(string p in new[]{"TCP","UDP","BOTH"})protocol.Items.Add(p);protocol.SelectedIndex=0;Accessible(protocol,"Протокол");direction=new ComboBox();foreach(string d in new[]{"Исходящие","Входящие","Оба"})direction.Items.Add(d);direction.SelectedIndex=0;Accessible(direction,"Направление");row.Children.Add(protocol);row.Children.Add(direction);Grid.SetColumn(direction,1);entry.Children.Add(row);}
  exceptions=Card("Ваши исключения");
  var bases=Card("");showBase=new CheckBox{Content="Отобразить базовые исключения",IsChecked=showBaseValue};bases.Children.Add(showBase);baseRules=new StackPanel{Margin=new Thickness(0,10,0,0),Visibility=showBaseValue?Visibility.Visible:Visibility.Collapsed};bases.Children.Add(baseRules);showBase.Checked+=(s,e)=>{showBaseValue=true;baseRules.Visibility=Visibility.Visible;};showBase.Unchecked+=(s,e)=>{showBaseValue=false;baseRules.Visibility=Visibility.Collapsed;};
  if(page==1){
   var processes=Card("Запущены сейчас");running=new ComboBox();Accessible(running,"Запущенные приложения");FillApps();processes.Children.Add(Pair(running,Button("В обход",()=>{var item=running.SelectedItem as AppItem;if(item!=null)Send("add",new{category="applications",value=item.Path});},false)));
   var actions=Actions(Button("Выбрать .exe…",()=>{using(var dialog=new Forms.OpenFileDialog{Filter="Приложения (*.exe)|*.exe",CheckFileExists=true})if(dialog.ShowDialog()==Forms.DialogResult.OK)Send("add",new{category="applications",value=dialog.FileName});},false),Button("Выбрать папку…",AddApplicationFolder,false),Button("Обновить список",()=>Send("running",null),false));actions.Margin=new Thickness(0,12,0,0);processes.Children.Add(actions);
  }
  FillPolicyList();
 }
 private void AddApplicationFolder(){
  using(var dialog=new Forms.FolderBrowserDialog{Description="Выберите папку установки приложения",ShowNewFolderButton=false}){
   if(dialog.ShowDialog()==Forms.DialogResult.OK)
    Send("add",new{category="applications",value=dialog.SelectedPath.TrimEnd('\\','/')+"\\"});
  }
 }
 private void FillPolicyList(){
  if(exceptions==null)return;exceptions.Children.Clear(); // Preserve the card heading when rebuilding.
  var heading=Text("Ваши исключения",15);heading.FontWeight=FontWeights.SemiBold;heading.Margin=new Thickness(0,0,0,14);exceptions.Children.Add(heading);
  object value;object[] list=policy.TryGetValue(category,out value)?AsArray(value):new object[0];
  foreach(var item in list){string text=Convert.ToString(item);var label=Text(text,13);label.ToolTip=text;var row=Pair(label,Button("Удалить",()=>Send("remove",new{category=category,value=text}),false));row.Margin=new Thickness(0,0,0,10);exceptions.Children.Add(row);}
  if(list.Length==0){var empty=Text("Ваших исключений пока нет",13);empty.Foreground=Muted;exceptions.Children.Add(empty);}
  baseRules.Children.Clear();string[,] bases=category=="networks"?new string[,]{{"networks:lan","Устройства текущей локальной сети"},{"networks:linklocal","Устройства с локальным автоматическим адресом"},{"networks:deadlock-sdr","Deadlock: серверы Steam Datagram Relay"}}:category=="ports"?new string[,]{{"ports:discovery","Обнаружение устройств: mDNS, SSDP, LLMNR"}}:category=="dns"?new string[,]{{"dns:stub","Локальные DNS-приложения (127.0.0.0/8)"}}:new string[0,2];
  var disabled=new HashSet<string>();if(policy.TryGetValue("disabled_base",out value))foreach(var x in AsArray(value))disabled.Add(Convert.ToString(x));
  for(int i=0;i<bases.GetLength(0);i++){string id=bases[i,0];var check=new CheckBox{Content=Text(bases[i,1],13),IsChecked=!disabled.Contains(id),Margin=new Thickness(0,4,0,4)};check.Checked+=(s,e)=>{if(!Refreshing)Send("base",new{value=id,enabled=true});};check.Unchecked+=(s,e)=>{if(!Refreshing)Send("base",new{value=id,enabled=false});};baseRules.Children.Add(check);}
  if(bases.GetLength(0)==0){var empty=Text("Базовых исключений приложений нет",13);empty.Foreground=Muted;baseRules.Children.Add(empty);}
 }
 private static object[] AsArray(object v){return v as object[]??new object[0];}
 private static Dictionary<string,object> Map(object v){return v as Dictionary<string,object>??new Dictionary<string,object>();}
 private static string TextOf(Dictionary<string,object> v,string k,string fallback=""){object x;return v.TryGetValue(k,out x)&&x!=null?Convert.ToString(x):fallback;}
 private static bool BoolOf(Dictionary<string,object> v,string k){object x;return v.TryGetValue(k,out x)&&x is bool&&(bool)x;}
 private static bool BoolOr(Dictionary<string,object> v,string k,bool fallback){object x;return v.TryGetValue(k,out x)&&x is bool?(bool)x:fallback;}
 private static int? NullableIntOf(Dictionary<string,object> v,string k){object x;if(!v.TryGetValue(k,out x)||x==null)return null;try{return Convert.ToInt32(x,CultureInfo.InvariantCulture);}catch{return null;}}
 private static int IntOf(Dictionary<string,object> v,string k,int fallback){int? n=NullableIntOf(v,k);return n.HasValue?n.Value:fallback;}
 private static void ShowElement(UIElement element,bool visible){if(element!=null)element.Visibility=visible?Visibility.Visible:Visibility.Collapsed;}
 public void SetSnapshot(string text){snapshot=Map(json.DeserializeObject(text));policy=Map(snapshot.ContainsKey("policy")?snapshot["policy"]:null);bool previous=Refreshing;Refreshing=true;try{ApplySnapshot();}finally{Refreshing=previous;}}
 private void ApplySnapshot(){
  var engine=Map(snapshot.ContainsKey("engine")?snapshot["engine"]:null);var options=Map(snapshot.ContainsKey("options")?snapshot["options"]:null);bool active=BoolOf(snapshot,"running"),connected=active&&TextOf(engine,"state")=="connected";
  startup.IsChecked=BoolOf(options,"startup");sideStatus.Text=connected?"● Подключено":active?"◌ Подключение":"○ Отключено";sideStatus.Foreground=connected?BrushOf("#a6d8c2"):Muted;
  if(statusText!=null&&!Busy){statusText.Text=lastError!=""?lastError:connected && LastRecovery!=""?LastRecovery:TextOf(engine,"message","VPN отключён.");statusText.Foreground=lastError!=""?BrushOf("#ffad9e"):Muted;}
  if(blueStacksRussia!=null){blueStacksRussia.IsChecked=BoolOf(policy,"bluestacks_russia");bool enabled=blueStacksRussia.IsChecked==true;russiaStatus.Text=!enabled?"Выключено. BlueStacks использует обычный маршрут VPN.":!active?"Включите VPN, чтобы использовать российский выход.":TextOf(engine,"russia_message","Проверяю российский выход…");russiaStatus.Foreground=enabled&&TextOf(engine,"russia_state")=="unavailable"?BrushOf("#ffad9e"):Muted;}
  if(page==5){
   string address=PublicPort.Address;
   portAddress.Text=address;openPort.IsEnabled=address=="" && BoolOf(snapshot,"has_token");closePort.IsEnabled=copyPort.IsEnabled=address!="";
   if(!BoolOf(snapshot,"has_token"))statusText.Text="Сначала подтвердите токен во вкладке VPN.";
  }
  if(page!=0||connectionTitle==null)return;
  connectionTitle.Text=connected?"Подключено через Эстонию":active?"Подключение и восстановление…":"VPN отключён";connectionTitle.Foreground=connected?BrushOf("#a6d8c2"):Main;toggle.Content=active||BoolOf(engine,"protected")?"Отключить":"Подключить";
  bool saved=BoolOf(snapshot,"has_token");ShowElement((UIElement)VisualTreeHelper.GetParent(deviceCard),saved);deviceName.Text=TextOf(snapshot,"device_name","Имя появится после ввода токена");ShowElement(deviceName,!editingName);ShowElement(nameInput,editingName);deviceSave.Content=editingName?"Сохранить":"Изменить имя";
  var billing=Map(snapshot.ContainsKey("billing")?snapshot["billing"]:null);
  bool hasBilling=billing.Count>0;
  bool accessEnabled=hasBilling?BoolOr(billing,"access_enabled",true):true;
  bool vpnAllowed=hasBilling?BoolOr(billing,"vpn_allowed",true):true;
  bool unpaidNotice=hasBilling&&BoolOr(billing,"unpaid_notice",false);
  string billingStatus=TextOf(billing,"status","");
  toggle.IsEnabled=active||BoolOf(engine,"protected")||!hasBilling||vpnAllowed;
  if(billingAlertBorder!=null){
   bool showAlert=saved&&hasBilling&&(!accessEnabled||!vpnAllowed||unpaidNotice);
   ShowElement(billingAlertBorder,showAlert);
   if(showAlert){
    if(!accessEnabled||billingStatus=="disabled_by_admin"){
     billingAlertBorder.Background=BrushOf("#341a22");
     billingAlertBorder.BorderBrush=Accent;
     billingAlertTitle.Text="Доступ к VPN отключён администратором";
     billingAlertTitle.Foreground=BrushOf("#ffad9e");
     string detail="Переключатель доступа выключен администратором. Подключение временно заблокировано.";
     if(unpaidNotice){
      string notice=TextOf(billing,"unpaid_text","Текущий месяц не оплачен");
      if(notice=="")notice="Текущий месяц не оплачен";
      detail=detail+"\n"+notice;
     }
     billingAlertDetail.Text=detail;
    }else if(!vpnAllowed){
     billingAlertBorder.Background=BrushOf("#341a22");
     billingAlertBorder.BorderBrush=Accent;
     billingAlertTitle.Text=billingStatus=="suspended_unpaid"?"Доступ приостановлен: период просрочки истёк":"Доступ приостановлен по тарифу";
     billingAlertTitle.Foreground=BrushOf("#ffad9e");
     billingAlertDetail.Text=billingStatus=="suspended_unpaid"?"Льготный период оплаты (period expired) завершился. Обратитесь к администратору для продления.":"Текущий день неактивен в календаре тарифа (period expired). Обратитесь к администратору для продления.";
    }else{
     billingAlertBorder.Background=BrushOf("#352718");
     billingAlertBorder.BorderBrush=BrushOf("#d99b38");
     string notice=TextOf(billing,"unpaid_text","Текущий месяц не оплачен");
     if(notice=="")notice="Текущий месяц не оплачен";
     billingAlertTitle.Text=notice;
     billingAlertTitle.Foreground=BrushOf("#ffd996");
     billingAlertDetail.Text="VPN продолжает работать в течение льготного месяца просрочки (в долг). После отметки оплаты администратором уведомление исчезнет.";
    }
   }
  }
  if(billingCardBorder!=null){
   ShowElement(billingCardBorder,saved);
   if(saved){
    ShowElement(billingWeekdays,hasBilling);
    ShowElement(billingLegend,hasBilling);
    if(!hasBilling){
     billingTariff.Text="Данные тарифа ещё не загружены";
     billingRemaining.Text="Нажмите «Обновить статус», чтобы загрузить тариф и календарь.";
     ShowElement(billingDates,false);
     ShowElement(billingMonth,false);
     billingCalendar.Children.Clear();
    }else{
     string tariff=TextOf(billing,"tariff","infinite");
     string fallbackTariff=tariff=="custom"?"Нестандартный":tariff=="standard"?"Стандартный":"Бесконечный";
     string tariffLabel=TextOf(billing,"tariff_label",fallbackTariff);
     if(tariffLabel=="")tariffLabel=fallbackTariff;
     billingTariff.Text="Тариф: "+tariffLabel;
     int? rem=NullableIntOf(billing,"remaining_days");
     billingRemaining.Text=(tariff=="infinite"||!rem.HasValue)?"Осталось дней: \u221E":"Осталось дней: "+rem.Value.ToString(CultureInfo.InvariantCulture);
     var dateParts=new List<string>();
     string paidUntil=TextOf(billing,"paid_until","");
     string graceUntil=TextOf(billing,"grace_until","");
     string nextPayment=TextOf(billing,"next_payment_date","");
     if(paidUntil!="")dateParts.Add("Оплачено до: "+paidUntil);
     if(graceUntil!="")dateParts.Add("Льготный период до: "+graceUntil);
     if(nextPayment!=""&&nextPayment!=paidUntil)dateParts.Add("Следующая оплата: "+nextPayment);
     billingDates.Text=String.Join(" · ",dateParts.ToArray());
     ShowElement(billingDates,dateParts.Count>0);
     string todayStr=TextOf(billing,"today","");
     var cal=Map(billing.ContainsKey("calendar")?billing["calendar"]:null);
     int calYear=IntOf(cal,"year",0);
     int calMonth=IntOf(cal,"month",0);
     object[] calDays=cal.ContainsKey("days")?AsArray(cal["days"]):new object[0];
     string[] monthNames=new[]{"","Январь","Февраль","Март","Апрель","Май","Июнь","Июль","Август","Сентябрь","Октябрь","Ноябрь","Декабрь"};
     if(calYear>=1&&calYear<=9999&&calMonth>=1&&calMonth<=12){
      billingMonth.Text=monthNames[calMonth]+" "+calYear.ToString(CultureInfo.InvariantCulture);
      ShowElement(billingMonth,true);
     }else{
      billingMonth.Text="";
      ShowElement(billingMonth,false);
     }
     billingCalendar.Children.Clear();
     if(calYear>=1&&calYear<=9999&&calMonth>=1&&calMonth<=12){
      var firstDay=new DateTime(calYear,calMonth,1);
      int offset=((int)firstDay.DayOfWeek+6)%7;
      for(int i=0;i<offset;i++){
       billingCalendar.Children.Add(new Border{Width=34,Height=30,Margin=new Thickness(2),Background=Brushes.Transparent});
      }
     }
     foreach(var item in calDays){
      var day=Map(item);
      string dateStr=TextOf(day,"date","");
      string dayState=TextOf(day,"state","off");
      string dayLabel=dateStr;
      if(dateStr.Length>=10){
       int parsedDay;
       if(Int32.TryParse(dateStr.Substring(8,2),NumberStyles.Integer,CultureInfo.InvariantCulture,out parsedDay))dayLabel=parsedDay.ToString(CultureInfo.InvariantCulture);
      }
      Brush tileBg=BrushOf("#1a161d");
      Brush tileBorder=BrushOf("#342832");
      Brush tileFg=Muted;
      if(dayState=="paid"||dayState=="infinite"){tileBg=BrushOf("#1f3b2e");tileBorder=BrushOf("#3c8c67");tileFg=BrushOf("#d9f7e8");}
      else if(dayState=="grace"){tileBg=BrushOf("#3d2d18");tileBorder=BrushOf("#d99b38");tileFg=BrushOf("#ffe6b3");}
      bool isToday=(todayStr!=""&&dateStr==todayStr);
      if(isToday)tileBorder=Main;
      var tile=new Border{
       Width=34,Height=30,Margin=new Thickness(2),CornerRadius=new CornerRadius(4),
       Background=tileBg,BorderBrush=tileBorder,
       BorderThickness=new Thickness(isToday?2:1),
       ToolTip=dateStr!=""?(dateStr+" ("+dayState+")"):null,
       Child=new TextBlock{Text=dayLabel,FontSize=11,FontWeight=isToday?FontWeights.Bold:FontWeights.Normal,Foreground=tileFg,HorizontalAlignment=HorizontalAlignment.Center,VerticalAlignment=VerticalAlignment.Center,TextWrapping=TextWrapping.Wrap}
      };
      billingCalendar.Children.Add(tile);
     }
    }
   }
  }
  if(!saved&&snapshot.ContainsKey("has_token"))TokenEditing=true;ShowElement(tokenInput,TokenEditing||!saved);ShowElement(tokenHint,saved&&!TokenEditing);tokenSave.Content=saved&&!TokenEditing?"Изменить":"Подтвердить";
  if(snapshot.ContainsKey("routes")){
   string selected=TextOf(policy,"route","auto");string key=selected+json.Serialize(snapshot["routes"]);
   if((string)route.Tag!=key){route.Items.Clear();route.Items.Add(new RouteItem{ID="auto",Label="Автоматически · сохранённый порядок"});foreach(var v in AsArray(snapshot["routes"])){var r=Map(v);route.Items.Add(new RouteItem{ID=TextOf(r,"id"),Label=TextOf(r,"label")});}for(int i=0;i<route.Items.Count;i++)if(((RouteItem)route.Items[i]).ID==selected)route.SelectedIndex=i;route.Tag=key;}
  }
  var lines=new List<string>();object ranking;if(engine.TryGetValue("ranking",out ranking))foreach(var v in AsArray(ranking)){var r=Map(v);lines.Add(TextOf(r,"label")+" · "+TextOf(r,"download_mbps","0")+" Мбит/с");}if(LastReport!="")lines.Add(LastReport);resultText.Text=lines.Count>0?String.Join("\n",lines.ToArray()):"После подключения здесь появятся результаты выбора маршрута.";
 }
 public void SetTokenEditing(string token){TokenEditing=true;if(page!=0)Navigate(0);tokenInput.Text=token;ShowElement(tokenInput,true);ShowElement(tokenHint,false);tokenSave.Content="Подтвердить";tokenInput.Focus();}
 public void SavedToken(){TokenEditing=false;if(tokenInput!=null)tokenInput.Clear();}
 public void SavedName(){editingName=false;ApplySnapshot();}
 public void RefreshPolicy(){bool previous=Refreshing;Refreshing=true;try{if(page>0)FillPolicyList();if(exceptionInput!=null)exceptionInput.Clear();}finally{Refreshing=previous;}}
 public void SetApps(string text){apps=AsArray(json.DeserializeObject(text));FillApps();}
 private void FillApps(){if(running==null)return;running.Items.Clear();foreach(var v in apps){var a=Map(v);running.Items.Add(new AppItem{Name=TextOf(a,"name"),Path=TextOf(a,"exe")});}if(running.Items.Count>0)running.SelectedIndex=0;}
 public void SetError(string message){lastError=message;if(statusText!=null){statusText.Text=message;statusText.Foreground=BrushOf("#ffad9e");}if(!IsVisible)tray.ShowBalloonTip(5000,"EvgeniumVPN",message,Forms.ToolTipIcon.Warning);}
 public void SetUpdateStatus(string message,int percent){
  if(updateStatus==null||updateBar==null)return;
  if(string.IsNullOrEmpty(message)){ShowElement(updateStatus,false);ShowElement(updateBar,false);updateStatus.Text="";return;}
  ShowElement(updateStatus,true);updateStatus.Text=message;
  if(percent>=0){updateBar.IsIndeterminate=false;updateBar.Value=Math.Min(100,percent);ShowElement(updateBar,true);}
  else if(percent==-2){updateBar.IsIndeterminate=true;ShowElement(updateBar,true);}
  else{ShowElement(updateBar,false);}
  PumpEvents();
 }
 public void SetReportProgress(string label,int step,int total,int seconds){
  reportLabel=label;reportStep=step;reportSteps=total;reportSeconds=seconds;reportClock.Restart();
  reportTimer.Start();PaintReportProgress();
 }
 public void FinishReportProgress(string message){
  reportLabel=message;reportStep=0;reportTimer.Stop();reportClock.Stop();PaintReportProgress();
 }
 private void PaintReportProgress(){
  if(reportStatus==null||reportBar==null)return;
  ShowElement(reportStatus,reportLabel!="");ShowElement(reportBar,reportStep>0);
  if(reportStep==0){reportStatus.Text=reportLabel;return;}
  int remaining=Math.Max(0,reportSeconds-(int)reportClock.Elapsed.TotalSeconds);
  string time=remaining==0?"завершаю этап":String.Format("осталось до {0:0}:{1:00}",remaining/60,remaining%60);
  reportStatus.Text=String.Format("{0} · шаг {1} из {2} · {3}",reportLabel,reportStep,reportSteps,time);
  reportBar.Value=100.0*((reportStep-1)+Math.Min(0.9,reportClock.Elapsed.TotalSeconds/Math.Max(1,reportSeconds)))/reportSteps;
 }
 public void SetBusy(bool value){Busy=value;cards.IsEnabled=!value;navigation.IsEnabled=!value;startup.IsEnabled=!value;if(value){lastError="";if(statusText!=null)statusText.Text="Выполняется… Подтвердите запрос Windows, если он появится.";}else ApplySnapshot();}
 public void StartInTray(){EventHandler once=null;once=(s,e)=>{ContentRendered-=once;Hide();};ContentRendered+=once;}
 public void OpenMain(){Show();WindowState=WindowState.Normal;Activate();}
 public void ExitApplication(){AllowExit=true;Close();}
 public void Dispose(){reportTimer.Stop();if(!IsDisposed){AllowExit=true;Close();}tray.Dispose();}
 public static void PumpEvents(){var frame=new DispatcherFrame();Dispatcher.CurrentDispatcher.BeginInvoke(DispatcherPriority.Background,new Action(()=>frame.Continue=false));Dispatcher.PushFrame(frame);}
 public static void RunWithPump(Action work){
  Exception failure=null;
  using(var done=new System.Threading.ManualResetEventSlim(false)){
   System.Threading.ThreadPool.QueueUserWorkItem(_=>{try{work();}catch(Exception ex){failure=ex;}finally{done.Set();}});
   while(!done.Wait(50)){PumpEvents();}
  }
  if(failure!=null)System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(failure).Throw();
 }
 public void SavePreview(string path){SavePreviewAtDpi(path,96);}
 public void SavePreviewAtDpi(string path,double dpi){UpdateLayout();PumpEvents();var bitmap=new RenderTargetBitmap((int)Math.Ceiling(ActualWidth*dpi/96),(int)Math.Ceiling(ActualHeight*dpi/96),dpi,dpi,PixelFormats.Pbgra32);bitmap.Render(visual);var encoder=new PngBitmapEncoder();encoder.Frames.Add(BitmapFrame.Create(bitmap));using(var file=File.Create(path))encoder.Save(file);}
 // Layout regression checks cover content measurement, not only window bounds.
 // WPF uses DIPs; separate 96/120/144/192-DPI renders check rasterization.
 // Actual monitor transitions still require a physical multi-monitor test.
 public void ValidateLayout(double scale){
  UpdateLayout();PumpEvents();
  var scroll=Find<ScrollViewer>("pageScroll");if(scroll.ScrollableWidth>1)throw new Exception("Horizontal overflow on page "+page);
  foreach(var child in cards.Children){var card=(FrameworkElement)child;if(card.ActualWidth>cards.ActualWidth+1)throw new Exception("Card exceeds viewport");}
  ValidateChildren(visual);var close=Find<Button>("closeWindow");var min=Find<Button>("minimizeWindow");var a=min.TransformToAncestor(visual).Transform(new Point(min.ActualWidth,0));var b=close.TransformToAncestor(visual).Transform(new Point(0,0));if(a.X>b.X+1)throw new Exception("Caption buttons overlap");
 }
 private static void ValidateChildren(DependencyObject node){for(int i=0;i<VisualTreeHelper.GetChildrenCount(node);i++){var c=VisualTreeHelper.GetChild(node,i);var f=c as FrameworkElement;var parent=node as FrameworkElement;if(f!=null&&parent!=null&&f.Visibility==Visibility.Visible&&f is Button&&parent is Grid&&f.ActualWidth>parent.ActualWidth+1)throw new Exception("Button exceeds its row");ValidateChildren(c);}}
 [DllImport("user32.dll")]private static extern IntPtr SendMessage(IntPtr h,int msg,IntPtr w,IntPtr l);
 public void ValidateChrome(){var h=new WindowInteropHelper(this).Handle;if((GetWindowLong(h,-16)&0x10000)!=0)throw new Exception("Native maximize is enabled");foreach(var point in new[]{new Point(1,1),new Point(ActualWidth-2,1),new Point(1,ActualHeight-2),new Point(ActualWidth-2,ActualHeight-2)}){var p=PointToScreen(point);int expected=point.Y<3?(point.X<3?13:14):(point.X<3?16:17);int xy=unchecked(((int)p.Y<<16)|((int)p.X&0xffff));if(SendMessage(h,0x84,IntPtr.Zero,(IntPtr)xy).ToInt32()!=expected)throw new Exception("Native corner sizing failed");}}
 [DllImport("user32.dll")]private static extern int GetWindowLong(IntPtr h,int index);
 [DllImport("user32.dll")]private static extern int SetWindowLong(IntPtr h,int index,int value);
 [DllImport("dwmapi.dll")]private static extern int DwmSetWindowAttribute(IntPtr h,int attribute,ref int value,int size);
 private void InitializeChrome(){var h=new WindowInteropHelper(this).Handle;SetWindowLong(h,-16,GetWindowLong(h,-16)&~0x00010000);HwndSource.FromHwnd(h).AddHook(WindowHook);try{int dark=1,round=2,none=unchecked((int)0xfffffffe);DwmSetWindowAttribute(h,20,ref dark,4);DwmSetWindowAttribute(h,33,ref round,4);DwmSetWindowAttribute(h,34,ref none,4);}catch(DllNotFoundException){}catch(EntryPointNotFoundException){} }
 private IntPtr WindowHook(IntPtr h,int msg,IntPtr w,IntPtr l,ref bool handled){if(msg==0xA3||(msg==0x112&&(w.ToInt64()&0xfff0)==0xf030)){handled=true;return IntPtr.Zero;}return IntPtr.Zero;}
 private sealed class RouteItem{public string ID,Label;public override string ToString(){return Label;}}
 private sealed class AppItem{public string Name,Path;public override string ToString(){return Name+" — "+Path;}}
}
