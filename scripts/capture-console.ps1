param([string]$Case, [string]$CaptureId)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
Set-Location -LiteralPath $root
$cases = [ordered]@{
 '01-infrastructure' = @('winget list --id Kubernetes.minikube --accept-source-agreements','minikube version','minikube status -p sentiment-lab','kubectl --context sentiment-lab get nodes')
 '02-image' = @("docker image inspect sentiment:1.0.2 --format '{{.Size}} bytes'",'Get-Content Dockerfile')
 '03-deployment' = @('kubectl --context sentiment-lab -n sentiment get deploy,pods,svc,ingress,hpa')
 '04-api' = @('curl.exe -si http://127.0.0.1:18082/api/sentiment?text=hello','curl.exe -si http://127.0.0.1:18081/api/sentiment?text=terrible')
 '05-monitoring' = @('helm --kube-context sentiment-lab list -n monitoring','kubectl --context sentiment-lab -n monitoring get pods')
 '06-hpa' = @('kubectl --context sentiment-lab -n sentiment get hpa','kubectl --context sentiment-lab -n sentiment get events --field-selector reason=SuccessfulRescale')
 '08-endpoint' = @('Select-String -Path src/main/java/lab/Application.java -Pattern "@GetMapping" -Context 0,15')
 '09-yaml' = @('Select-String -Path k8s/app.yaml -Pattern "^kind: (Deployment|Service|Ingress|HorizontalPodAutoscaler)$|^\s+replicas:|^\s+type: LoadBalancer|^\s+path: /api|^\s+name: cpu|^\s+averageUtilization:"')
}
if ($Case) {
    $Host.UI.RawUI.WindowTitle = "Sentiment evidence - $Case"
    Clear-Host
    foreach ($command in $cases[$Case]) {
        Write-Host "PS> $command" -ForegroundColor Cyan
        Invoke-Expression $command
        Write-Host
    }
    [IO.File]::WriteAllText((Join-Path $env:TEMP "sentiment-$Case-$CaptureId.ready"), '')
    $marker = Join-Path $env:TEMP "sentiment-$key-$captureId.ready"
    for ($i=0; $i -lt 100 -and -not (Test-Path -LiteralPath $marker); $i++) {
        Start-Sleep -Milliseconds 250
    }
    if (-not (Test-Path -LiteralPath $marker)) { throw "Commands did not finish: $title" }
    Remove-Item -LiteralPath $marker
    Start-Sleep -Milliseconds 2500
    exit
}
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class ConsoleCapture {
  [StructLayout(LayoutKind.Sequential)] public struct Rect { public int Left, Top, Right, Bottom; }
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out Rect rect);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
}
'@
[ConsoleCapture]::SetProcessDPIAware() | Out-Null
$captureId = [Guid]::NewGuid().ToString('N')
foreach ($key in $cases.Keys) {
    $exe = Join-Path $PSHOME 'powershell.exe'
    $arguments = '"' + $exe + '" -NoProfile -ExecutionPolicy Bypass -File "' + $PSCommandPath + '" -Case ' + $key + ' -CaptureId ' + $captureId
    Start-Process conhost.exe -ArgumentList $arguments -WindowStyle Maximized
    $title = "Sentiment evidence - $key"
    $window = $null
    for ($i=0; $i -lt 30 -and -not $window; $i++) {
        Start-Sleep -Milliseconds 250
        $window = Get-Process | Where-Object MainWindowTitle -eq $title | Select-Object -First 1
    }
    if (-not $window) { throw "Window not found: $title" }
    $handle = $window.MainWindowHandle
    [ConsoleCapture]::ShowWindow($handle,3) | Out-Null
    [ConsoleCapture]::SetForegroundWindow($handle) | Out-Null
    Start-Sleep -Seconds 3
    $rect = New-Object ConsoleCapture+Rect
    if ([ConsoleCapture]::GetForegroundWindow() -ne $handle -or -not [ConsoleCapture]::GetWindowRect($handle,[ref]$rect)) { throw "Cannot capture foreground window: $title" }
    $left = [Math]::Max(0,$rect.Left)
    $top = [Math]::Max(0,$rect.Top)
    $width = if ($key -eq "02-image") { 2200 } else { 1160 }
    $height = if ($key -in @("01-infrastructure","03-deployment")) { 540 } else { 450 }
    $bitmap = [Drawing.Bitmap]::new([Math]::Min($width,($rect.Right-$left-8)),[Math]::Min($height,($rect.Bottom-$top-8)))
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    try {
        $graphics.CopyFromScreen($left,$top,0,0,$bitmap.Size)
        $bitmap.Save((Join-Path $root "evidence/$key.png"),[Drawing.Imaging.ImageFormat]::Png)
    } finally {
        $graphics.Dispose()
        $bitmap.Dispose()
        [ConsoleCapture]::PostMessage($handle,16,[IntPtr]::Zero,[IntPtr]::Zero) | Out-Null
    }
}
