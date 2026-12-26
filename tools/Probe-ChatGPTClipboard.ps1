[CmdletBinding()]
param([Int64]$Handle = 4327700)
$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class EvaClipboardProbe {
  [StructLayout(LayoutKind.Sequential)]
  public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
  [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hWnd);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr hWnd, StringBuilder text, int count);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr hWnd, StringBuilder text, int count);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint flags, uint dx, uint dy, uint data, UIntPtr extra);
  public static void Click(int x, int y) {
    SetCursorPos(x,y); System.Threading.Thread.Sleep(120);
    mouse_event(0x0002,0,0,0,UIntPtr.Zero); System.Threading.Thread.Sleep(60);
    mouse_event(0x0004,0,0,0,UIntPtr.Zero);
  }
}
'@
$hwnd = [IntPtr]$Handle
if (-not [EvaClipboardProbe]::IsWindow($hwnd) -or -not [EvaClipboardProbe]::IsWindowVisible($hwnd)) {
  throw 'TARGET_WINDOW_NOT_AVAILABLE'
}
$title = New-Object System.Text.StringBuilder 512
$class = New-Object System.Text.StringBuilder 256
[void][EvaClipboardProbe]::GetWindowText($hwnd,$title,$title.Capacity)
[void][EvaClipboardProbe]::GetClassName($hwnd,$class,$class.Capacity)
if ($title.ToString() -notmatch 'ChatGPT' -or $class.ToString() -ne 'Chrome_WidgetWin_1') {
  throw 'WINDOW_IDENTITY_MISMATCH'
}
$rect = New-Object EvaClipboardProbe+RECT
[void][EvaClipboardProbe]::GetWindowRect($hwnd,[ref]$rect)
$width = $rect.Right-$rect.Left
$height = $rect.Bottom-$rect.Top
if ($width -lt 600 -or $height -lt 400) { throw 'WINDOW_BOUNDS_INVALID' }
[void][EvaClipboardProbe]::SetForegroundWindow($hwnd)
Start-Sleep -Milliseconds 400
if ([EvaClipboardProbe]::GetForegroundWindow() -ne $hwnd) { throw 'WINDOW_NOT_FOREGROUND' }
# Click in the conversation body, not the composer or address bar.
[EvaClipboardProbe]::Click([int]($rect.Left+$width*0.50),[int]($rect.Top+$height*0.50))
Start-Sleep -Milliseconds 400
$shell = New-Object -ComObject WScript.Shell
$shell.SendKeys('^a')
Start-Sleep -Milliseconds 300
$shell.SendKeys('^c')
Start-Sleep -Milliseconds 800
$copied = Get-Clipboard -Raw
$shell.SendKeys('{ESC}')
if ($null -eq $copied) { $copied = '' }
"WINDOW_HANDLE=$Handle"
"WINDOW_TITLE=$($title.ToString())"
"WINDOW_BOUNDS=$($width)x$($height)"
"CLIPBOARD_LENGTH=$($copied.Length)"
if ($copied.Length -gt 0) {
  '---COPIED_TEXT_BEGIN---'
  $copied.Substring(0,[Math]::Min(4000,$copied.Length))
  '---COPIED_TEXT_END---'
}
