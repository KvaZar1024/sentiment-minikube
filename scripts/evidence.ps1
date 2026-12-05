$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$env:PYTHONIOENCODING = 'utf-8'
$dir = Join-Path $PSScriptRoot '../evidence'
[IO.Directory]::CreateDirectory($dir) | Out-Null
function Save-Evidence($Name, $Commands) {
    $out = foreach ($item in $Commands) {
        '> ' + $item
        & ([scriptblock]::Create($item)) | Out-String -Stream -Width 180
        ''
    }
    [IO.File]::WriteAllLines((Join-Path $dir "$Name.txt"), [string[]]$out)
}
Save-Evidence '01-infrastructure' @('minikube version', 'winget list --id Kubernetes.minikube --accept-source-agreements', 'minikube status -p sentiment-lab', 'kubectl --context sentiment-lab get nodes -o wide', 'minikube addons list -p sentiment-lab | Select-String "metrics-server|ingress"')
Save-Evidence '02-image' @("docker image inspect sentiment:1.0.2 --format '{{.Id}} {{.Size}} bytes'", 'Get-Content Dockerfile')
Save-Evidence '03-deployment' @('kubectl --context sentiment-lab -n sentiment get deploy,pods,svc,ingress,hpa -o wide', 'kubectl --context sentiment-lab -n sentiment top pods')
Save-Evidence '04-api' @('curl.exe -si http://127.0.0.1:18082/api/sentiment?text=hello', 'curl.exe -si http://127.0.0.1:18082/api/sentiment?text=terrible', 'curl.exe -si http://127.0.0.1:18082/api/sentiment?text=today', 'curl.exe -si http://127.0.0.1:18082/api/sentiment?text=', 'curl.exe -si http://127.0.0.1:18081/api/sentiment?text=hello')
Save-Evidence '05-monitoring' @('helm --kube-context sentiment-lab list -n monitoring', 'kubectl --context sentiment-lab -n monitoring get pods', 'kubectl --context sentiment-lab -n sentiment get servicemonitor,configmap')
$load = Start-Process python -ArgumentList 'scripts/load.py 120' -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $dir '07-load.txt') -RedirectStandardError (Join-Path $dir 'load-errors.txt')
$history = for ($sample = 0; $sample -lt 20; $sample++) {
    Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'
    kubectl --context sentiment-lab -n sentiment get hpa
    Start-Sleep -Seconds 10
}
[IO.File]::WriteAllLines((Join-Path $dir '06-hpa.txt'), [string[]]$history)
$load.WaitForExit()
