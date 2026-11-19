"""从同目录 CSV 绘制离线交互图和 PNG。需要 Python 3 和 Pillow。"""
import csv
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FIELDS = ("height_mm", "travel_mm", "left_camber_deg", "right_camber_deg",
          "left_toe_deg", "right_toe_deg")
REF = 415
TITLE = "塔顶上支点高度对轮跳的影响"
COLORS = ("#B45929", "#546C77", "#05766F")


def grid(rows):
    result = {}
    for row in rows:
        values = [row[name] for name in FIELDS] if isinstance(row, dict) else row
        h, t, lc, rc, lt, rt = map(float, values)
        if not all(math.isfinite(v) for v in (h, t, lc, rc, lt, rt)):
            raise ValueError("输入出现非有限数值")
        curve = result.setdefault(int(h), {})
        if int(t) in curve:
            raise ValueError(f"重复的高度和轮跳位置 {h}、{t}")
        curve[int(t)] = [lc, rc, lt, rt]
    if REF not in result or any(sorted(curve) != list(range(-25,26)) for curve in result.values()):
        raise ValueError("需要 415 mm 基准及每个高度从 −25 至 +25 mm 的完整曲线")
    return {h: [curve[t] for t in range(-25,26)] for h, curve in sorted(result.items())}


def font(size, bold=False):
    names = ("msyhbd.ttc", "NotoSansCJK-Bold.ttc", "PingFang.ttc", "simhei.ttf") if bold else (
        "msyh.ttc", "NotoSansCJK-Regular.ttc", "PingFang.ttc", "simhei.ttf")
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    raise OSError("请安装微软雅黑或思源黑体 CJK 字体以生成 PNG")


def scale_ticks(extreme):
    rough = max(extreme, 0.0001) / 2
    base = 10 ** math.floor(math.log10(rough))
    step = next(x for x in (1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 7.5, 10) if x*base >= rough-1e-12)*base
    return step, 2*step


def signed(value, precision=3):
    if abs(value) < 0.5 * 10**-precision:
        return f"{0:.{precision}f}"
    return f"{value:+.{precision}f}".replace("-", "−")


def chart_png(curves, output):
    w,h=1560,810
    image=Image.new("RGB",(w,h),"#F6F7F3")
    draw=ImageDraw.Draw(image)
    def label(pos, text, size, fill="#17373D", bold=False, anchor="la"):
        draw.text(pos,text,font=font(size,bold),fill=fill,anchor=anchor)
    label((58,28),"东风标致 207  /  前悬架",21,"#32716F",True)
    label((55,63),TITLE,48,bold=True)
    label((58,145),"同一轮跳位置对比塔顶 415 mm 基准。沿用旧版内球头高度（轮心上方 12 mm），静态定位相同。",23)
    for x,color,title in zip((62,350,657),COLORS,("高度 395 mm","高度 415 mm（基准）","高度 435 mm")):
        draw.line((x,221,x+54,221),fill=color,width=5)
        label((x+66,221),title,20,anchor="lm")
    heights=(395,415,435)
    for index,(title,get) in enumerate((("左前轮外倾",lambda q: q[0]),("前轴总前束",lambda q: q[2]+q[3]))):
        x=56+index*742
        draw.rounded_rectangle((x,262,x+716,701),15,fill="white",outline="#D2DFDB",width=2)
        label((x+24,282),title,28,bold=True)
        label((x+26,337),"与基准之差（°）",19,"#526A70")
        ys={k:[get(v)-get(b) for v,b in zip(curves[k],curves[REF])] for k in heights}
        step,limit=scale_ticks(max(abs(v) for arr in ys.values() for v in arr))
        l,r,top,bot=x+91,x+677,382,591
        def px(t):return l+(t+25)/50*(r-l)
        def py(v):return bot-(v+limit)/(2*limit)*(bot-top)
        for i in range(-2,3):
            v=i*step
            y=py(v)
            draw.line((l,y,r,y),fill="#CDD9D5" if i==0 else "#E7ECE8",width=2)
            label((l-10,y),signed(v),16,"#526A70",anchor="rm")
        for t in (-25,-15,0,15,25):
            xx=px(t)
            draw.line((xx,top,xx,bot),fill="#E9EEEB",width=1)
            label((xx,bot+10),("+" if t>0 else "")+str(t).replace("-","−"),17,"#526A70",anchor="ma")
        for k,color in zip(heights,COLORS):
            line=[(px(t),py(v)) for t,v in zip(range(-25,26),ys[k])]
            draw.line(line,fill=color,width=4,joint="curve")
        label(((l+r)/2,632),"轮心垂向位移（mm）",19,anchor="ma")
        label((x+25,668),f"+25 mm 时，395 mm 为 {signed(ys[395][-1])}°，435 mm 为 {signed(ys[435][-1])}°",18)
    label((58,735),"高度从静态轮心竖直量到运动学上支点 U。横轴负值为下垂，正值为压缩。",21)
    label((58,773),"外倾差为负表示轮胎上端更向内，前束差为正表示比基准更趋于前束。",19,"#526A70")
    image.save(output,optimize=True)


PAGE = r'''<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>207 前悬架 · 塔顶高度与轮跳</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f7f3;color:#183a40;font:16px/1.5 'Microsoft YaHei',system-ui,sans-serif}
main{max-width:1200px;margin:auto;padding:32px clamp(16px,4vw,56px) 48px}h1{font-size:clamp(27px,4vw,43px);margin:0;letter-spacing:-.04em}
h2{font-size:19px;margin:0}.eyebrow{color:#226b69;font-size:14px;font-weight:700;margin:0 0 5px}p{margin:8px 0;color:#51676b}
.settings,.plot,.readout{background:white;border:1px solid #d3ded9;border-radius:12px}.settings{padding:17px 20px;margin:20px 0 14px}
.row{display:flex;gap:12px 24px;align-items:center;flex-wrap:wrap}.row+.row{margin-top:14px}label{font-weight:600}select,button{font:inherit;background:#fff;color:#173a40;border:1px solid #a1b5af;border-radius:6px;padding:4px 8px}
select:focus-visible,button:focus-visible,input:focus-visible{outline:3px solid #eea963;outline-offset:1px}button{cursor:pointer;color:#216b66}button:hover{background:#e8f3ef}.quick{display:flex;gap:6px;flex-wrap:wrap}
.plots{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.plot{padding:16px;min-width:0}.head{display:flex;justify-content:space-between;gap:4px;align-items:center;min-height:34px}.head select{font-size:14px;max-width:52%}.legend{font-size:14px;margin:5px 0}.leg{margin-right:16px;color:#155d5c}.leg.second{color:#9a451d}
svg{display:block;width:100%;height:auto;font:13px 'Microsoft YaHei',sans-serif;color:#50666a;touch-action:pan-y}.readout{margin-top:14px;padding:16px 20px}.readout input{accent-color:#08776f;width:min(420px,100%);margin:0}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;margin:10px 0 0}tbody tr{border-top:1px solid #e1e9e3}td,th{padding:5px 7px;text-align:right;font-size:15px}td:first-child,th:first-child{text-align:left}th{font-weight:600;color:#50666a}.small{font-size:14px}.tab{overflow-x:auto}.range{display:flex;gap:16px;align-items:center;flex-wrap:wrap}
footer{margin-top:24px;padding-top:12px;border-top:1px solid #d3ded9;color:#51676b;font-size:14px}footer a{color:#155d5c;text-underline-offset:2px}
@media(max-width:800px){.plots{grid-template-columns:1fr}.head{min-height:28px}}@media(max-width:450px){main{padding:18px 10px}.plot,.readout,.settings{padding:12px}.row{gap:8px 12px}td,th{font-size:13px;padding:5px 3px}}
</style><main><p class="eyebrow">东风标致 207 / 前悬架</p><h1>塔顶高度与轮跳</h1><p>本次塔顶扫描沿用旧版齿条位置，内球头位于轮心上方 12 mm。支柱上支点 U 的高度从本侧静态轮心向上量。左右轮同向跳动，各方案采用相同静态定位。</p>
<div class="settings"><div class="row"><label>左侧 U 高度 <select id="left" aria-label="左侧上支点高度"></select></label><label>右侧 U 高度 <select id="right" aria-label="右侧上支点高度"></select></label>
<label>纵轴 <select id="mode"><option value="ref">与 415 mm 基准之差</option><option value="abs">预测角度（带符号）</option><option value="static">与零轮跳之差</option></select></label></div>
<div class="row"><span>预设高度（左 / 右，mm）</span><span class="quick"><button data-pair="395,395">395 / 395</button><button data-pair="415,415">415 / 415</button><button data-pair="435,435">435 / 435</button><button data-pair="435,480">435 / 480</button></span></div></div>
<div class="plots"><section class="plot"><div class="head"><h2>单轮外倾</h2></div><div class="legend"><span class="leg">━ 左前</span><span class="leg second">┄ 右前</span></div><svg id="camber" viewBox="0 0 480 258" role="img" aria-label="左右前轮外倾角随轮跳变化曲线"></svg></section>
<section class="plot"><div class="head"><h2>前束</h2><select aria-label="前束曲线" id="toeType"><option value="total">前轴总前束</option><option value="single">左右单轮前束</option></select></div><div class="legend" id="toeLegend"></div><svg id="toe" viewBox="0 0 480 258" role="img" aria-label="前束角随轮跳变化曲线"></svg></section></div>
<section class="readout"><div class="range"><label for="travel">轮跳位置　<output id="travelValue"></output></label><input type="range" id="travel" min="-25" max="25" value="25" step="1"></div><div class="tab"><table><thead><tr><th>角度（°）</th><th>当前预测</th><th>相对静态</th><th>相对 415 mm</th></tr></thead><tbody id="dataBody"></tbody></table></div></section>
<p class="small">负轮跳为下垂，正轮跳为压缩。负外倾表示车轮上端向内，正前束表示车轮前端向内。每侧高度 375–495 mm 为试算范围。手量的塔顶中心 S 与运动学上支点 U 之间的偏移待核实。</p>
<footer>© 2026 xymooner · <a href="https://github.com/xymooner/dongfeng-peugeot-207-suspension/tree/v0.1">东风标致 207 悬架几何与轮跳仿真 v0.1</a> · 内嵌数据采用 <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · 程序采用 <a href="https://github.com/xymooner/dongfeng-peugeot-207-suspension/blob/v0.1/licenses/MIT.txt">MIT</a></footer>
<!-- Embedded program license
MIT License

Copyright (c) 2026 xymooner

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
-->
</main><script>
"use strict";
const data=__DATA__;
const byId=id=>document.getElementById(id), left=byId("left"), right=byId("right"), mode=byId("mode"), travel=byId("travel"), toeType=byId("toeType");
for(const select of [left,right]) for(const k of Object.keys(data)){select.add(new Option(k+" mm",k))}
left.value=435;right.value=435;
const ref=data["415"], labels=["左前外倾","右前外倾","左前前束","右前前束","前轴总前束"];
function sign(v,d){return Math.abs(v)<0.5*10**-d?(0).toFixed(d):(v>0?"+":"−")+Math.abs(v).toFixed(d)}
function raw(i,l,r){return [l[i][0],r[i][1],l[i][2],r[i][3],l[i][2]+r[i][3]]}
function values(i,l,r,kind){const a=raw(i,l,r);if(kind==="abs")return a;const b=kind==="ref"?raw(i,ref,ref):raw(25,l,r);return a.map((v,j)=>v-b[j])}
const W=480,H=258,L=62,R=458,T=29,B=200, ns="http://www.w3.org/2000/svg";
function put(root,name,attrs,content){const e=document.createElementNS(ns,name);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);if(content!=null)e.textContent=content;root.append(e);return e}
function draw(root,series,index){
  root.replaceChildren();let min=Infinity,max=-Infinity;for(const s of series)for(const v of s.ys){min=Math.min(min,v);max=Math.max(max,v)}
  if(mode.value!=="abs"){min=Math.min(0,min);max=Math.max(0,max)}
  if(max-min<0.00001){min-=0.01;max+=0.01}
  const unit=(max-min)/4,mag=10**Math.floor(Math.log10(unit)),step=[1,2,2.5,5,10].find(s=>s>=unit/mag-1e-9)*mag;
  let low=Math.floor(min/step+1e-9)*step,hi=Math.ceil(max/step-1e-9)*step;
  const x=i=>L+i*(R-L)/50,y=v=>B-(v-low)*(B-T)/(hi-low);
  function line(x1,y1,x2,y2,color,dash){const attr={x1,y1,x2,y2,stroke:color};if(dash)attr["stroke-dasharray"]=dash;put(root,"line",attr)}
  function text(x,y,s,anchor="middle"){put(root,"text",{x,y,"text-anchor":anchor,fill:"#52666a"},s)}
  const decimals=Math.max(1,Math.min(4,Math.ceil(-Math.log10(step)+.01)+1));
  for(let v=low,n=0;v<=hi+step*1e-6&&n<15;v+=step,n++){line(L,y(v),R,y(v),Math.abs(v)<1e-9?"#a7bcb5":"#e2eae4");text(L-9,y(v)+4,sign(v,decimals),"end")}
  for(const t of [-25,-15,0,15,25]){line(x(t+25),T,x(t+25),B,"#e6ece8");text(x(t+25),B+20,sign(t,0))}
  text(L,15,mode.value==="abs"?"角度（°）":"角度差（°）","start");text((L+R)/2,B+48,"轮心垂向位移（mm）");
  for(const s of series){const path=s.ys.map((v,i)=>(i?"L":"M")+x(i).toFixed(2)+" "+y(v).toFixed(2)).join(" ");const attr={d:path,fill:"none",stroke:s.color,"stroke-width":2.7};if(s.second)attr["stroke-dasharray"]="8 5";put(root,"path",attr)}
  line(x(index),T,x(index),B,"#6a8083","3 4");
  for(const s of series){put(root,"circle",{cx:x(index),cy:y(s.ys[index]),r:s.second?3:4.6,fill:s.second?"#fff":s.color,stroke:s.color,"stroke-width":1.8})}
}
function update(){
  const l=data[left.value],r=data[right.value], i=Number(travel.value)+25;
  const curves=ref.map((_,j)=>values(j,l,r,mode.value));
  const one=(j,second=false)=>({ys:curves.map(row=>row[j]),color:second?"#a14c22":"#08756e",second});
  draw(byId("camber"),[one(0),one(1,true)],i);
  const total=toeType.value==="total";draw(byId("toe"),total?[one(4)]:[one(2),one(3,true)],i);
  byId("toeLegend").innerHTML=total?'<span class="leg">━ 左前 + 右前</span>':'<span class="leg">━ 左前</span><span class="leg second">┄ 右前</span>';
  byId("travelValue").textContent=sign(i-25,0)+" mm";const cols=["abs","static","ref"].map(kind=>values(i,l,r,kind));
  byId("dataBody").innerHTML=labels.map((name,j)=>"<tr><td>"+name+"</td>"+cols.map(col=>"<td>"+sign(col[j],4)+"</td>").join("")+"</tr>").join("")
}
for(const el of [left,right,mode,toeType,travel])el.addEventListener("input",update);
for(const el of document.querySelectorAll("[data-pair]"))el.addEventListener("click",()=>{[left.value,right.value]=el.dataset.pair.split(",");update()});
for(const el of [byId("camber"),byId("toe")])el.addEventListener("pointerdown",evt=>{const box=el.getBoundingClientRect(),u=(evt.clientX-box.left)*W/box.width;travel.value=Math.round(Math.max(0,Math.min(50,(u-L)*50/(R-L))))-25;update()});
update();
</script></html>'''


def render(rows, folder):
    folder = Path(folder)
    curves = grid(rows)
    chart_png(curves, folder / "塔顶高度对比.png")
    data = json.dumps(curves, separators=(",", ":"), allow_nan=False)
    (folder/"塔顶高度对比.html").write_text(PAGE.replace("__DATA__",data), encoding="utf-8")


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent
    with (folder/"塔顶高度与轮跳.csv").open(encoding="utf-8-sig",newline="") as source:
        render(csv.DictReader(source), folder)

