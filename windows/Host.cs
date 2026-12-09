using System;
using System.IO;
using System.Management.Automation;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Management.Automation.Runspaces;
using System.Windows.Forms;
internal static class Host {
    [DllImport("user32.dll")] private static extern bool SetProcessDpiAwarenessContext(IntPtr context);
    [STAThread] static int Main(string[] args) {
        // Per-monitor v2 keeps our caption and resize border usable on scaled displays.
        try { SetProcessDpiAwarenessContext((IntPtr)(-4)); } catch (EntryPointNotFoundException) {}
        string command = "gui";
        string expectedSid = "";
        string resultId = "";
        for (int i = 0; i < args.Length; i++) {
            if (args[i] == "--command" && i + 1 < args.Length) command = args[++i];
            else if (args[i] == "--expected-sid" && i + 1 < args.Length) expectedSid = args[++i];
            else if (args[i] == "--result-id" && i + 1 < args.Length) resultId = args[++i];
            else if (i == 0 && !args[i].StartsWith("-")) command = args[i];
            else { Console.Error.WriteLine("Unknown argument"); return 2; }
        }
        Mutex singleInstance = null;
        try {
            // The same windowed executable hosts privileged operations internally.
            // No console process or separately exposed CLI is required.
            if (command == "gui" || command == "widget") {
                bool created;
                singleInstance = new Mutex(true, "Local\\EvgeniumNetwork.Desktop", out created);
                if (!created) {
                    for (int attempt=0;attempt<20;attempt++) {
                        try {using(var open=EventWaitHandle.OpenExisting("Local\\EvgeniumNetwork.Open")){open.Set();return 0;}}
                        catch(WaitHandleCannotBeOpenedException){Thread.Sleep(100);}
                    }
                    MessageBox.Show("EvgeniumVPN ещё запускается. Повторите открытие через несколько секунд.", "EvgeniumVPN");return 0;
                }
            }
            using (var reader = new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream("Evgenium.ps1")))
            using (var runspace = RunspaceFactory.CreateRunspace())
            using (var ps = PowerShell.Create()) {
                runspace.ApartmentState=ApartmentState.STA;
                runspace.ThreadOptions=PSThreadOptions.UseCurrentThread;
                runspace.Open();ps.Runspace=runspace;
                ps.AddScript(reader.ReadToEnd()).AddParameter("Command", command).AddParameter("ExpectedSid", expectedSid).AddParameter("ResultId", resultId).AddParameter("ExecutableDirectory", AppDomain.CurrentDomain.BaseDirectory);
                var output = ps.Invoke();
                // The windowed executable has no attached console. Use the actual
                // inherited pipe and a fixed encoding for diagnostics workers.
                if (command.StartsWith("support-", StringComparison.Ordinal)) {
                    using (var writer = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false))) {
                        foreach (var item in output) if (item != null) writer.WriteLine(item.ToString());
                    }
                } else {
                    foreach (var item in output) if (item != null) Console.WriteLine(item.ToString());
                }
                if (ps.InvocationStateInfo.State == PSInvocationState.Failed) {
                    Exception reason = ps.InvocationStateInfo.Reason;
                    string detail = reason != null ? reason.Message : null;
                    if (string.IsNullOrEmpty(detail) && ps.Streams.Error.Count > 0 && ps.Streams.Error[0] != null) {
                        detail = ps.Streams.Error[0].ToString();
                    }
                    throw new Exception(string.IsNullOrEmpty(detail)
                        ? "EvgeniumVPN could not complete the operation."
                        : "EvgeniumVPN could not complete the operation: " + detail, reason);
                }
                var result = ps.Runspace.SessionStateProxy.GetVariable("EvgeniumExitCode");
                return result == null ? 0 : Convert.ToInt32(result);
            }
        } catch (Exception ex) {
            Exception root = ex.GetBaseException();
            Console.Error.WriteLine(root.GetType().Name + ": " + root.Message);
            if (command == "gui" || command == "widget" || command == "uninstall") {
                MessageBox.Show(
                    "Не удалось запустить EvgeniumVPN. Нужны Windows 10/11 x64 и Windows PowerShell 5.1.\n\nПричина: " + root.Message,
                    "EvgeniumVPN",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error);
            }
            return 1;
        } finally { if (singleInstance != null) singleInstance.Dispose(); }
    }
}
