// AutoJS6 · 手机端歌词推送（两行）
// 作用：读手机播放器的歌词控件，每 0.7 秒把"当前句 + 下一句"推给车机 hudd
// 用法：改 CAR_IP，然后点运行；挂后台需开"无障碍 + 后台运行"权限

var CAR_IP = "10.173.189.1:8100";
var INTERVAL = 700;
var last = "";

function push(body) {
    try {
        http.postJson("http://" + CAR_IP + "/lyric", body, { timeout: 1200 });
    } catch (e) { log("推送失败: " + e); }
}

function pickLines() {
    // 取屏幕上"最长的一条"当歌词行；它上面一条当下句，下面一条当上一句
    var nodes = selector().classNameContains("Text").find();
    var cand = [];
    for (var i = 0; i < nodes.length; i++) {
        var t = nodes[i].text();
        if (!t) continue;
        t = t.trim();
        if (t.length < 4 || t.length > 30) continue;
        if (/km\/h|分钟|剩余|导航|%/.test(t)) continue;
        var b = nodes[i].bounds();
        cand.push({ t: t, y: b.top, h: b.height });
    }
    cand.sort(function (a, b) { return a.y - b.y; });
    // 最长文本 = 当前句
    var cur = cand[0];
    for (var i = 1; i < cand.length; i++) {
        if (cand[i].t.length > cur.t.length) cur = cand[i];
    }
    var next = "";
    for (var i = 0; i < cand.length; i++) {
        if (cand[i].y > cur.y + 5) { next = cand[i].t; break; }
    }
    return cur.t + "\u0001" + next;
}

setInterval(function () {
    var s = pickLines();
    if (!s || s.indexOf("\u0001") < 0) return;
    if (s === last) return;
    last = s;
    var p = s.split("\u0001");
    push({ text: p[0], next: p[1] });
}, INTERVAL);
