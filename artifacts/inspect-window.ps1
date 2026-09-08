param([int]$ProcessId, [string]$Output = 'artifacts/window.png', [string]$Keys = '', [string]$Text = '', [string]$AfterKeys = '', [int]$ClickX = -1, [int]$ClickY = -1)
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName UIAutomationClient
Add-Type @'
using System;
using System.Runtime.InteropServices;
public class ThemeWindow {
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern IntPtr GetLastActivePopup(IntPtr h);
 [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
 [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint x, uint y, uint data, UIntPtr extra);
 [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
 [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
 [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool attach);
 [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
 [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int height, uint flags);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out Rect r);
 [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
 public struct Rect { public int Left, Top, Right, Bottom; }
}
'@
$p = Get-Process -Id $ProcessId
$h = $p.MainWindowHandle
[ThemeWindow]::SetProcessDPIAware() | Out-Null
[ThemeWindow]::ShowWindow($h, 9) | Out-Null
$h = [ThemeWindow]::GetLastActivePopup($h)
$ws = New-Object -ComObject WScript.Shell
$ws.AppActivate($ProcessId) | Out-Null
$foregroundPid = [uint32]0
$thread = [ThemeWindow]::GetWindowThreadProcessId([ThemeWindow]::GetForegroundWindow(), [ref]$foregroundPid)
$selfThread = [ThemeWindow]::GetCurrentThreadId()
[ThemeWindow]::AttachThreadInput($selfThread, $thread, $true) | Out-Null
[ThemeWindow]::SetForegroundWindow($h) | Out-Null
[ThemeWindow]::AttachThreadInput($selfThread, $thread, $false) | Out-Null
Start-Sleep -Milliseconds 500
[ThemeWindow]::GetWindowThreadProcessId([ThemeWindow]::GetForegroundWindow(), [ref]$foregroundPid) | Out-Null
if ($foregroundPid -ne $ProcessId) { throw 'Target did not acquire foreground; no keys sent.' }
foreach ($key in 16,17,18,160,161,162,163,164,165) { [ThemeWindow]::keybd_event($key,0,2,[UIntPtr]::Zero) }
if ($ClickX -ge 0) {
    [ThemeWindow]::SetCursorPos($ClickX, $ClickY) | Out-Null
    [ThemeWindow]::mouse_event(2,0,0,0,[UIntPtr]::Zero)
    [ThemeWindow]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
    Start-Sleep -Milliseconds 200
}
if ($Keys) { [System.Windows.Forms.SendKeys]::SendWait($Keys); Start-Sleep -Milliseconds 1000 }
if ($Text) {
    $savedClipboard = [System.Windows.Forms.Clipboard]::GetDataObject()
    try {
        [System.Windows.Forms.Clipboard]::SetText($Text)
        [System.Windows.Forms.SendKeys]::SendWait('^v')
        Start-Sleep -Milliseconds 500
    } finally {
        if ($savedClipboard) { [System.Windows.Forms.Clipboard]::SetDataObject($savedClipboard, $true) }
        else { [System.Windows.Forms.Clipboard]::Clear() }
    }
}
if ($AfterKeys) { [System.Windows.Forms.SendKeys]::SendWait($AfterKeys); Start-Sleep -Milliseconds 1500 }
foreach ($key in 16,17,18,160,161,162,163,164,165) { [ThemeWindow]::keybd_event($key,0,2,[UIntPtr]::Zero) }
$h = [ThemeWindow]::GetForegroundWindow()
$rect = New-Object ThemeWindow+Rect
[ThemeWindow]::GetWindowRect($h, [ref]$rect) | Out-Null
$bmp = New-Object System.Drawing.Bitmap ($rect.Right-$rect.Left),($rect.Bottom-$rect.Top)
$graphics = [System.Drawing.Graphics]::FromImage($bmp)
$graphics.CopyFromScreen($rect.Left,$rect.Top,0,0,$bmp.Size)
$bmp.Save((Join-Path (Get-Location) $Output),[System.Drawing.Imaging.ImageFormat]::Png)
$graphics.Dispose()
$bmp.Dispose()
$root = [System.Windows.Automation.AutomationElement]::FromHandle($h)
$root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition) |
    ForEach-Object { if ($_.Current.Name) { '{0} | {1} | {2}' -f $_.Current.ControlType.ProgrammaticName,$_.Current.Name,$_.Current.AutomationId } } |
    Select-Object -First 120
