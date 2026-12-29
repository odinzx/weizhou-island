'use strict';

const $ = (id) => document.getElementById(id);
const { shots, takes, fps, frames, master } = window.filmData;
const video = $('film'),
  slider = $('progress'),
  tiles = [];
const two = (n) => String(n).padStart(2, '0');
const sid = (n) => 'S' + two(n + 1);
const time = (f) => '00:' + two(Math.floor(f / fps)) + '.' + two(Math.floor(((f % fps) / fps) * 100));
const byFrame = (frame) =>
  Math.max(
    0,
    shots.findIndex((shot) => frame < shot.end),
  );
const bound = (n) => Math.max(0, Math.min(n, frames - 1));
const symbol = (id, name) => $(id).setAttribute('href', '#i-' + name);
const label = (id, name) => {
  $(id).setAttribute('aria-label', name);
  $(id).title = name;
};
const sheet = (i) => (i % 6) * 20 + '% ' + Math.floor(i / 6) * 20 + '%';
const locationShot = () => shots.findIndex((_, i) => location.hash.toUpperCase() === '#' + sid(i));
const source = 'https://github.com/odinzx/weizhou-island/blob/main/';
let selected = -1,
  frame = 0,
  poster = true,
  looping = false,
  high = false;
let pendingFrame = null,
  clockId = 0,
  timer = 0,
  waitId = 0,
  restorePlay = false;
const detail = $('detail'),
  start = document.querySelector('.start');

function flash(message) {
  clearTimeout(timer);
  $('notice').hidden = false;
  $('notice').textContent = message;
  timer = setTimeout(() => {
    $('notice').hidden = true;
  }, 2200);
}

async function copy(value, success, button) {
  try {
    await navigator.clipboard.writeText(value);
    if (button) {
      button.textContent = success;
      setTimeout(() => {
        button.textContent = '复制提示词';
      }, 2000);
    } else flash(success);
  } catch {
    $('copyText').value = value;
    $('manual').showModal();
    $('copyText').select();
  }
}

async function share(index = -1) {
  const url = new URL(location.href);
  url.hash = index < 0 ? '' : sid(index);
  const title =
    index < 0 ? '涠洲岛｜火山留下一湾海' : '涠洲岛 · ' + sid(index) + ' ' + shots[index].name;
  if (navigator.share) {
    try {
      await navigator.share({ title, url: url.href });
      return;
    } catch (error) {
      if (error.name === 'AbortError') return;
    }
  }
  await copy(url.href, index < 0 ? '影片链接已复制' : '已复制 ' + sid(index) + ' 的链接');
}

function linkTo(i) {
  const hash = i < 0 ? '' : '#' + sid(i);
  if (location.hash === hash) return;
  try {
    history.replaceState(null, '', location.pathname + location.search + hash);
  } catch {}
}

function note(i) {
  if (selected === i) return;
  if (selected >= 0) tiles[selected].removeAttribute('aria-current');
  selected = i;
  $('intro').hidden = i >= 0;
  $('current').hidden = i < 0;
  if (i < 0) return;
  const s = shots[i];
  tiles[i].setAttribute('aria-current', 'true');
  $('name').textContent = s.name;
  $('number').textContent = sid(i);
  $('tech').textContent = time(s.start) + '　·　' + (s.end - s.start) + ' 帧　·　' + s.method;
  $('decision').textContent = s.note;
  $('prev').disabled = i === 0;
  $('next').disabled = i === shots.length - 1;
}

function stamp(f) {
  frame = bound(f);
  slider.value = frame;
  slider.style.setProperty('--p', (frame / (frames - 1)) * 100 + '%');
  slider.setAttribute('aria-valuetext', time(frame) + ' 秒，第 ' + frame + ' 帧');
  $('now').textContent = video.ended ? '00:24' : time(frame).slice(0, 5);
  if (!poster) note(byFrame(frame));
}

function controls() {
  const active = !video.paused && !video.ended;
  const word = video.ended ? '重新播放' : active ? '暂停' : '播放';
  symbol('playIcon', video.ended ? 'replay' : active ? 'pause' : 'play');
  label('play', word);
  label('tap', word);
  start.hidden = active || (!poster && !video.ended);
  symbol('startLogo', video.ended ? 'replay' : 'play');
  $('startText').textContent = video.ended ? '再看一遍' : '播放正片';
}

function loopMode(on) {
  looping = on;
  $('loop').setAttribute('aria-pressed', String(on));
}

function waiting(on) {
  clearTimeout(waitId);
  if (!on) {
    $('loading').hidden = true;
    return;
  }
  waitId = setTimeout(() => {
    $('loading').hidden = false;
  }, 500);
}

function seek(f, pause = true) {
  if (pause) {
    restorePlay = false;
    video.pause();
  }
  poster = false;
  stamp(f);
  if (video.readyState >= 1) {
    pendingFrame = null;
    video.currentTime = (frame + 0.08) / fps;
  } else {
    pendingFrame = frame;
    waiting(true);
  }
  if (pause) linkTo(selected);
  controls();
}

function pick(i, top = false) {
  if (i < 0 || i >= shots.length) return;
  seek(shots[i].start);
  if (top && window.innerWidth <= 915) {
    const box = $('player').getBoundingClientRect();
    if (box.top < 0 || box.bottom > window.innerHeight) window.scrollTo({ top: 0, behavior: 'instant' });
  }
}

async function play() {
  if (video.ended) {
    loopMode(false);
    seek(0, false);
  }
  poster = false;
  note(byFrame(frame));
  try {
    await video.play();
  } catch (e) {
    if (e.name !== 'AbortError') {
      waiting(false);
      flash('请点播放键继续');
    }
  }
  controls();
}

function toggle() {
  if (video.paused || video.ended) play();
  else video.pause();
}

function restart() {
  loopMode(false);
  seek(0, false);
  linkTo(-1);
  play();
}

function sync() {
  if (video.seeking || poster || video.ended || pendingFrame !== null) return;
  const f = bound(Math.floor(video.currentTime * fps + 0.0001));
  if (looping && selected >= 0 && !video.paused && f >= shots[selected].end) {
    seek(shots[selected].start, false);
    return;
  }
  stamp(f);
}

function clock() {
  sync();
  if (!video.paused && !video.ended) clockId = requestAnimationFrame(clock);
}

function loadSource(useHigh, force = false) {
  if (useHigh === high && !force) return;
  restorePlay = !video.paused && !video.ended;
  const begin = poster;
  pendingFrame = begin ? null : frame;
  high = useHigh;
  $('quality').textContent = high ? '1080p' : '720p';
  label('quality', high ? '切换至 720p' : '切换至 1080p');
  $('fault').hidden = true;
  if (!begin) waiting(true);
  video.src = high ? 'film-1080.mp4' : 'film.mp4';
  video.load();
  if (restorePlay) play();
}

video.addEventListener('loadedmetadata', () => {
  if (pendingFrame !== null) {
    const f = pendingFrame;
    pendingFrame = null;
    seek(f, false);
  }
  if (restorePlay) {
    restorePlay = false;
    if (video.paused) play();
  }
});
video.addEventListener('play', () => {
  poster = false;
  controls();
  cancelAnimationFrame(clockId);
  clock();
});
video.addEventListener('pause', () => {
  cancelAnimationFrame(clockId);
  controls();
  if (!video.ended && !poster && pendingFrame === null) {
    sync();
    linkTo(selected);
  }
});
video.addEventListener('ended', () => {
  if (looping && selected >= 0) {
    seek(shots[selected].start, false);
    play();
    return;
  }
  stamp(frames - 1);
  controls();
  linkTo(-1);
});
video.addEventListener('waiting', () => {
  if (!poster) waiting(true);
});
video.addEventListener('canplay', () => waiting(false));
video.addEventListener('seeked', () => {
  waiting(false);
  sync();
});
function failure() {
  waiting(false);
  const resume = restorePlay || !video.paused;
  restorePlay = false;
  if (high) {
    loadSource(false);
    if (resume && video.paused) play();
    flash('高清暂不可用，已切回 720p');
  } else $('fault').hidden = false;
}
video.addEventListener('error', failure);
function sound() {
  symbol('volumeIcon', video.muted ? 'mute' : 'sound');
  label('sound', video.muted ? '打开声音' : '静音');
}
video.addEventListener('volumechange', sound);

function make(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}
function promptBox(title, body, extra = '', open = false) {
  const block = make('details'),
    summary = make('summary', title);
  block.open = open;
  block.append(summary);
  if (extra) block.append(make('p', extra));
  if (body) {
    const button = make('button', '复制提示词');
    button.onclick = () => {
      copy(body, '已复制', button);
    };
    block.append(make('pre', body), button);
  }
  $('prompts').append(block);
}

function openDetail() {
  video.pause();
  const s = shots[selected];
  if (!s) return;
  const key = sid(selected);
  $('detailLabel').textContent = key + '　/　' + s.method;
  $('detailImage').style.backgroundPosition = sheet(selected);
  $('detailTitle').textContent = s.name;
  $('detailText').textContent = s.note;
  $('prompts').replaceChildren();
  for (const id of s.options) {
    const t = takes[id],
      u = t.used.find((r) => r.shot === s.id);
    const use = u
      ? '取源帧 ' + u.first + '–' + u.last + '，步长 ' + u.step + '，入片 ' + u.count + ' 帧。'
      : '作为备选保留，未剪入正片。';
    promptBox(
      id + ' · ' + t.name + (u ? ' · 入选' : ' · 备选'),
      t.prompt,
      t.params.resolution + ' / ' + t.params.duration + ' 秒 / ' + t.points + ' 积分。' + use,
      s.options[0] === id,
    );
  }
  for (const [index, src] of s.sources.entries()) {
    if (src.text)
      promptBox(
        (index === 0 ? '底图' : '相关素材') + ' · ' + src.path.split('/').pop(),
        src.text,
        '',
        !s.options.length && index === 0,
      );
    else promptBox('程序实现', null, src.path, true);
  }
  $('sourceLink').href = source + 'docs/SHOTS.md#' + key.toLowerCase();
  detail.showModal();
  detail.scrollTop = 0;
}

async function fullscreen() {
  const player = $('player');
  try {
    if (document.fullscreenElement) {
      await document.exitFullscreen();
      return;
    }
    if (player.classList.contains('expanded')) {
      player.classList.remove('expanded');
      label('expand', '全屏');
      return;
    }
    if (document.fullscreenEnabled && player.requestFullscreen) {
      await player.requestFullscreen();
      return;
    }
    if (video.webkitEnterFullscreen) {
      video.webkitEnterFullscreen();
      return;
    }
  } catch {}
  player.classList.toggle('expanded');
  label('expand', player.classList.contains('expanded') ? '退出全屏' : '全屏');
}
document.addEventListener('fullscreenchange', () =>
  label('expand', document.fullscreenElement ? '退出全屏' : '全屏'),
);

$('tap').onclick = $('play').onclick = toggle;
$('sound').onclick = () => {
  video.muted = !video.muted;
};
$('expand').onclick = fullscreen;
$('retry').onclick = () => loadSource(false, true);
$('quality').hidden = !master;
$('quality').onclick = () => loadSource(!high);
slider.oninput = () => seek(Number(slider.value));
$('line').onclick = () => {
  $('guide').hidden = !$('guide').hidden;
  $('line').setAttribute('aria-pressed', String(!$('guide').hidden));
  if (poster) pick(0);
};
$('loop').onclick = () => {
  if (looping) {
    loopMode(false);
    return;
  }
  const i = Math.max(selected, 0);
  loopMode(true);
  seek(shots[i].start, false);
  play();
};
$('reset').onclick = restart;
$('startNotes').onclick = () => pick(0);
$('prev').onclick = () => pick(selected - 1);
$('next').onclick = () => pick(selected + 1);
$('shareFilm').onclick = () => share();
$('shareShot').onclick = () => {
  video.pause();
  share(selected);
};
$('read').onclick = openDetail;
$('close').onclick = () => detail.close();
$('dismiss').onclick = () => $('manual').close();
for (const d of [detail, $('manual')])
  d.addEventListener('click', (e) => {
    if (e.target !== d) return;
    const r = d.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
      d.close();
  });
document.addEventListener('keydown', (e) => {
  if (detail.open || $('manual').open || e.metaKey || e.altKey || e.ctrlKey || e.target === slider)
    return;
  if (e.key === 'Escape') {
    $('player').classList.remove('expanded');
    label('expand', '全屏');
  }
  if (e.key === ' ' && e.target.closest('button,a')) return;
  const actions = {
    ArrowLeft: () => pick(Math.max(0, selected - 1)),
    ArrowRight: () => pick(Math.min(35, selected + 1)),
    ',': () => seek(frame - 1),
    '.': () => seek(frame + 1),
    ' ': toggle,
    l: () => $('loop').click(),
  };
  if (Object.hasOwn(actions, e.key)) {
    e.preventDefault();
    actions[e.key]();
  }
});
shots.forEach((s, i) => {
  const tile = make('button');
  tile.style.backgroundPosition = sheet(i);
  tile.title = sid(i) + '　' + s.name;
  tile.setAttribute('aria-label', tile.title);
  tile.append(make('span', two(i + 1)));
  tile.onclick = () => pick(i, true);
  tiles.push(tile);
  $('shots').append(tile);
});
window.addEventListener('hashchange', () => {
  if (locationShot() >= 0) pick(locationShot(), true);
});
sound();
controls();
document.documentElement.classList.add('interactive');
video.controls = false;
if (video.error) failure();
if (locationShot() >= 0) pick(locationShot());
