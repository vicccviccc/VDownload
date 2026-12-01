using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using System.Windows.Forms;

internal static class Launcher
{
    private const string AppId = "VicDownload.Desktop";
    private static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    private static readonly string Data = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "VDownload");
    private static readonly string Log = Path.Combine(Data, "launcher.log");
    [DllImport("shell32.dll", CharSet = CharSet.Unicode)]
    private static extern int SetCurrentProcessExplicitAppUserModelID(string appId);

    [STAThread]
    private static int Main(string[] args)
    {
        SetCurrentProcessExplicitAppUserModelID(AppId);
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Directory.CreateDirectory(Data);
        if (args.Length == 1 && args[0] == "--check-python")
            return RunHidden("--preparar-python-msi");
        try
        {
            if (RunHidden("--verificar-msi") != 0)
            {
                using (var form = new Form())
                using (var icon = new Icon(Path.Combine(Root, "VicDownload.ico")))
                {
                    form.Text = "VicDownload";
                    form.Icon = icon;
                    form.StartPosition = FormStartPosition.CenterScreen;
                    form.FormBorderStyle = FormBorderStyle.FixedDialog;
                    form.MaximizeBox = false;
                    form.MinimizeBox = false;
                    form.ControlBox = false;
                    form.ClientSize = new Size(420, 150);
                    form.BackColor = Color.FromArgb(24, 24, 33);
                    var label = new Label { Text = "Preparando o VicDownload...", ForeColor = Color.White,
                        AutoSize = false, Location = new Point(24, 25), Size = new Size(372, 28),
                        Font = new Font("Segoe UI", 13, FontStyle.Bold) };
                    var detail = new Label { Text = "Verificando e instalando dependências necessárias.", ForeColor = Color.Gainsboro,
                        Location = new Point(24, 63), Size = new Size(372, 30) };
                    var progress = new ProgressBar { Style = ProgressBarStyle.Marquee, MarqueeAnimationSpeed = 30,
                        Location = new Point(24, 110), Size = new Size(372, 16) };
                    form.Controls.AddRange(new Control[] { label, detail, progress });
                    int result = -1;
                    Exception failure = null;
                    form.Shown += async (s, e) =>
                    {
                        try { result = await Task.Run(() => RunHidden("--preparar-msi")); }
                        catch (Exception ex) { failure = ex; }
                        finally { form.Close(); }
                    };
                    Application.Run(form);
                    if (failure != null) throw failure;
                    if (result != 0) throw new InvalidOperationException("Não foi possível preparar as dependências. Confira a internet e o WinGet.");
                }
            }
            var python = Path.Combine(Data, "msi-venv", "Scripts", "pythonw.exe");
            var start = new ProcessStartInfo(python, "-B \"" + Path.Combine(Root, "app.py") + "\"");
            start.WorkingDirectory = Root;
            start.UseShellExecute = false;
            start.CreateNoWindow = true;
            start.EnvironmentVariables["VICDOWNLOAD_MSI"] = "1";
            start.EnvironmentVariables["PATH"] = string.Join(";", new [] {
                Environment.GetEnvironmentVariable("PATH") ?? "",
                Environment.GetEnvironmentVariable("PATH", EnvironmentVariableTarget.Machine) ?? "",
                Environment.GetEnvironmentVariable("PATH", EnvironmentVariableTarget.User) ?? "",
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Microsoft", "WinGet", "Links")
            });
            using (var child = Process.Start(start)) { }
            return 0;
        }
        catch (Exception ex)
        {
            File.AppendAllText(Log, ex.ToString() + Environment.NewLine);
            MessageBox.Show(ex.Message + "\n\nRegistro: " + Log, "VicDownload", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }

    private static int RunHidden(string mode)
    {
        // Somente modos constantes, sem entrada externa interpretada pelo cmd.
        var info = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory, "cmd.exe"),
            "/d /c call instalar.bat " + mode);
        info.WorkingDirectory = Root;
        info.UseShellExecute = false;
        info.CreateNoWindow = true;
        info.RedirectStandardOutput = true;
        info.RedirectStandardError = true;
        info.RedirectStandardInput = true;
        using (var proc = new Process())
        {
            proc.StartInfo = info;
            using (var writer = new StreamWriter(Log, false))
            {
                object gate = new object();
                DataReceivedEventHandler capture = (s, e) => {
                    if (e.Data != null) lock (gate) { writer.WriteLine(e.Data); writer.Flush(); }
                };
                proc.OutputDataReceived += capture;
                proc.ErrorDataReceived += capture;
                proc.Start();
                proc.StandardInput.Close();
                proc.BeginOutputReadLine();
                proc.BeginErrorReadLine();
                proc.WaitForExit();
                return proc.ExitCode;
            }
        }
    }
}
