using System;
using System.ComponentModel;
using System.Net;
using System.Net.Sockets;
using System.Runtime.InteropServices;
using Microsoft.Win32;

// The installed client is x64. Change only the manual proxy bit for the
// current LAN connection, preserving the user's server, bypass and WPAD flags.
public static class EvgeniumWindowsNetwork {
    [StructLayout(LayoutKind.Sequential)]
    private struct OptionList {
        public int Size;
        public IntPtr Connection;
        public int Count, ErrorIndex;
        public IntPtr Options;
    }
    [StructLayout(LayoutKind.Explicit, Size=16)]
    private struct Option {
        [FieldOffset(0)] public int Id;
        [FieldOffset(8)] public int Flags;
        [FieldOffset(8)] public IntPtr StringValue;
    }
    [DllImport("wininet.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    private static extern bool InternetQueryOptionW(IntPtr handle, int option, ref OptionList list, ref int length);
    [DllImport("wininet.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    private static extern bool InternetSetOptionW(IntPtr handle, int option, ref OptionList list, int length);
    [DllImport("wininet.dll", EntryPoint="InternetSetOptionW", SetLastError=true)]
    private static extern bool Notify(IntPtr handle, int option, IntPtr buffer, int length);
    [DllImport("kernel32.dll")]
    private static extern IntPtr GlobalFree(IntPtr pointer);

    private static Option Access(Option option, bool write) {
        var list = new OptionList { Size=Marshal.SizeOf(typeof(OptionList)), Count=1 };
        list.Options=Marshal.AllocHGlobal(Marshal.SizeOf(typeof(Option)));
        try {
            Marshal.StructureToPtr(option,list.Options,false);
            int length=list.Size;
            bool ok=write ? InternetSetOptionW(IntPtr.Zero,75,ref list,length)
                          : InternetQueryOptionW(IntPtr.Zero,75,ref list,ref length);
            if(!ok) throw new Win32Exception(Marshal.GetLastWin32Error());
            return (Option)Marshal.PtrToStructure(list.Options,typeof(Option));
        } finally { Marshal.FreeHGlobal(list.Options); }
    }
    public static int ProxyFlags() { return Access(new Option {Id=10},false).Flags; }
    public static string ProxyServer() {
        var ptr=Access(new Option {Id=2},false).StringValue;
        try { return Marshal.PtrToStringUni(ptr) ?? ""; }
        finally { if(ptr!=IntPtr.Zero) GlobalFree(ptr); }
    }
    public static void SetManualProxy(int flags, string server) {
        int size=Marshal.SizeOf(typeof(Option));
        var list=new OptionList { Size=Marshal.SizeOf(typeof(OptionList)), Count=2 };
        list.Options=Marshal.AllocHGlobal(2*size);
        var address=Marshal.StringToHGlobalUni(server);
        try {
            Marshal.StructureToPtr(new Option {Id=1, Flags=flags},list.Options,false);
            Marshal.StructureToPtr(new Option {Id=2, StringValue=address},IntPtr.Add(list.Options,size),false);
            if(!InternetSetOptionW(IntPtr.Zero,75,ref list,list.Size))
                throw new Win32Exception(Marshal.GetLastWin32Error());
        } finally { Marshal.FreeHGlobal(address); Marshal.FreeHGlobal(list.Options); }
        Notify(IntPtr.Zero,39,IntPtr.Zero,0);
        Notify(IntPtr.Zero,37,IntPtr.Zero,0);
    }
    public static bool UsesManualProxy(string server) {
        var proxy=WebRequest.GetSystemWebProxy();
        var expected=new Uri("http://"+server);
        foreach(var url in new[]{"https://www.cloudflare.com/cdn-cgi/trace","https://discord.com/api/v10/gateway","https://api.ipify.org"}) {
            var uri=new Uri(url);
            Uri actual=proxy.GetProxy(uri);
            if(proxy.IsBypassed(uri) || actual==null || !expected.Equals(actual)) return false;
        }
        return true;
    }
    // A timeout, a policy denial or an answering proxy is insufficient evidence.
    public static bool RefusedLocalProxy(string server) {
        Uri uri;
        if(!System.Text.RegularExpressions.Regex.IsMatch(server,@"^(127(?:\.\d{1,3}){3}|\[::1\]):[1-9]\d{0,4}$") ||
           !Uri.TryCreate("http://"+server,UriKind.Absolute,out uri)) return false;
        IPAddress ip;
        if(!IPAddress.TryParse(uri.DnsSafeHost.Trim('[',']'),out ip) || !IPAddress.IsLoopback(ip)) return false;
        using(var sock=new Socket(ip.AddressFamily,SocketType.Stream,ProtocolType.Tcp)) {
            try {
                var ar=sock.BeginConnect(ip,uri.Port,null,null);
                using(var done=ar.AsyncWaitHandle) { if(!done.WaitOne(5200)) return false; }
                sock.EndConnect(ar);
                return false;
            } catch(SocketException e) { return e.SocketErrorCode==SocketError.ConnectionRefused; }
        }
    }
    public static bool ProxyIsManaged() {
        foreach(var hive in new[]{Registry.CurrentUser,Registry.LocalMachine}) {
            using(var control=hive.OpenSubKey(@"Software\Policies\Microsoft\Internet Explorer\Control Panel")) {
                if(control!=null && (Convert.ToInt32(control.GetValue("Proxy",0))!=0 ||
                                     Convert.ToInt32(control.GetValue("Autoconfig",0))!=0)) return true;
            }
            using(var settings=hive.OpenSubKey(@"Software\Policies\Microsoft\Windows\CurrentVersion\Internet Settings")) {
                if(settings==null) continue;
                foreach(var name in new[]{"ProxySettingsPerUser","ProxyEnable","ProxyServer","ProxyOverride","AutoConfigURL"})
                    if(settings.GetValue(name)!=null) return true;
            }
        }
        return false;
    }
}
