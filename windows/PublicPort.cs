using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Web.Script.Serialization;

public sealed class EvgeniumPort : IDisposable {
    private Process child;
    private string address = "";

    public string Address {
        get { return child != null && !child.HasExited ? address : ""; }
    }

    public void Open(string token, string device, int local, string protocol) {
        if (local < 1 || local > 65535 || (protocol != "tcp" && protocol != "udp" && protocol != "both"))
            throw new ArgumentException("Введите локальный порт от 1 до 65535.");
        Dispose();
        string root = Path.GetDirectoryName(typeof(EvgeniumPort).Assembly.Location);
        var start = new ProcessStartInfo(Path.Combine(root, "port-runtime", "python.exe"), "-I public_port.py");
        start.WorkingDirectory = root;
        start.UseShellExecute = false;
        start.CreateNoWindow = true;
        start.RedirectStandardInput = true;
        start.RedirectStandardOutput = true;
        child = Process.Start(start);
        try {
            var json = new JavaScriptSerializer().Serialize(new { token=token, device=device, port=local, protocol=protocol });
            byte[] data = Encoding.UTF8.GetBytes(json+"\n");
            child.StandardInput.BaseStream.Write(data, 0, data.Length);
            child.StandardInput.BaseStream.Flush();
            Array.Clear(data, 0, data.Length);
            var ready = child.StandardOutput.ReadLineAsync();
            var timer = Stopwatch.StartNew();
            while (!ready.Wait(100)) {
                if (timer.ElapsedMilliseconds > 25000) throw new TimeoutException("HSVDS не ответил вовремя.");
                EvgeniumDesktop.PumpEvents();
            }
            if (!Regex.IsMatch(ready.Result ?? "", @"\A195\.209\.211\.163:32[01][0-9]{2}\z"))
                throw new InvalidOperationException("HSVDS не открыл порт. Проверьте токен и связь с сервером.");
            address = ready.Result;
        } catch { Dispose(); throw; }
    }

    public void Dispose() {
        if (child == null) return;
        try {
            child.StandardInput.Close();
            if (!child.WaitForExit(2000)) child.Kill();
        } finally {
            child.Dispose();
            child = null;
            address = "";
        }
    }
}
