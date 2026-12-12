param(
  [string]$Target = "10.173.189.1",
  [string]$Key = "$env:USERPROFILE\.ssh\id4_ed25519",
  [ValidateSet("probe","set","rollback","pull","upload")]
  [string]$Action = "probe",
  [string]$Res = "1280x720"
)
$ErrorActionPreference = "Stop"
$sshOpts = @("-i", $Key, "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=8")
$remoteDir = "/data/local/carlife-res"

function Run-Remote([string]$cmd) { & ssh @sshOpts "root@$Target" $cmd }

switch ($Action) {
  "upload" {
    & scp @sshOpts -r ".\carlife-res" "root@$Target:/data/local/"
    Write-Host "已上传到 $remoteDir"
  }
  "probe" {
    & scp @sshOpts -r ".\carlife-res" "root@$Target:/data/local/"
    Run-Remote "cd $remoteDir && chmod +x *.sh && sh probe.sh"
    Write-Host "`n日志在车机：$remoteDir/probe-*.log（用 -Action pull 拉回来）"
  }
  "set" {
    Run-Remote "cd $remoteDir && sh set-res.sh $Res"
  }
  "rollback" {
    Run-Remote "cd $remoteDir && sh rollback.sh"
  }
  "pull" {
    & scp @sshOpts "root@$Target:$remoteDir/probe-*.log" "."
    Write-Host "日志已拉到当前目录"
  }
}
