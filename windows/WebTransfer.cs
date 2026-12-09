using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Cache;
using System.Text;
using System.Threading.Tasks;

// Strictly .NET Framework 4.0 / C# 5 compatible async HTTP helpers.
public static class EvgeniumHttp {
    public sealed class ApiReply {
        public int StatusCode;
        public string Body;
    }

    private static void PumpWait(Task task, int timeoutMs, Action onTimeout, Action onWait) {
        Stopwatch watch = Stopwatch.StartNew();
        while (!task.IsCompleted) {
            try {
                if (task.Wait(50)) {
                    break;
                }
            } catch (AggregateException) {
                break;
            }
            if (onWait != null) {
                onWait();
            }
            if (watch.ElapsedMilliseconds >= timeoutMs) {
                if (onTimeout != null) {
                    try { onTimeout(); } catch {}
                }
                throw new TimeoutException("Превышено время ожидания сетевой операции.");
            }
        }
        task.GetAwaiter().GetResult();
    }

    private static string ReadStreamLimited(Stream stream, int maxBytes, int timeoutMs, Action onTimeout, Action onWait) {
        byte[] buffer = new byte[maxBytes];
        int length = 0;
        while (length < buffer.Length) {
            Task<int> readTask = stream.ReadAsync(buffer, length, buffer.Length - length);
            PumpWait(readTask, timeoutMs, onTimeout, onWait);
            int n = readTask.GetAwaiter().GetResult();
            if (n == 0) {
                break;
            }
            length += n;
        }
        if (length == buffer.Length) {
            throw new InvalidOperationException("Слишком большой ответ сервера.");
        }
        return Encoding.UTF8.GetString(buffer, 0, length);
    }

    public static string GetString(string url, int timeoutMs, bool allowRedirect, Action onWait) {
        HttpWebRequest request = (HttpWebRequest)WebRequest.Create(url);
        request.AllowAutoRedirect = allowRedirect;
        request.Timeout = timeoutMs;
        request.ReadWriteTimeout = timeoutMs;
        request.CachePolicy = new RequestCachePolicy(RequestCacheLevel.NoCacheNoStore);
        request.UserAgent = "EvgeniumVPN-Windows";

        Task<WebResponse> respTask = request.GetResponseAsync();
        PumpWait(respTask, timeoutMs, request.Abort, onWait);
        using (HttpWebResponse response = (HttpWebResponse)respTask.GetAwaiter().GetResult())
        using (Stream stream = response.GetResponseStream()) {
            return ReadStreamLimited(stream, 1048576, timeoutMs, request.Abort, onWait);
        }
    }

    public static void DownloadFile(string url, string destination, int timeoutMs, Action<long, long> onProgress, Action onWait) {
        HttpWebRequest request = (HttpWebRequest)WebRequest.Create(url);
        request.AllowAutoRedirect = true;
        request.Timeout = timeoutMs;
        request.ReadWriteTimeout = 20000;
        request.CachePolicy = new RequestCachePolicy(RequestCacheLevel.NoCacheNoStore);
        request.UserAgent = "EvgeniumVPN-Windows";

        Stopwatch totalWatch = Stopwatch.StartNew();
        Task<WebResponse> respTask = request.GetResponseAsync();
        PumpWait(respTask, Math.Min(timeoutMs, 30000), request.Abort, onWait);

        using (HttpWebResponse response = (HttpWebResponse)respTask.GetAwaiter().GetResult())
        using (Stream stream = response.GetResponseStream())
        using (FileStream file = new FileStream(destination, FileMode.Create, FileAccess.Write, FileShare.None, 32768)) {
            long total = response.ContentLength;
            long downloaded = 0;
            byte[] buffer = new byte[32768];
            Stopwatch reportWatch = Stopwatch.StartNew();
            if (onProgress != null) {
                onProgress(0, total);
            }
            while (true) {
                int remaining = timeoutMs - (int)totalWatch.ElapsedMilliseconds;
                if (remaining <= 0) {
                    try { request.Abort(); } catch {}
                    throw new TimeoutException("Превышено общее время загрузки обновления.");
                }
                int chunkTimeout = Math.Min(20000, remaining);
                Task<int> readTask = stream.ReadAsync(buffer, 0, buffer.Length);
                PumpWait(readTask, chunkTimeout, request.Abort, onWait);
                int n = readTask.GetAwaiter().GetResult();
                if (n == 0) {
                    break;
                }
                file.Write(buffer, 0, n);
                downloaded += n;
                if (onProgress != null && reportWatch.ElapsedMilliseconds >= 150) {
                    onProgress(downloaded, total);
                    reportWatch.Restart();
                }
            }
            file.Flush();
            if (onProgress != null) {
                onProgress(downloaded, total);
            }
        }
    }

    public static ApiReply RequestJson(string url, string method, string csrf, byte[] body, CookieContainer cookies, IWebProxy proxy, int timeoutMs, Action onWait) {
        HttpWebRequest request = (HttpWebRequest)WebRequest.Create(url);
        request.AllowAutoRedirect = false;
        request.KeepAlive = false;
        request.Timeout = timeoutMs;
        request.ReadWriteTimeout = timeoutMs;
        request.CookieContainer = cookies;
        request.Proxy = proxy;
        if (!string.IsNullOrEmpty(method)) {
            request.Method = method;
        }
        if (onWait == null) {
            if (body != null) {
                request.Method = "POST";
                request.Headers["X-CSRF-Token"] = csrf ?? "";
                request.ContentType = "application/json";
                request.ContentLength = body.Length;
                using (Stream reqStream = request.GetRequestStream()) {
                    reqStream.Write(body, 0, body.Length);
                }
            }
            using (HttpWebResponse response = (HttpWebResponse)request.GetResponse())
            using (Stream stream = response.GetResponseStream()) {
                byte[] buffer = new byte[16384];
                int length = 0;
                while (length < buffer.Length) {
                    int n = stream.Read(buffer, length, buffer.Length - length);
                    if (n == 0) {
                        break;
                    }
                    length += n;
                }
                if (length == buffer.Length) {
                    throw new InvalidOperationException("Слишком большой ответ сервера.");
                }
                return new ApiReply {
                    StatusCode = (int)response.StatusCode,
                    Body = Encoding.UTF8.GetString(buffer, 0, length)
                };
            }
        }
        if (body != null) {
            request.Method = "POST";
            request.Headers["X-CSRF-Token"] = csrf ?? "";
            request.ContentType = "application/json";
            request.ContentLength = body.Length;
            Task<Stream> reqStreamTask = request.GetRequestStreamAsync();
            PumpWait(reqStreamTask, timeoutMs, request.Abort, onWait);
            using (Stream reqStream = reqStreamTask.GetAwaiter().GetResult()) {
                Task writeTask = reqStream.WriteAsync(body, 0, body.Length);
                PumpWait(writeTask, timeoutMs, request.Abort, onWait);
                writeTask.GetAwaiter().GetResult();
            }
        }
        Task<WebResponse> respTask = request.GetResponseAsync();
        PumpWait(respTask, timeoutMs, request.Abort, onWait);
        using (HttpWebResponse response = (HttpWebResponse)respTask.GetAwaiter().GetResult())
        using (Stream stream = response.GetResponseStream()) {
            string text = ReadStreamLimited(stream, 16384, timeoutMs, request.Abort, onWait);
            return new ApiReply {
                StatusCode = (int)response.StatusCode,
                Body = text
            };
        }
    }
}
