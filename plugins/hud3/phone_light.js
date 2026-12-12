// AutoJS6 · 手机端红绿灯读秒推送
// 来源：高德地图 App 的读秒播报/通知（车机侧中国版没有服务商注册，只能手机算、手机推）
// 用法：开无障碍，允许通知读取；高德开"红绿灯提醒"；改 CAR_IP 后运行

var CAR_IP = "10.173.189.1:8100";
var lastKey = "";

function pushLight(color, sec) {
    var k = color + sec;
    if (k === lastKey) return;
    lastKey = k;
    try {
        http.postJson("http://" + CAR_IP + "/light", { color: color, sec: sec }, { timeout: 1200 });
        log(color + " " + sec + "s -> HUD");
    } catch (e) { log("推送失败: " + e); }
}

function parse(txt) {
    if (!txt) return;
    var m = txt.match(/(红|绿|黄)灯[^0-9]{0,6}(\d{1,2})\s*秒/);
    if (!m) return;
    var c = m[1] === "红" ? "red" : (m[1] === "绿" ? "green" : "yellow");
    pushLight(c, parseInt(m[2]));
}

// 1) 监听通知（高德读秒一般是通知/悬浮播报）
events.observeNotification();
events.onNotification(function (n) {
    try {
        var t = (n.getText() || "") + " " + (n.getTitle() || "");
        parse(t);
    } catch (e) {}
});

// 2) 兜底：每 1 秒扫一遍屏幕文本（高德开了悬浮窗时才有）
setInterval(function () {
    try {
        var nodes = selector().classNameContains("Text").find();
        for (var i = 0; i < nodes.length; i++) {
            var t = nodes[i].text();
            if (t && /灯/.test(t) && /秒/.test(t)) { parse(t); break; }
        }
    } catch (e) {}
}, 1000);
