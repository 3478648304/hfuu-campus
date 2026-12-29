// SPDX-License-Identifier: MIT
"use strict";
const get = id => document.getElementById(id);
const zoneNames = {all:"校园全景", west:"一期　·　锦绣大道 158 号", east:"二、三期　·　锦绣大道 99 号", hall:"游泳馆　·　52 栋"};
// Model X, Y. Labels have separate positions in percent for legibility.
const points = [
  ["south","一期南门",-898,104,15,48,"south"],
  ["sq","校训广场",-898,182,14.7,28,"doves"],
  ["bridge","善思楼",-813,210,35,25,"bridge"],
  ["track","运动场",-558,-110,25.3,65,"track"],
  ["activity","活动中心",-319,-141,44,77,"activity"],
  ["library","图书馆",-154,-117,49,45,"library"],
  ["north","北二门",0,1,62,32,"north"],
  ["avenue","林荫道",29,-65,77,46,"avenue"],
  ["tower","35 栋",0,-209,61.8,75.6,"tower"],
  ["lake","湖畔",206,-267,86,65,"pair"],
  ["bike","骑行道",349,-506,91,84,"bike"],
  ["hall","游泳馆",332,-557,66,92,"aerial"]
];
let activeRoute=route, flying=false, fps=30, endFrame=1920;
const duration=()=>flying?"01:40":"01:04";
const pad = n => String(n).padStart(2,"0");
function stamp(frame, detailed=false) {
  const sec = Math.floor((frame-1)/fps);
  return pad(Math.floor(sec/60)) + ":" + pad(sec%60) + (detailed?"." + Math.floor((frame-1)%fps*10/fps):"");
}
const src = shot => "img/" + shot.id + ".jpg";
const find = id => activeRoute.find(s => s.id === id);
const pins = new Map();
const fromModel=(x,y)=>[800+(x+313)*1600/2416,450-(y+8)*900/1359];
const line=flightPath.map(([x,y])=>fromModel(x,y).map(n=>n.toFixed(2)).join(",")).join(" ");
for(const id of ["wholeTrack","goldTrack"]) get(id).setAttribute("points",line);
function markFlight(seconds) {
  if(!flying)return;
  const r=Math.min(Math.max(0,seconds*2),flightPath.length-1);
  const i=Math.min(Math.floor(r),flightPath.length-2), k=r-i;
  const [x,y,height,yaw]=flightPath[i].map((v,n)=>v+(flightPath[i+1][n]-v)*k);
  const [px,py]=fromModel(x,y);
  get("drone").setAttribute("transform","translate("+px+" "+Math.min(866,py)+") rotate("+yaw+")");
  get("drone").setAttribute("opacity",py>900?".69":"1");
  get("cam").textContent=(py>900?"图外 · ":"高度 ")+Math.round(height)+" m";
}
function buildPins() {
  const extra=[["road","锦绣大道",-636,71,42.5,36.4],["arena","体育馆",-425,-115,30.5,58.6]];
  pins.clear();
  get("pins").replaceChildren();
  const slots={south:[11.8,46.1],sq:[11.8,22.8],bridge:[34.9,17.5],track:[16,76.6],library:[65.5,36.9],activity:[39,84.6],tower:[58.4,72.5],lake:[84.1,58.9],hall:[65.8,90]};
  const available=flying?[...points,...extra].filter(([id])=>activeRoute.some(s=>s.point===id)).map(row=>
    slots[row[0]]?[...row.slice(0,4),...slots[row[0]],row[6]]:row):points;
  for (const [key, name, x, y, u, v, jump] of available) {
    const px = 50+(x+313)/2416*100, py = 50-(y+8)/1359*100;
    const el = document.createElementNS("http://www.w3.org/2000/svg","svg");
    el.setAttribute("viewBox","0 0 1600 900");
    el.setAttribute("preserveAspectRatio","none");
    el.setAttribute("aria-hidden","true");
    el.classList.add("anchor");
    el.innerHTML='<line x1="'+16*u+'" y1="'+9*v+'" x2="'+16*px+'" y2="'+9*py+'"/><circle r="8" cx="'+16*px+'" cy="'+9*py+'"/>';
    const pin = document.createElement("button");
    pin.type = "button";
    pin.className = "pin";
    pin.style.left = u+"%";
    pin.style.top = v+"%";
    pin.textContent = name;
    pin.setAttribute("aria-label","查看"+name);
    pin.addEventListener("click", () => {
      const group = activeRoute.filter(s => s.point===key);
      const index = group.indexOf(current);
      const shot = index === -1 ? (find(jump) || group[0]) : group[(index+1)%group.length];
      if (!filtered.includes(shot)) filter("all",shot);
      else show(shot);
    });
    get("pins").append(el,pin);
    pins.set(key,{el,pin});
  }
}
function mode(one) {
  flying=one;
  activeRoute=flying?flightStops:route;
  fps=flying?60:30;
  endFrame=activeRoute.reduce((n,s)=>n+s.count,0);
  get("pathMap").toggleAttribute("hidden",!flying);
  get("oneTake").setAttribute("aria-pressed",flying);
  get("montage").setAttribute("aria-pressed",!flying);
  get("mapHint").textContent=flying?"北向上 · 箭头指向拍摄方向":"北向上 · 点选地点切换镜头";
  document.querySelector("[data-filter='all'] span").textContent=activeRoute.length;
  buildPins();
  filter("all",activeRoute[0],true);
}
function switchMode(one) {
  if (flying===one) return;
  if (linked) unbind();
  mode(one);
}
get("oneTake").addEventListener("click",()=>switchMode(true));
get("montage").addEventListener("click",()=>switchMode(false));

let current, filtered = [];
const tabs = [...document.querySelectorAll("[data-filter]")];
const thumbs = new Map();
function filter(zone, preferred, playback=false) {
  filtered = activeRoute.filter(s => zone==="all" || s.zone===zone);
  for (const t of tabs) t.setAttribute("aria-pressed",t.dataset.filter===zone);
  const strip = get("strip");
  strip.replaceChildren();
  thumbs.clear();
  for (const s of filtered) {
    const item = document.createElement("button");
    item.type = "button";
    item.className = "thumb";
    const im = new Image();
    im.alt = "";
    im.width = 1280;
    im.height = 720;
    im.src = src(s);
    const row = document.createElement("div");
    const time = document.createElement("span");
    time.className = "time";
    time.textContent = stamp(s.start);
    row.append(time, document.createTextNode(s.title));
    item.append(im,row);
    item.addEventListener("click", () => show(s));
    thumbs.set(s,item);
    strip.appendChild(item);
  }
  show(preferred && filtered.includes(preferred) ? preferred : filtered[0], playback);
}
function show(shot, playback=false) {
  current = shot;
  if (!playback && !player.hidden) seekShot(shot);
  get("zone").textContent = zoneNames[shot.zone];
  get("position").textContent = stamp(flying && player.hidden?shot.still+1:shot.start,true) + " / "+duration();
  get("title").textContent = shot.title;
  get("note").textContent = shot.note;
  if (flying) markFlight(player.hidden ? shot.still/fps : (shot.start-1)/fps);
  else get("cam").textContent = "机位 " + pad(shot.camera);
  get("photo").src = src(shot);
  get("photo").alt = shot.title + " · 三维渲染";
  for (const [key,{pin,el}] of pins) {
    pin.setAttribute("aria-pressed",key===shot.point);
    el.classList.toggle("active",key===shot.point);
  }
  for (const [s,t] of thumbs) t.setAttribute("aria-pressed",s===shot);
  const strip = get("strip"), item = thumbs.get(shot);
  const b = strip.getBoundingClientRect(), c = item.getBoundingClientRect();
  if (c.left < b.left+2 || c.right > b.right-2) strip.scrollLeft += c.left-b.left-(b.width-c.width)/2;
  if (get("lightbox").open && get("lightbox").dataset.plan!=="true") zoom(false);
}
function move(n) {
  const i = filtered.indexOf(current);
  show(filtered[(i+n+filtered.length)%filtered.length]);
}
function zoom(plan) {
  if (!player.hidden) player.pause();
  const box = get("lightbox");
  box.dataset.plan = String(plan);
  const text = plan ? "25 · 校园总平面　/　北向上" :
    flying ? stamp(1+current.still,true)+" · "+current.title+"　/　连续航拍" :
    pad(current.camera)+" · "+current.title+"　/　"+current.id;
  get("largeImage").src = plan ? "img/plan.jpg" : src(current);
  get("largeImage").alt = text;
  get("largeText").textContent = text;
  if (!box.open) box.showModal();
}
for (const t of tabs) t.addEventListener("click", () => filter(t.dataset.filter));
get("prevShot").addEventListener("click", () => move(-1));
get("nextShot").addEventListener("click", () => move(1));
get("zoom").addEventListener("click", () => zoom(false));
get("mapZoom").addEventListener("click", () => zoom(true));
get("how").addEventListener("click", () => {
  if (!player.hidden) player.pause();
  get("tips").showModal();
});
for (const d of document.querySelectorAll("dialog")) {
  d.querySelector(".close").addEventListener("click", () => d.close());
  d.addEventListener("click",e => { if (e.target===d) d.close(); });
}
document.addEventListener("keydown",e => {
  if (e.target===player || e.altKey || e.ctrlKey || e.metaKey || get("tips").open || (get("lightbox").open && get("lightbox").dataset.plan==="true")) return;
  if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
    e.preventDefault();
    move(e.key==="ArrowLeft"?-1:1);
  }
});

// A user-selected MP4 stays in this tab. No upload, persistence or automatic
// file lookup. A seek from the map must not turn a playback cue into a seek loop.
const player = get("player");
const pick = get("pickFilm");
let linked = "";

function seekShot(shot) {
  // Aim just inside the first frame to allow for timescale rounding in MP4s.
  player.currentTime = (shot.start-1+.1)/fps;
}
function follow(seconds) {
  if (player.hidden || player.seeking || !Number.isFinite(seconds)) return;
  const frame = Math.min(endFrame,1+Math.floor(seconds*fps+.0001));
  const shot = activeRoute.find(s => s.start <= frame && frame < s.start+s.count);
  if (shot && current!==shot) {
    if (filtered.includes(shot)) show(shot,true);
    else filter("all",shot,true);
  }
  if (flying) markFlight(seconds);
  const time = stamp(Math.min(frame,endFrame+1),true) + " / "+duration();
  if (get("position").textContent!==time) get("position").textContent=time;
}
function unbind(message="") {
  player.pause();
  player.hidden=true;
  get("zoom").hidden=false;
  get("linkLabel").textContent="播放本地成片";
  get("linkFilm").title="选择本机的 100 秒航拍或 64 秒分镜版 MP4，仅在当前页面播放";
  const url=linked;
  linked="";
  player.removeAttribute("src");
  player.load();
  if (url) URL.revokeObjectURL(url);
  get("mediaInfo").textContent=message;
  show(current);
}
get("linkFilm").addEventListener("click", () => {
  if (linked) unbind();
  else pick.click();
});
pick.addEventListener("change", () => {
  const file=pick.files[0];
  pick.value="";
  if (!file) return;
  if (linked) unbind();
  get("mediaInfo").textContent="读取本地视频…";
  linked=URL.createObjectURL(file);
  player.src=linked;
});
player.addEventListener("loadedmetadata", () => {
  if (!linked || player.currentSrc!==linked) return;
  const aerial=Math.abs(player.duration-100)<=.1;
  if (!Number.isFinite(player.duration) || (!aerial && Math.abs(player.duration-64)>.1) ||
      !player.videoWidth || Math.abs(player.videoWidth/player.videoHeight - 16/9)>.01) {
    unbind("请选择《风从锦绣来》的 100 秒航拍或 64 秒分镜版横屏成片。");
    return;
  }
  if(aerial!==flying) mode(aerial);
  get("zoom").hidden=true;
  player.hidden=false;
  get("mediaInfo").textContent="";
  get("linkLabel").textContent="返回静帧";
  get("linkFilm").title="关闭本地影片，保留当前机位";
  seekShot(current);
  player.focus({preventScroll:true});
});
player.addEventListener("error", () => {
  if (linked) unbind("无法读取这段视频。请选用浏览器支持的 MP4 文件。");
});
player.addEventListener("seeked", () => follow(player.currentTime));
player.addEventListener("timeupdate", () => follow(player.currentTime));
player.addEventListener("ended", () => {
  if (!player.hidden) get("position").textContent=duration()+".0 / "+duration();
});
mode(true);
