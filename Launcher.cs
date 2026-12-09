using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

internal static class Launcher
{
    [STAThread]
    private static void Main()
    {
        string folder = AppDomain.CurrentDomain.BaseDirectory;
        string script = Path.Combine(folder, "text_typer.pyw");
        if (!File.Exists(script))
        {
            MessageBox.Show("Missing text_typer.pyw next to this launcher.", "Text Typer");
            return;
        }

        string pythonw = FindOnPath("pythonw.exe");
        if (pythonw == null)
        {
            MessageBox.Show("Python 3 with tkinter is required. Add pythonw.exe to PATH.", "Text Typer");
            return;
        }

        try
        {
            ProcessStartInfo info = new ProcessStartInfo(pythonw, "\"" + script + "\"");
            info.WorkingDirectory = folder;
            info.UseShellExecute = false;
            info.CreateNoWindow = true;
            Process.Start(info);
        }
        catch (Exception error)
        {
            MessageBox.Show(error.Message, "Text Typer could not start");
        }
    }

    private static string FindOnPath(string fileName)
    {
        string paths = Environment.GetEnvironmentVariable("PATH") ?? "";
        foreach (string raw in paths.Split(Path.PathSeparator))
        {
            string directory = raw.Trim().Trim('"');
            if (directory.Length == 0) continue;
            try
            {
                string candidate = Path.Combine(directory, fileName);
                if (File.Exists(candidate)) return candidate;
            }
            catch (ArgumentException) { }
        }
        return null;
    }
}
