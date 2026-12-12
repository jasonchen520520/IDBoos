# 电脑 SSH 连车机跑（最快，不用 U 盘）

> 前提：**只有你这台办公机能连车机**（车机在 10.173.189.x，云电脑连不上，已验证 ping 不通）。

## 一、网络
- 车机 IP：`10.173.189.1`
- 你的电脑 IP：`10.173.189.11`（同网段，说明你连的是车机的热点/同一路由）
- 连不上先 `ping 10.173.189.1`，通了再往下

## 二、密钥
密钥文件：`%USERPROFILE%\.ssh\id4_ed25519`（车机 `/root/.ssh/authorized_keys` 里已加过它的公钥）

## 三、登录
```powershell
ssh -i "$env:USERPROFILE\.ssh\id4_ed25519" -o StrictHostKeyChecking=no root@10.173.189.1
```
进去后 `id` 确认是 root。

## 四、传脚本上去
```powershell
scp -i "$env:USERPROFILE\.ssh\id4_ed25519" -o StrictHostKeyChecking=no -r carlife-res root@10.173.189.1:/data/local/
```

## 五、跑探测
```powershell
ssh -i "$env:USERPROFILE\.ssh\id4_ed25519" -o StrictHostKeyChecking=no root@10.173.189.1 "cd /data/local/carlife-res && chmod +x *.sh && sh probe.sh"
```

## 六、把日志拉回来
```powershell
scp -i "$env:USERPROFILE\.ssh\id4_ed25519" -o StrictHostKeyChecking=no root@10.173.189.1:/data/local/carlife-res/probe-*.log .
```

## 七、改分辨率（P 挡停稳）
```powershell
ssh -i "$env:USERPROFILE\.ssh\id4_ed25519" root@10.173.189.1 "cd /data/local/carlife-res && sh set-res.sh 1280x720"
```

## 八、回滚
```powershell
ssh -i "$env:USERPROFILE\.ssh\id4_ed25519" root@10.173.189.1 "cd /data/local/carlife-res && sh rollback.sh"
```

## 九、连不上的排查
| 现象 | 原因 | 处理 |
|---|---|---|
| ping 不通 | 不在一网段 / 车机热点没连 | 先连车机热点，看电脑 IP 是否 10.173.189.x |
| `Connection refused` | 车机 sshd 没起 | 用 U 盘法进去 `systemctl status sshd` |
| `Permission denied` | 公钥没授权 | 用 U 盘法把公钥加进 `/root/.ssh/authorized_keys` |
| 连上就断 | 车机休眠/节能 | 保持上电，或加 `-o ServerAliveInterval=30` |

## 十、一条命令搞定全部（PowerShell 脚本）
`deploy-carlife.ps1` 已经放在同一目录，用法：

```powershell
powershell -ExecutionPolicy Bypass -File .\deploy-carlife.ps1 -Action probe
powershell -ExecutionPolicy Bypass -File .\deploy-carlife.ps1 -Action set -Res 1280x720
powershell -ExecutionPolicy Bypass -File .\deploy-carlife.ps1 -Action rollback
powershell -ExecutionPolicy Bypass -File .\deploy-carlife.ps1 -Action pull
```
