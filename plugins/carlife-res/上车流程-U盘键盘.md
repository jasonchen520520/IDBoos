# 用 U 盘 + OTG 键盘上车跑（不联网也能做）

## 一、准备 U 盘（电脑上做）
1. U 盘格式 FAT32（车机挂载最稳）
2. 根目录建文件夹 `carlife-res`
3. 把这三个文件拷进去：
   - `probe.sh`
   - `set-res.sh`
   - `rollback.sh`

## 二、上车插 U 盘
U 盘插车机 USB 口，等 5 秒。

## 三、进 root shell
用你之前那条 OTG 键盘盲输通道进 root（就是你装插件时用的那个入口），进去后先确认：

```sh
id
```
要显示 `uid=0(root)`。

## 四、找到 U 盘并拷到车机本地
```sh
cat /proc/mounts | grep -i media
ls -l /media/mp000 2>/dev/null || ls -l /media
```

看到 `carlife-res` 目录后，拷到车机本地（拔 U 盘也能继续跑）：

```sh
mkdir -p /data/local/carlife-res
cp -a /media/mp000/carlife-res/*.sh /data/local/carlife-res/
cd /data/local/carlife-res
chmod +x *.sh
ls -l
```

## 五、先跑只读探测（这一步不改变任何东西）
```sh
sh probe.sh
```

跑完会打印，同时存到 `/data/local/carlife-res/probe-时间.log`。

**把日志拷回 U 盘带出来：**
```sh
cp /data/local/carlife-res/probe-*.log /media/mp000/
```

## 六、按探测结果改分辨率（P 挡、停稳再做）
日志里 `== 4. 二进制里的分辨率字符串 ==` 那段会列出车机支持的档位。挑一个手机也支持的（常见 1280x720）：

```sh
sh set-res.sh 1280x720
```

脚本会自动：备份原配置 → 改分辨率 → 重启 carlife → 验证进程活着。
如果 carlife 起不来，它会**自动回滚**。

## 七、验证
手机连上车机，打开 CarLife，看中控画面清晰度有没有变好。

## 八、不满意就回滚
```sh
sh rollback.sh
```

## 九、常见坑
- `ls /media` 下面是空的：U 盘没识别，换口或换盘（FAT32）
- `Permission denied`：没进 root，回到第三步
- `set-res.sh` 提示"配置里没有分辨率字段"：别硬改，把 probe 日志发我，我按实际配置写新脚本
- 改完黑屏：等 5 秒，脚本会自动回滚；万一没回滚，`sh rollback.sh` 手动跑
